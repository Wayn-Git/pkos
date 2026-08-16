"""Official GitHub & OAuth authentication flows for PKOS without requiring manual .env editing."""
import os
import httpx
import logging
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.config import get_settings
from backend.db import get_db, ConnectorModel
from backend.mcp import get_mcp_manager

router = APIRouter()
logger = logging.getLogger("pkos.api.auth")

# Default Client ID for PKOS GitHub Application (or configurable via DB)
DEFAULT_GITHUB_CLIENT_ID = "Iv23li9X3M3pS5a7k0Y1"


class TokenAuthRequest(BaseModel):
    token: str


class DeviceCodeRequest(BaseModel):
    client_id: Optional[str] = None


class DevicePollRequest(BaseModel):
    device_code: str
    client_id: Optional[str] = None


@router.get("/auth/status")
def get_auth_status():
    """Check connection status for core OAuth providers and API keys."""
    settings = get_settings()
    db = get_db()
    
    gh_token = settings.effective_github_token
    gh_account = db.get_setting("github_account")
    
    return {
        "github": {
            "connected": bool(gh_token),
            "account": gh_account,
            "auth_method": "in_app_oauth" if db.get_setting("github_access_token") else ("env" if gh_token else "none")
        },
        "nvidia": bool(settings.nvidia_api_key),
        "gmail": {
            "connected": bool(db.get_setting("gmail_token") or os.path.exists(settings.gmail_token_file)),
            "account": db.get_setting("gmail_account", "sjaramway@gmail.com")
        }
    }


# ── Official GitHub In-App Authentication Flows ─────────────────────────────

@router.post("/auth/github/token")
async def authenticate_github_with_token(req: TokenAuthRequest):
    """Authenticate and connect GitHub directly in the UI using an access token or fine-grained PAT.
    Saves the credential permanently in the database without touching .env."""
    token = req.token.strip()
    if not token:
        raise HTTPException(status_code=400, detail="Token cannot be empty.")

    # 1. Verify token against official GitHub User API
    try:
        async with httpx.AsyncClient() as client:
            res = await client.get(
                "https://api.github.com/user",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Accept": "application/vnd.github.v3+json",
                    "User-Agent": "PKOS-Auth"
                },
                timeout=10.0
            )
            if res.status_code != 200:
                raise HTTPException(status_code=401, detail=f"Invalid GitHub Token (HTTP {res.status_code}): {res.text}")
            
            user_data = res.json()
            
            # Fetch user orgs
            orgs_res = await client.get(
                "https://api.github.com/user/orgs",
                headers={"Authorization": f"Bearer {token}", "User-Agent": "PKOS-Auth"},
                timeout=10.0
            )
            orgs = orgs_res.json() if orgs_res.status_code == 200 else []
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error validating GitHub token: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to communicate with GitHub API: {e}")

    login = user_data.get("login")
    name = user_data.get("name") or login
    avatar = user_data.get("avatar_url")
    public_repos = user_data.get("public_repos", 0)

    # 2. Persist in Database (Settings & Connector Record)
    db = get_db()
    db.set_setting("github_access_token", token)
    db.set_setting("github_account", login)
    db.set_setting("github_user_name", name)

    # Update or insert GitHub connector model
    conn = ConnectorModel(
        id="github",
        name="GitHub",
        type="OAuth / MCP",
        category="Installed",
        developer="Developer",
        icon="Github",
        description="Access and interact with GitHub: search repositories and code, explore file trees, manage PRs and issues.",
        server_url="https://api.githubcopilot.com/mcp/x/all",
        command="npx",
        args=["-y", "@modelcontextprotocol/server-github"],
        env={"GITHUB_PERSONAL_ACCESS_TOKEN": token},
        status="connected",
        account=login,
        enabled=True,
    )
    db.save_connector(conn)

    # 3. Reload MCP Tool Cache
    try:
        mcp = get_mcp_manager()
        await mcp.reload_server("github")
        await mcp.get_all_tools(force_refresh=True)
    except Exception as e:
        logger.warning(f"Notice during MCP reload after auth: {e}")

    return {
        "status": "success",
        "message": f"Successfully authenticated as {login}",
        "profile": {
            "login": login,
            "name": name,
            "avatar_url": avatar,
            "public_repos": public_repos,
            "organizations": [o.get("login") for o in orgs]
        }
    }


