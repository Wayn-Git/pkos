"""PKOS backend configuration.

Centralised settings using pydantic-settings.  All environment variables are
loaded from the ``.env`` file at the repository root automatically.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application-wide settings sourced from environment variables.

    Add new connector tokens (Gmail, Calendar, WhatsApp …) here as
    the project grows.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── NVIDIA / LLM ────────────────────────────────────────────────
    nvidia_api_key: str = ""

    # ── GitHub ──────────────────────────────────────────────────────
    github_token: str = ""


@lru_cache
def get_settings() -> Settings:
    """Return a cached :class:`Settings` instance.

    Using ``lru_cache`` ensures the ``.env`` file is only read once per
    process lifetime.
    """
    return Settings()
