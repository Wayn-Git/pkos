"""Configuration management for PKOS using Pydantic Settings."""
import os
import json
from pathlib import Path
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, model_validator

_PROJECT_ROOT = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LLM & Embeddings (NVIDIA NIM Primary)
    nvidia_api_key: str = Field(default="", alias="NVIDIA_API_KEY")
    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    llm_model: str = Field(default="nvidia/nemotron-3-ultra-550b-a55b", alias="LLM_MODEL")
    embedding_model: str = Field(default="nvidia/nv-embedqa-e5-v5", alias="EMBEDDING_MODEL")

    # Tokens & Connectors
    github_token: str = Field(default="", alias="GITHUB_TOKEN")
    github_personal_access_token: str = Field(default="", alias="GITHUB_PERSONAL_ACCESS_TOKEN")

    # Database
    database_url: str = Field(default="postgresql://pkos:password@localhost:5432/pkos", alias="DATABASE_URL")
    data_dir: str = Field(default=str(_PROJECT_ROOT / "data"), alias="DATA_DIR")
    use_embedded_db: bool = Field(default=False, alias="USE_EMBEDDED_DB")

    # MCP Servers JSON
    mcp_servers_raw: str = Field(default="[]", alias="MCP_SERVERS")

    # Credentials paths
    gmail_credentials_file: str = Field(default="config/client_secret.json", alias="GMAIL_CREDENTIALS_FILE")
    gmail_token_file: str = Field(default="config/gmail_token.json", alias="GMAIL_TOKEN_FILE")

    @property
    def effective_github_token(self) -> str:
        # 1. Check in-memory/DB setting if database is available
        try:
            from backend.db import get_db
            db = get_db()
            db_token = db.get_setting("github_access_token")
            if db_token:
                return db_token
            # Also check connector env
            connectors = db.get_connectors()
            gh_conn = next((c for c in connectors if c.id == "github"), None)
            if gh_conn and gh_conn.env.get("GITHUB_PERSONAL_ACCESS_TOKEN"):
                return gh_conn.env["GITHUB_PERSONAL_ACCESS_TOKEN"]
        except Exception:
            pass

        # 2. Fallback to .env
        return self.github_token or self.github_personal_access_token or ""

    @property
    def parsed_mcp_servers(self) -> list[dict]:
        try:
            if self.mcp_servers_raw:
                return json.loads(self.mcp_servers_raw)
        except Exception:
            pass
        return []

    @model_validator(mode="after")
    def _resolve_paths(self) -> "Settings":
        # Resolve data_dir
        path = Path(self.data_dir)
        if not path.is_absolute():
            self.data_dir = str(_PROJECT_ROOT / path)
        os.makedirs(self.data_dir, exist_ok=True)
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Singleton getter for application settings."""
    return Settings()