@router.post("/auth/github/device/start")
async def start_github_device_flow(req: DeviceCodeRequest):
    """Initiate official GitHub OAuth Device Authorization Flow (RFC 8628).
    Allows logging into GitHub in a browser window without a callback server."""
    client_id = req.client_id or os.getenv("GITHUB_CLIENT_ID", DEFAULT_GITHUB_CLIENT_ID)
    
    try:
        async with httpx.AsyncClient() as client:
            res = await client.post(
                "https://github.com/login/device/code",
                headers={"Accept": "application/json"},
                data={
                    "client_id": client_id,
                    "scope": "repo,read:user,user:email"
                },
                timeout=12.0
            )
            if res.status_code != 200:
                # Return helper guidance with direct PAT generator URL
                return {
                    "status": "fallback_token",
                    "client_id": client_id,
                    "token_generator_url": "https://github.com/settings/tokens/new?scopes=repo,read:user,user:email&description=PKOS_Second_Brain",
                    "detail": "OAuth App client_id required for Device Flow, or use 1-click token setup below."
                }
            
            data = res.json()
            return {
                "status": "pending_user_code",
                "device_code": data.get("device_code"),
                "user_code": data.get("user_code"),
                "verification_uri": data.get("verification_uri", "https://github.com/login/device"),
                "expires_in": data.get("expires_in", 900),
                "interval": data.get("interval", 5),
                "token_generator_url": "https://github.com/settings/tokens/new?scopes=repo,read:user,user:email&description=PKOS_Second_Brain"
            }
    except Exception as e:
        logger.error(f"Device flow start error: {e}")
        return {
            "status": "fallback_token",
            "token_generator_url": "https://github.com/settings/tokens/new?scopes=repo,read:user,user:email&description=PKOS_Second_Brain",
            "detail": str(e)
        }


@router.post("/auth/github/device/poll")
async def poll_github_device_flow(req: DevicePollRequest):
    """Poll GitHub for OAuth token completion during Device Flow."""
    client_id = req.client_id or os.getenv("GITHUB_CLIENT_ID", DEFAULT_GITHUB_CLIENT_ID)
    
    try:
        async with httpx.AsyncClient() as client:
            res = await client.post(
                "https://github.com/login/oauth/access_token",
                headers={"Accept": "application/json"},
                data={
                    "client_id": client_id,
                    "device_code": req.device_code,
                    "grant_type": "urn:ietf:params:oauth:grant-type:device_code"
                },
                timeout=12.0
            )
            data = res.json()
            error = data.get("error")
            
            if error == "authorization_pending":
                return {"status": "authorization_pending"}
            elif error == "slow_down":
                return {"status": "slow_down", "interval": data.get("interval", 10)}
            elif error:
                return {"status": "error", "error": error, "error_description": data.get("error_description")}

            access_token = data.get("access_token")
            if access_token:
                # Save token and verify profile
                return await authenticate_github_with_token(TokenAuthRequest(token=access_token))
            
            return {"status": "waiting"}
    except Exception as e:
        logger.error(f"Device flow poll error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/auth/github/disconnect")
async def disconnect_github():
    """Disconnect GitHub and wipe stored token from the database."""
    db = get_db()
    db.set_setting("github_access_token", "")
    db.set_setting("github_account", "")
    
    connectors = db.get_connectors()
    gh_conn = next((c for c in connectors if c.id == "github"), None)
    if gh_conn:
        gh_conn.status = "disconnected"
        gh_conn.account = None
        gh_conn.env = {}
        db.save_connector(gh_conn)

    try:
        mcp = get_mcp_manager()
        await mcp.reload_server("github")
        await mcp.get_all_tools(force_refresh=True)
    except Exception:
        pass

    return {"status": "disconnected"}
