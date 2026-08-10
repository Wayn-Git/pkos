"""GitHub service — PKOS business logic on top of the GitHub connector.

This module answers *PKOS-level* questions such as "What have I been
working on recently?" by composing low-level :class:`GitHubClient`
calls, filtering, ranking, and reshaping the data.

No LLM calls happen here.  The service returns structured dicts that
the LangChain tools (or any other consumer) can pass to the LLM for
interpretation.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from typing import Any

from backend.config import get_settings
from backend.connectors.github import GitHubClient

# Shared thread pool for parallelising independent API calls.
# A modest pool size avoids hammering GitHub's rate limits.
_POOL = ThreadPoolExecutor(max_workers=5)


def _get_client() -> GitHubClient:
    """Instantiate a :class:`GitHubClient` from the global settings."""
    return GitHubClient(token=get_settings().github_token)


class GitHubService:
    """High-level GitHub operations tailored to the PKOS use-cases.

    Parameters
    ----------
    client:
        An optional pre-built :class:`GitHubClient`.  When *None* the
        service creates one from the application settings automatically.
    """

    def __init__(self, client: GitHubClient | None = None) -> None:
        self._client = client or _get_client()

    # ── profile ─────────────────────────────────────────────────────

    def get_profile(self) -> dict[str, Any]:
        """Return the authenticated user's GitHub profile."""
        return self._client.get_authenticated_user()

    # ── repositories ────────────────────────────────────────────────

    def get_recent_repositories(
        self, days: int = 30, limit: int = 10
    ) -> dict[str, Any]:
        """Repositories pushed to within the last *days* days.

        Use case: *"What repositories have I been actively working on?"*
        """
        cutoff = datetime.now(tz=timezone.utc) - timedelta(days=days)
        repos = self._client.list_repositories(
            sort="pushed", direction="desc", limit=limit * 2
        )
        recent = [
            r
            for r in repos
            if r.get("pushed_at") and r["pushed_at"] >= cutoff.isoformat()
        ][:limit]
        return {
            "days": days,
            "cutoff": cutoff.isoformat(),
            "count": len(recent),
            "repositories": recent,
        }

    def get_repository_summary(
        self, owner: str, repo: str
    ) -> dict[str, Any]:
        """Rich summary of a single repository.

        Use case: *"Tell me about this repository."*

        All five data fetches are independent and run **in parallel**.
        """
        client = self._client

        # Fire all independent calls concurrently
        fut_info = _POOL.submit(client.get_repository, owner, repo)
        fut_readme = _POOL.submit(client.get_repository_readme, owner, repo)
        fut_langs = _POOL.submit(client.get_repository_languages, owner, repo)
        fut_commits = _POOL.submit(client.list_commits, owner, repo, None, None, 5)
        fut_issues = _POOL.submit(client.list_issues, owner, repo, "open", 5)
        fut_prs = _POOL.submit(client.list_pull_requests, owner, repo, "open", 5)

        info = fut_info.result()
        readme = fut_readme.result()
        languages = fut_langs.result()
        recent_commits = fut_commits.result()
        open_issues = fut_issues.result()
        open_prs = fut_prs.result()

        return {
            "repository": info,
            "readme_preview": readme[:2000] if readme else None,
            "languages": languages,
            "recent_commits": recent_commits,
            "open_issues_sample": open_issues,
            "open_pull_requests_sample": open_prs,
        }

    # ── activity ────────────────────────────────────────────────────

    def get_repository_activity(
        self, owner: str, repo: str, days: int = 14
    ) -> dict[str, Any]:
        """Recent activity (commits, issues, PRs) in a single repo.

        Use case: *"What changed in this repository recently?"*

        The three API calls are independent and run **in parallel**.
        """
        since = datetime.now(tz=timezone.utc) - timedelta(days=days)
        client = self._client

        fut_commits = _POOL.submit(client.list_commits, owner, repo, since, None, 30)
        fut_issues = _POOL.submit(client.list_issues, owner, repo, "all", 20)
        fut_prs = _POOL.submit(client.list_pull_requests, owner, repo, "all", 20)

        commits = fut_commits.result()
        issues = fut_issues.result()
        prs = fut_prs.result()

        recent_issues = [
            i
            for i in issues
            if i.get("created_at") and i["created_at"] >= since.isoformat()
        ]
        recent_prs = [
            p
            for p in prs
            if p.get("updated_at") and p["updated_at"] >= since.isoformat()
        ]
        return {
            "repository": f"{owner}/{repo}",
            "days": days,
            "since": since.isoformat(),
            "commits_count": len(commits),
            "commits": commits,
            "issues_count": len(recent_issues),
            "issues": recent_issues,
            "pull_requests_count": len(recent_prs),
            "pull_requests": recent_prs,
        }

    def get_recent_activity(
        self, days: int = 7, repo_limit: int = 10, commit_limit: int = 10
    ) -> dict[str, Any]:
        """Cross-repository recent activity.

        Use case: *"What was I working on this week?"*

        Commit fetches for each active repo run **in parallel**.
        """
        since = datetime.now(tz=timezone.utc) - timedelta(days=days)
        repos = self._client.list_repositories(
            sort="pushed", direction="desc", limit=repo_limit
        )
        active_repos = [
            r
            for r in repos
            if r.get("pushed_at") and r["pushed_at"] >= since.isoformat()
        ]

        # Fan out commit fetches concurrently
        futures = {
            _POOL.submit(
                self._client.list_commits,
                r["owner"], r["name"], since, None, commit_limit,
            ): r
            for r in active_repos
        }

        activity: list[dict[str, Any]] = []
        for fut in as_completed(futures):
            r = futures[fut]
            commits = fut.result()
            activity.append(
                {
                    "repository": r["full_name"],
                    "html_url": r["html_url"],
                    "commits_count": len(commits),
                    "commits": commits,
                }
            )

        return {
            "days": days,
            "since": since.isoformat(),
            "active_repositories_count": len(activity),
            "repositories": activity,
        }

    # ── rankings / analytics ────────────────────────────────────────

    def get_most_active_repositories(
        self, days: int = 30, limit: int = 5
    ) -> dict[str, Any]:
        """Repositories ranked by commit count over the last *days*.

        Use case: *"What is my most active repository?"*

        Commit fetches for each candidate repo run **in parallel**.
        """
        since = datetime.now(tz=timezone.utc) - timedelta(days=days)
        repos = self._client.list_repositories(
            sort="pushed", direction="desc", limit=limit * 3
        )
        candidates = [
            r for r in repos
            if r.get("pushed_at") and r["pushed_at"] >= since.isoformat()
        ]

        # Fan out commit fetches concurrently
        futures = {
            _POOL.submit(
                self._client.list_commits,
                r["owner"], r["name"], since, None, 100,
            ): r
            for r in candidates
        }

        scored: list[dict[str, Any]] = []
        for fut in as_completed(futures):
            r = futures[fut]
            commits = fut.result()
            scored.append(
                {
                    "repository": r["full_name"],
                    "html_url": r["html_url"],
                    "description": r["description"],
                    "language": r["language"],
                    "commits_count": len(commits),
                    "pushed_at": r["pushed_at"],
                }
            )

        scored.sort(key=lambda x: x["commits_count"], reverse=True)
        return {
            "days": days,
            "since": since.isoformat(),
            "repositories": scored[:limit],
        }

    def get_abandoned_repositories(
        self, inactive_days: int = 90, limit: int = 10
    ) -> dict[str, Any]:
        """Repositories with no push activity for *inactive_days*.

        Use case: *"Which repositories have I stopped working on?"*
        """
        cutoff = datetime.now(tz=timezone.utc) - timedelta(days=inactive_days)
        repos = self._client.list_repositories(
            sort="pushed", direction="asc", limit=limit * 3
        )
        abandoned = [
            {
                "repository": r["full_name"],
                "html_url": r["html_url"],
                "description": r["description"],
                "language": r["language"],
                "pushed_at": r["pushed_at"],
                "created_at": r["created_at"],
            }
            for r in repos
            if r.get("pushed_at") and r["pushed_at"] < cutoff.isoformat()
            and not r.get("fork")
            and not r.get("archived", False)
        ][:limit]
        return {
            "inactive_days": inactive_days,
            "cutoff": cutoff.isoformat(),
            "count": len(abandoned),
            "repositories": abandoned,
        }

    # ── health / staleness ──────────────────────────────────────────

    def get_repository_health(
        self, owner: str, repo: str
    ) -> dict[str, Any]:
        """Health overview: open issues, stale PRs, recent commit frequency.

        Use case: *"How healthy is this repository?"*

        All four API calls are independent and run **in parallel**.
        """
        client = self._client
        thirty_days_ago = datetime.now(tz=timezone.utc) - timedelta(days=30)

        fut_info = _POOL.submit(client.get_repository, owner, repo)
        fut_commits = _POOL.submit(
            client.list_commits, owner, repo, thirty_days_ago, None, 100,
        )
        fut_issues = _POOL.submit(client.list_issues, owner, repo, "open", 50)
        fut_prs = _POOL.submit(
            client.list_pull_requests, owner, repo, "open", 50,
        )

        info = fut_info.result()
        recent_commits = fut_commits.result()
        open_issues = fut_issues.result()
        open_prs = fut_prs.result()

        stale_cutoff = (
            datetime.now(tz=timezone.utc) - timedelta(days=14)
        ).isoformat()
        stale_prs = [
            p
            for p in open_prs
            if p.get("updated_at") and p["updated_at"] < stale_cutoff
        ]

        return {
            "repository": info.get("full_name"),
            "open_issues_count": len(open_issues),
            "open_prs_count": len(open_prs),
            "stale_prs_count": len(stale_prs),
            "stale_prs": stale_prs,
            "commits_last_30_days": len(recent_commits),
            "last_pushed": info.get("pushed_at"),
        }

    def get_stale_pull_requests(
        self, days: int = 14, limit: int = 10
    ) -> dict[str, Any]:
        """Open PRs across all repos that haven't been updated in *days*.

        Use case: *"Are there any stale PRs?"*

        PR fetches for each repo run **in parallel**.
        """
        cutoff = (
            datetime.now(tz=timezone.utc) - timedelta(days=days)
        ).isoformat()
        repos = self._client.list_repositories(
            sort="pushed", direction="desc", limit=20
        )

        # Fan out PR fetches concurrently
        futures = {
            _POOL.submit(
                self._client.list_pull_requests,
                r["owner"], r["name"], "open", 20,
            ): r
            for r in repos
        }

        stale: list[dict[str, Any]] = []
        for fut in as_completed(futures):
            r = futures[fut]
            prs = fut.result()
            for pr in prs:
                if pr.get("updated_at") and pr["updated_at"] < cutoff:
                    pr["repository"] = r["full_name"]
                    stale.append(pr)

        stale.sort(key=lambda p: p.get("updated_at", ""))
        return {
            "days": days,
            "cutoff": cutoff,
            "count": len(stale[:limit]),
            "pull_requests": stale[:limit],
        }

    # ── write operations ────────────────────────────────────────────

    def create_bug_report(
        self,
        owner: str,
        repo: str,
        title: str,
        description: str,
        steps_to_reproduce: str = "",
    ) -> dict[str, Any]:
        """Create a formatted bug-report issue.

        Use case: *"Create an issue in this repository."*
        """
        parts = [f"## Description\n\n{description}"]
        if steps_to_reproduce:
            parts.append(f"## Steps to Reproduce\n\n{steps_to_reproduce}")
        body = "\n\n".join(parts)
        return self._client.create_issue(
            owner, repo, title=title, body=body, labels=["bug"]
        )
