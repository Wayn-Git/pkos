"""Shared pytest fixtures for the PKOS test suite.

With ``tests/__init__.py`` and a proper package layout, pytest
discovers ``backend.*`` imports automatically — no ``sys.path``
manipulation required.
"""

from __future__ import annotations

import pytest

from backend.config import get_settings
from backend.connectors.github import GitHubClient
from backend.services.github_service import GitHubService


# ── GitHub fixtures ─────────────────────────────────────────────────


@pytest.fixture(scope="module")
def github_token() -> str:
    """Return a valid GitHub token or skip the test session."""
    t = get_settings().github_token
    if not t:
        pytest.skip("GITHUB_TOKEN not set — skipping integration tests")
    return t


@pytest.fixture(scope="module")
def github_client(github_token: str) -> GitHubClient:
    """Return a ``GitHubClient`` authenticated with the test token."""
    return GitHubClient(token=github_token)


@pytest.fixture(scope="module")
def github_service(github_client: GitHubClient) -> GitHubService:
    """Return a ``GitHubService`` backed by the test client."""
    return GitHubService(client=github_client)
