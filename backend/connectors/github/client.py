"""GitHub API client.

Low-level wrapper around **PyGithub** that handles authentication,
pagination, and error translation.  Returns plain Python dicts/lists —
no PyGithub objects leak out.

This module is intentionally free of any LangChain, LLM, or PKOS
business-logic imports.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from github import Auth, Github, GithubException, RateLimitExceededException

from backend.connectors.github.exceptions import (
    GitHubAPIError,
    GitHubAuthenticationError,
    GitHubNotFoundError,
    GitHubRateLimitError,
)


class GitHubClient:
    """Thin, typed façade over the GitHub REST API via *PyGithub*.

    Parameters
    ----------
    token:
        A GitHub Personal Access Token (classic or fine-grained).
    per_page:
        Default page size used when paginating list endpoints.
    """

    def __init__(self, token: str, per_page: int = 30) -> None:
        if not token:
            raise GitHubAuthenticationError(
                "A GitHub token is required.  "
                "Set the GITHUB_TOKEN environment variable."
            )
        self._github = Github(auth=Auth.Token(token), per_page=per_page)
        self._repo_cache: dict[str, Any] = {}

    # ── helpers ─────────────────────────────────────────────────────

    def _get_repo(self, owner: str, repo: str) -> Any:
        """Return a cached PyGithub ``Repository`` object.

        Multiple connector methods called on the same repository now
        share a single ``GET /repos/{owner}/{repo}`` round-trip instead
        of each making their own.
        """
        key = f"{owner}/{repo}"
        if key not in self._repo_cache:
            self._repo_cache[key] = self._github.get_repo(key)
        return self._repo_cache[key]

    def _handle_exception(self, exc: GithubException) -> None:  # noqa: PLR6301
        """Translate a *PyGithub* exception into a connector exception."""
        status = exc.status
        msg = str(exc.data) if exc.data else str(exc)
        if isinstance(exc, RateLimitExceededException):
            raise GitHubRateLimitError(msg, status=status) from exc
        if status == 401:
            raise GitHubAuthenticationError(msg, status=status) from exc
        if status == 404:
            raise GitHubNotFoundError(msg, status=status) from exc
        raise GitHubAPIError(msg, status=status) from exc

    @staticmethod
    def _paginate(paginated_list: Any, limit: int) -> list[Any]:
        """Return up to *limit* items from a PyGithub ``PaginatedList``."""
        items: list[Any] = []
        for item in paginated_list:
            items.append(item)
            if len(items) >= limit:
                break
        return items

    # ── user ────────────────────────────────────────────────────────

    def get_authenticated_user(self) -> dict[str, Any]:
        """Return profile information for the authenticated user."""
        try:
            user = self._github.get_user()
            return {
                "login": user.login,
                "name": user.name,
                "bio": user.bio,
                "public_repos": user.public_repos,
                "followers": user.followers,
                "following": user.following,
                "created_at": user.created_at.isoformat() if user.created_at else None,
                "avatar_url": user.avatar_url,
                "html_url": user.html_url,
            }
        except GithubException as exc:
            self._handle_exception(exc)
            return {}  # unreachable — keeps mypy happy

    # ── repositories ────────────────────────────────────────────────

    def list_repositories(
        self,
        sort: str = "updated",
        direction: str = "desc",
        limit: int = 30,
    ) -> list[dict[str, Any]]:
        """List repositories owned by the authenticated user.

        Parameters
        ----------
        sort:
            One of ``"created"``, ``"updated"``, ``"pushed"``, ``"full_name"``.
        direction:
            ``"asc"`` or ``"desc"``.
        limit:
            Maximum number of repositories to return.
        """
        try:
            repos = self._github.get_user().get_repos(
                sort=sort, direction=direction
            )
            return [self._repo_to_dict(r) for r in self._paginate(repos, limit)]
        except GithubException as exc:
            self._handle_exception(exc)
            return []

    def get_repository(self, owner: str, repo: str) -> dict[str, Any]:
        """Return detailed information about a single repository."""
        try:
            r = self._get_repo(owner, repo)
            return self._repo_to_dict(r, detailed=True)
        except GithubException as exc:
            self._handle_exception(exc)
            return {}

    def get_repository_readme(self, owner: str, repo: str) -> str:
        """Return the decoded README content (UTF-8)."""
        try:
            readme = self._get_repo(owner, repo).get_readme()
            return readme.decoded_content.decode("utf-8", errors="replace")
        except GithubException as exc:
            if exc.status == 404:
                return ""
            self._handle_exception(exc)
            return ""

    def get_repository_languages(self, owner: str, repo: str) -> dict[str, int]:
        """Return ``{language: bytes}`` mapping for a repository."""
        try:
            return dict(self._get_repo(owner, repo).get_languages())
        except GithubException as exc:
            self._handle_exception(exc)
            return {}

    # ── commits ─────────────────────────────────────────────────────

    def list_commits(
        self,
        owner: str,
        repo: str,
        since: datetime | None = None,
        until: datetime | None = None,
        limit: int = 30,
    ) -> list[dict[str, Any]]:
        """List commits, optionally filtered by date range."""
        try:
            kwargs: dict[str, Any] = {}
            if since:
                kwargs["since"] = since
            if until:
                kwargs["until"] = until
            commits = self._get_repo(owner, repo).get_commits(**kwargs)
            return [self._commit_to_dict(c) for c in self._paginate(commits, limit)]
        except GithubException as exc:
            self._handle_exception(exc)
            return []

    # ── issues ──────────────────────────────────────────────────────

    def list_issues(
        self,
        owner: str,
        repo: str,
        state: str = "open",
        limit: int = 30,
    ) -> list[dict[str, Any]]:
        """List issues (excluding pull requests) for a repository."""
        try:
            issues = self._get_repo(owner, repo).get_issues(state=state)
            results: list[dict[str, Any]] = []
            for issue in issues:
                if issue.pull_request is not None:
                    continue  # skip PRs surfaced as issues
                results.append(self._issue_to_dict(issue))
                if len(results) >= limit:
                    break
            return results
        except GithubException as exc:
            self._handle_exception(exc)
            return []

    def create_issue(
        self,
        owner: str,
        repo: str,
        title: str,
        body: str = "",
        labels: list[str] | None = None,
    ) -> dict[str, Any]:
        """Create a new issue in a repository."""
        try:
            kwargs: dict[str, Any] = {"title": title, "body": body}
            if labels:
                kwargs["labels"] = labels
            issue = self._get_repo(owner, repo).create_issue(**kwargs)
            return self._issue_to_dict(issue)
        except GithubException as exc:
            self._handle_exception(exc)
            return {}

    # ── pull requests ───────────────────────────────────────────────

    def list_pull_requests(
        self,
        owner: str,
        repo: str,
        state: str = "open",
        limit: int = 30,
    ) -> list[dict[str, Any]]:
        """List pull requests for a repository."""
        try:
            prs = self._get_repo(owner, repo).get_pulls(
                state=state, sort="updated", direction="desc"
            )
            return [self._pr_to_dict(pr) for pr in self._paginate(prs, limit)]
        except GithubException as exc:
            self._handle_exception(exc)
            return []

    def get_pull_request(
        self, owner: str, repo: str, number: int
    ) -> dict[str, Any]:
        """Return details of a single pull request."""
        try:
            pr = self._get_repo(owner, repo).get_pull(number)
            return self._pr_to_dict(pr, detailed=True)
        except GithubException as exc:
            self._handle_exception(exc)
            return {}

    def get_pull_request_files(
        self, owner: str, repo: str, number: int
    ) -> list[dict[str, Any]]:
        """Return the files changed in a pull request."""
        try:
            pr = self._get_repo(owner, repo).get_pull(number)
            return [
                {
                    "filename": f.filename,
                    "status": f.status,
                    "additions": f.additions,
                    "deletions": f.deletions,
                    "changes": f.changes,
                    "patch": (f.patch or "")[:500],  # truncate large patches
                }
                for f in pr.get_files()
            ]
        except GithubException as exc:
            self._handle_exception(exc)
            return []

    # ── dict serialisation helpers ──────────────────────────────────

    @staticmethod
    def _repo_to_dict(repo: Any, *, detailed: bool = False) -> dict[str, Any]:
        """Convert a PyGithub ``Repository`` to a plain dict."""
        data: dict[str, Any] = {
            "name": repo.name,
            "full_name": repo.full_name,
            "owner": repo.owner.login,
            "description": repo.description,
            "html_url": repo.html_url,
            "language": repo.language,
            "stargazers_count": repo.stargazers_count,
            "forks_count": repo.forks_count,
            "open_issues_count": repo.open_issues_count,
            "private": repo.private,
            "fork": repo.fork,
            "created_at": repo.created_at.isoformat() if repo.created_at else None,
            "updated_at": repo.updated_at.isoformat() if repo.updated_at else None,
            "pushed_at": repo.pushed_at.isoformat() if repo.pushed_at else None,
        }
        if detailed:
            data.update(
                {
                    "default_branch": repo.default_branch,
                    "topics": repo.get_topics(),
                    "license": repo.license.name if repo.license else None,
                    "size": repo.size,
                    "watchers_count": repo.watchers_count,
                    "archived": repo.archived,
                }
            )
        return data

    @staticmethod
    def _commit_to_dict(commit: Any) -> dict[str, Any]:
        """Convert a PyGithub ``Commit`` to a plain dict."""
        return {
            "sha": commit.sha[:7],
            "message": commit.commit.message,
            "author": commit.commit.author.name if commit.commit.author else None,
            "date": (
                commit.commit.author.date.isoformat()
                if commit.commit.author and commit.commit.author.date
                else None
            ),
            "html_url": commit.html_url,
        }

    @staticmethod
    def _issue_to_dict(issue: Any) -> dict[str, Any]:
        """Convert a PyGithub ``Issue`` to a plain dict."""
        return {
            "number": issue.number,
            "title": issue.title,
            "state": issue.state,
            "body": (issue.body or "")[:500],
            "labels": [l.name for l in issue.labels],
            "created_at": issue.created_at.isoformat() if issue.created_at else None,
            "updated_at": issue.updated_at.isoformat() if issue.updated_at else None,
            "html_url": issue.html_url,
        }

    @staticmethod
    def _pr_to_dict(pr: Any, *, detailed: bool = False) -> dict[str, Any]:
        """Convert a PyGithub ``PullRequest`` to a plain dict."""
        data: dict[str, Any] = {
            "number": pr.number,
            "title": pr.title,
            "state": pr.state,
            "created_at": pr.created_at.isoformat() if pr.created_at else None,
            "updated_at": pr.updated_at.isoformat() if pr.updated_at else None,
            "merged_at": pr.merged_at.isoformat() if pr.merged_at else None,
            "html_url": pr.html_url,
            "user": pr.user.login if pr.user else None,
        }
        if detailed:
            data.update(
                {
                    "body": (pr.body or "")[:1000],
                    "additions": pr.additions,
                    "deletions": pr.deletions,
                    "changed_files": pr.changed_files,
                    "mergeable": pr.mergeable,
                    "head_ref": pr.head.ref,
                    "base_ref": pr.base.ref,
                }
            )
        return data
