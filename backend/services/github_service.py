"""GitHub service — PKOS business logic on top of the GitHub connector.

Currently, this layer acts largely as a passthrough to the underlying
connector to support the 20 low-level standard GitHub tools.

No LLM calls happen here. The service returns structured dicts that
the LangChain tools (or any other consumer) can pass to the LLM for
interpretation.
"""

from __future__ import annotations

from typing import Any, Optional

from backend.config import get_settings
from backend.connectors.github import GitHubClient


def _get_client() -> GitHubClient:
    """Instantiate a :class:`GitHubClient` from the global settings."""
    settings = get_settings()
    return GitHubClient(token=settings.github_token)


class GitHubService:
    """GitHub operations tailored to the PKOS use-cases."""

    def __init__(self, client: GitHubClient | None = None) -> None:
        self._client = client or _get_client()

    # ── Repositories & Access ───────────────────────────────────────

    def list_repositories(
        self,
        page_size: int = 20,
        page_offset: int = 0,
        owner: Optional[str] = None,
        include_search_index_status: bool = False,
    ) -> list[dict[str, Any]]:
        return self._client.list_repositories(
            page_size=page_size,
            page_offset=page_offset,
            owner=owner,
            include_search_index_status=include_search_index_status,
        )

    def list_repositories_by_affiliation(
        self,
        affiliation: str,
        page_size: int = 100,
        page_offset: int = 0,
    ) -> list[dict[str, Any]]:
        return self._client.list_repositories_by_affiliation(
            affiliation=affiliation,
            page_size=page_size,
            page_offset=page_offset,
        )

    def list_repositories_by_installation(
        self,
        installation_id: int,
        page_size: int = 20,
        page_offset: int = 0,
    ) -> list[dict[str, Any]]:
        return self._client.list_repositories_by_installation(
            installation_id=installation_id,
            page_size=page_size,
            page_offset=page_offset,
        )

    def list_installations(self) -> list[dict[str, Any]]:
        return self._client.list_installations()

    def list_installed_accounts(self) -> list[dict[str, Any]]:
        return self._client.list_installed_accounts()

    def list_user_orgs(self) -> list[dict[str, Any]]:
        return self._client.list_user_orgs()

    def list_user_org_memberships(self) -> list[dict[str, Any]]:
        return self._client.list_user_org_memberships()

    # ── Issues ──────────────────────────────────────────────────────

    def list_recent_issues(self, top_k: int = 20) -> list[dict[str, Any]]:
        return self._client.list_recent_issues(top_k=top_k)

    def search_issues(
        self,
        query: str,
        repository_full_name: Optional[str] = None,
        repository_id: Optional[int] = None,
        repository_url: Optional[str] = None,
        topn: int = 20,
        sort: str = "best-match",
        order: str = "desc",
        state: str = "open",
    ) -> list[dict[str, Any]]:
        return self._client.search_issues(
            query=query,
            repository_full_name=repository_full_name,
            repository_id=repository_id,
            repository_url=repository_url,
            topn=topn,
            sort=sort,
            order=order,
            state=state,
        )

    # ── Commits ─────────────────────────────────────────────────────

    def search_commits(
        self,
        query: str,
        repository_full_name: Optional[str] = None,
        repository_id: Optional[int] = None,
        repository_url: Optional[str] = None,
        org: Optional[str] = None,
        topn: int = 20,
        sort: str = "best-match",
        order: str = "desc",
    ) -> list[dict[str, Any]]:
        return self._client.search_commits(
            query=query,
            repository_full_name=repository_full_name,
            repository_id=repository_id,
            repository_url=repository_url,
            org=org,
            topn=topn,
            sort=sort,
            order=order,
        )

    # ── Pull Requests ───────────────────────────────────────────────

    def get_pr_info(
        self, repository_full_name: str, pr_number: int
    ) -> dict[str, Any]:
        return self._client.get_pr_info(repository_full_name, pr_number)

    def get_users_recent_prs_in_repo(
        self,
        repository_full_name: str,
        limit: int = 20,
        state: str = "all",
        include_diff: bool = False,
        include_comments: bool = False,
    ) -> list[dict[str, Any]]:
        return self._client.get_users_recent_prs_in_repo(
            repository_full_name=repository_full_name,
            limit=limit,
            state=state,
            include_diff=include_diff,
            include_comments=include_comments,
        )

    def list_pr_changed_filenames(
        self, repo_full_name: str, pr_number: int
    ) -> list[str]:
        return self._client.list_pr_changed_filenames(
            repo_full_name, pr_number
        )

    def fetch_pr_file_patch(
        self, repo_full_name: str, pr_number: int, path: str
    ) -> str:
        return self._client.fetch_pr_file_patch(
            repo_full_name, pr_number, path
        )

    def fetch_pr_comments(
        self, repo_full_name: str, pr_number: int
    ) -> list[dict[str, Any]]:
        return self._client.fetch_pr_comments(repo_full_name, pr_number)

    def list_pull_request_reviews(
        self, repo_full_name: str, pr_number: int
    ) -> list[dict[str, Any]]:
        return self._client.list_pull_request_reviews(
            repo_full_name, pr_number
        )

    def list_pull_request_review_threads(
        self, repo_full_name: str, pr_number: int
    ) -> list[dict[str, Any]]:
        return self._client.list_pull_request_review_threads(
            repo_full_name, pr_number
        )

    # ── GitHub Actions ──────────────────────────────────────────────

    def fetch_workflow_run_artifacts(
        self, repo_full_name: str, run_id: int, name: Optional[str] = None
    ) -> list[dict[str, Any]]:
        return self._client.fetch_workflow_run_artifacts(
            repo_full_name, run_id, name
        )

    def fetch_workflow_run_jobs(
        self, repo_full_name: str, run_id: int
    ) -> list[dict[str, Any]]:
        return self._client.fetch_workflow_run_jobs(
            repo_full_name, run_id
        )

    def fetch_commit_workflow_runs(
        self, repo_full_name: str, commit_sha: str
    ) -> list[dict[str, Any]]:
        return self._client.fetch_commit_workflow_runs(
            repo_full_name, commit_sha
        )
