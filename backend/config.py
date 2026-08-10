"""PKOS backend configuration.

Centralised settings using pydantic-settings.  All environment variables are
loaded from the ``.env`` file at the repository root automatically.

Paths for credential files are resolved **relative to the project root**
(the parent of this ``backend/`` package), not the current working
directory.  This lets scripts in ``experiments/`` or anywhere else work
without needing to ``cd`` into the project root first.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Project root: parent of the ``backend/`` package directory.
_PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Point pydantic-settings at the root ``.env`` file regardless of CWD.
_ENV_FILE = _PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    """Application-wide settings sourced from environment variables.

    Add new connector tokens (Gmail, Calendar, WhatsApp …) here as
    the project grows.
    """

    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── LLM Providers ───────────────────────────────────────────────
    nvidia_api_key: str = ""
    gemini_api_key: str = ""
    gemeni_api_key: str = ""  # Support alternative spelling from .env
    google_api_key: str = ""

    # ── GitHub ──────────────────────────────────────────────────────
    github_token: str = ""

    # ── Gmail ───────────────────────────────────────────────────────
    gmail_credentials_file: str = "backend/credentials/client_secret.json"
    gmail_token_file: str = "backend/credentials/gmail_token.json"

    # ── path resolution ─────────────────────────────────────────────

    @model_validator(mode="after")
    def _resolve_paths(self) -> "Settings":
        """Resolve credential paths relative to the project root.

        If a path is already absolute it is left as-is; otherwise it is
        joined to ``_PROJECT_ROOT`` so that the application works
        regardless of CWD.
        """
        for field in ("gmail_credentials_file", "gmail_token_file"):
            value = getattr(self, field)
            p = Path(value)
            if not p.is_absolute():
                object.__setattr__(self, field, str(_PROJECT_ROOT / p))
        return self


@lru_cache
def get_settings() -> Settings:
    """Return a cached :class:`Settings` instance.

    Using ``lru_cache`` ensures the ``.env`` file is only read once per
    process lifetime.
    """
    return Settings()
