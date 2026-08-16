"""Connectors & MCP server registry API endpoints with Direct Authentication flows."""
import os
import httpx
import logging
from typing import Optional, Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.config import get_settings
from backend.db import get_db, ConnectorModel
from backend.mcp import get_mcp_manager

router = APIRouter()
logger = logging.getLogger("pkos.api.connectors")


class AddConnectorRequest(BaseModel):
    id: Optional[str] = None
    name: str
    type: str = "MCP"
    category: str = "Featured"
    developer: str = "Developer"
    icon: str = "Globe"
    description: str = ""
    server_url: Optional[str] = None
    command: Optional[str] = None
    args: list[str] = Field(default_factory=list)
    env: dict[str, str] = Field(default_factory=dict)
    config: dict[str, Any] = Field(default_factory=dict)


class GitHubAuthRequest(BaseModel):
    account: str = "Wayn-Git"
    token: Optional[str] = None


@router.get("/connectors")
def list_connectors():
    """List all available and configured connectors."""
    db = get_db()
    return db.get_connectors()


@router.post("/connectors")
async def add_or_update_connector(req: AddConnectorRequest):
    """Add a custom or predefined connector and connect if command provided."""
    db = get_db()
    cid = req.id or req.name.lower().replace(" ", "-")
    
    conn = ConnectorModel(
        id=cid,
        name=req.name,
        type=req.type,
        category=req.category,
        developer=req.developer,
        icon=req.icon,
        description=req.description,
        server_url=req.server_url,
        command=req.command,
        args=req.args,
        env=req.env,
        status="connected" if req.command else "configured",
        enabled=True,
        config=req.config
    )
    saved = db.save_connector(conn)

    if req.command:
        mcp = get_mcp_manager()
        await mcp.reload_server(cid)
        await mcp.get_all_tools(force_refresh=True)

    return saved


@router.post("/connectors/{connector_id}/toggle")
async def toggle_connector(connector_id: str):
    """Toggle connector enabled/disabled state."""
    db = get_db()
    connectors = db.get_connectors()
    target = next((c for c in connectors if c.id == connector_id), None)
    if not target:
        raise HTTPException(status_code=404, detail=f"Connector '{connector_id}' not found.")

    target.enabled = not target.enabled
    target.status = "connected" if target.enabled else "disconnected"
    db.save_connector(target)

    # Refresh MCP tools
    mcp = get_mcp_manager()
    await mcp.reload_server(connector_id)
    await mcp.get_all_tools(force_refresh=True)

    return target


@router.delete("/connectors/{connector_id}")
async def delete_connector(connector_id: str):
    """Delete a connector."""
    db = get_db()
    mcp = get_mcp_manager()
    await mcp.reload_server(connector_id)
    success = db.delete_connector(connector_id)
    if not success:
        raise HTTPException(status_code=404, detail="Connector not found")
    await mcp.get_all_tools(force_refresh=True)
    return {"status": "deleted", "id": connector_id}


# Direct Auth Flows (Screenshot 3)
@router.post("/connectors/github/auth")
async def authenticate_github(req: GitHubAuthRequest):
    """Direct OAuth / account selection for GitHub connector."""
    settings = get_settings()
    db = get_db()
    token = req.token or settings.effective_github_token
    
    # Verify token with GitHub API if available
    profile_data = {}
    if token:
        try:
            async with httpx.AsyncClient() as client:
                res = await client.get("https://api.github.com/user", headers={"Authorization": f"Bearer {token}"})
                if res.status_code == 200:
                    profile_data = res.json()
        except Exception as e:
            logger.warning(f"Could not verify GitHub token: {e}")

    account_name = profile_data.get("login") or req.account

    # Update or save GitHub connector
    conn = ConnectorModel(
        id="github",
        name="GitHub",
        type="MCP",
        category="Installed",
        developer="Developer",
        icon="Github",
        description="Access and interact with GitHub: search repositories and code, explore file trees, manage PRs and issues.",
        server_url="https://api.githubcopilot.com/mcp/x/all",
        command="npx",
        args=["-y", "@modelcontextprotocol/server-github"],
        env={"GITHUB_PERSONAL_ACCESS_TOKEN": token},
        status="connected",
        account=account_name,
        enabled=True,
    )
    saved = db.save_connector(conn)

    # Reload MCP tool cache
    mcp = get_mcp_manager()
    await mcp.reload_server("github")
    await mcp.get_all_tools(force_refresh=True)

    return {
        "status": "authenticated",
        "account": account_name,
        "profile": profile_data,
        "connector": saved
    }


@router.get("/connectors/github/profile")
async def get_github_profile():
    """Fetch profile info for authenticated GitHub user."""
    settings = get_settings()
    token = settings.effective_github_token
    if not token:
        return {"authenticated": False, "account": None}
    
    try:
        async with httpx.AsyncClient() as client:
            res = await client.get("https://api.github.com/user", headers={"Authorization": f"Bearer {token}"})
            if res.status_code == 200:
                data = res.json()
                return {
                    "authenticated": True,
                    "account": data.get("login"),
                    "name": data.get("name"),
                    "avatar_url": data.get("avatar_url"),
                    "public_repos": data.get("public_repos")
                }
    except Exception as e:
        logger.error(f"Error fetching GitHub profile: {e}")
    
    return {"authenticated": False, "account": None}
