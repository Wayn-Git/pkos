"""Integration tests for the PKOS GitHub connector / service / tools.

These tests require a valid ``GITHUB_TOKEN`` in the environment or ``.env``
file.  They hit the real GitHub API, so run sparingly to avoid rate limits.

Run with::

    .venv/bin/python -m pytest tests/test_github.py -v
"""

from __future__ import annotations

import pytest

from backend.connectors.github import GitHubClient, GitHubAuthenticationError
from backend.services.github_service import GitHubService
from backend.tools.github_tools import get_github_tools


# Fixtures ``github_token``, ``github_client``, ``github_service`` are
# provided by ``tests/conftest.py``.



# ── connector tests ─────────────────────────────────────────────────

class TestGitHubClient:
    """Verify the low-level connector layer."""

    def test_authentication_fails_without_token(self) -> None:
        with pytest.raises(GitHubAuthenticationError):
            GitHubClient(token="")

    def test_get_authenticated_user(self, github_client: GitHubClient) -> None:
        user = github_client.get_authenticated_user()
        assert "login" in user
        assert isinstance(user["login"], str)
        assert len(user["login"]) > 0
        print(f"  Authenticated as: {user['login']}")

    def test_list_repositories(self, github_client: GitHubClient) -> None:
        repos = github_client.list_repositories(limit=5)
        assert isinstance(repos, list)
        assert len(repos) > 0
        repo = repos[0]
        assert "name" in repo
        assert "full_name" in repo
        assert "owner" in repo
        print(f"  First repo: {repo['full_name']}")

    def test_get_repository(self, github_client: GitHubClient) -> None:
        repos = github_client.list_repositories(limit=1)
        assert len(repos) > 0
        owner = repos[0]["owner"]
        name = repos[0]["name"]
        detail = github_client.get_repository(owner, name)
        assert detail["full_name"] == f"{owner}/{name}"
        assert "default_branch" in detail  # detailed=True fields
        print(f"  Repo detail: {detail['full_name']} ({detail['language']})")

    def test_get_repository_readme(self, github_client: GitHubClient) -> None:
        repos = github_client.list_repositories(limit=3)
        # Try to find a repo with a README
        readme = ""
        for r in repos:
            readme = github_client.get_repository_readme(r["owner"], r["name"])
            if readme:
                break
        # It's okay if none of the first 3 repos have a README
        assert isinstance(readme, str)
        print(f"  README length: {len(readme)} chars")

    def test_get_repository_languages(self, github_client: GitHubClient) -> None:
        repos = github_client.list_repositories(limit=1)
        owner = repos[0]["owner"]
        name = repos[0]["name"]
        languages = github_client.get_repository_languages(owner, name)
        assert isinstance(languages, dict)
        print(f"  Languages: {languages}")

    def test_list_commits(self, github_client: GitHubClient) -> None:
        repos = github_client.list_repositories(limit=1)
        owner = repos[0]["owner"]
        name = repos[0]["name"]
        commits = github_client.list_commits(owner, name, limit=3)
        assert isinstance(commits, list)
        if commits:
            assert "sha" in commits[0]
            assert "message" in commits[0]
            print(f"  Latest commit: {commits[0]['sha']} - {commits[0]['message'][:60]}")


# ── service tests ───────────────────────────────────────────────────

class TestGitHubService:
    """Verify the PKOS business-logic layer."""

    def test_get_recent_repositories(self, github_service: GitHubService) -> None:
        result = github_service.get_recent_repositories(days=90, limit=5)
        assert "repositories" in result
        assert isinstance(result["repositories"], list)
        print(f"  Recent repos (90d): {result['count']}")

    def test_get_recent_activity(self, github_service: GitHubService) -> None:
        result = github_service.get_recent_activity(days=30, repo_limit=3)
        assert "repositories" in result
        assert "active_repositories_count" in result
        print(f"  Active repos (30d): {result['active_repositories_count']}")

    def test_get_abandoned_repositories(self, github_service: GitHubService) -> None:
        result = github_service.get_abandoned_repositories(inactive_days=365, limit=5)
        assert "repositories" in result
        assert isinstance(result["count"], int)
        print(f"  Abandoned repos (365d): {result['count']}")


# ── tools tests ─────────────────────────────────────────────────────

class TestGitHubTools:
    """Verify the LangChain tool layer."""

    def test_tools_load(self) -> None:
        tools = get_github_tools()
        assert len(tools) == 10
        names = [t.name for t in tools]
        assert "get_github_profile" in names
        assert "get_recent_repositories" in names
        assert "create_github_issue" in names
        print(f"  Tool names: {names}")

    def test_tools_have_descriptions(self) -> None:
        tools = get_github_tools()
        for t in tools:
            assert t.description, f"Tool {t.name} has no description"
            assert len(t.description) > 20, (
                f"Tool {t.name} description too short"
            )

    def test_tools_bindable_to_agent(self) -> None:
        """Verify that tools can be passed to create_agent (import check)."""
        from langchain.agents import create_agent  # noqa: F401

        tools = get_github_tools()
        # We just verify the tools are valid LangChain tools —
        # actually invoking the agent would need the NVIDIA API key.
        for t in tools:
            assert hasattr(t, "invoke")
