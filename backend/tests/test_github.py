"""Integration tests for the PKOS GitHub connector / service / tools.

These tests require a valid ``GITHUB_TOKEN`` in the environment or ``.env``
file. They hit the real GitHub API, so run sparingly to avoid rate limits.
"""

from __future__ import annotations

import pytest

from backend.connectors.github import GitHubClient, GitHubAuthenticationError
from backend.services.github_service import GitHubService
from backend.tools.github_tools import get_github_tools


class TestGitHubClient:
    """Verify the low-level connector layer."""

    def test_authentication_fails_without_token(self) -> None:
        with pytest.raises(GitHubAuthenticationError):
            GitHubClient(token="")

    def test_list_repositories(self, github_client: GitHubClient) -> None:
        repos = github_client.list_repositories(page_size=5)
        assert isinstance(repos, list)
        if repos:
            assert "name" in repos[0]
            assert "full_name" in repos[0]

    def test_search_issues(self, github_client: GitHubClient) -> None:
        issues = github_client.search_issues(query="test", topn=2)
        assert isinstance(issues, list)


class TestGitHubService:
    """Verify the PKOS business-logic layer."""

    def test_list_repositories(self, github_service: GitHubService) -> None:
        repos = github_service.list_repositories(page_size=2)
        assert isinstance(repos, list)


class TestGitHubTools:
    """Verify the LangChain tool layer."""

    def test_tools_load(self) -> None:
        tools = get_github_tools()
        assert len(tools) == 20
        names = [t.name for t in tools]
        assert "list_repositories" in names
        assert "search_commits" in names
        assert "fetch_workflow_run_artifacts" in names

    def test_tools_have_descriptions(self) -> None:
        tools = get_github_tools()
        for t in tools:
            assert t.description, f"Tool {t.name} has no description"

    def test_tools_bindable_to_agent(self) -> None:
        tools = get_github_tools()
        for t in tools:
            assert hasattr(t, "invoke")
