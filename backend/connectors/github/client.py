"""GitHub API client.

Low-level wrapper around **PyGithub** that handles authentication,
pagination, and error translation. Returns plain Python dicts/lists —
no PyGithub objects leak out.
"""

from __future__ import annotations

from typing import Any, Optional

from github import Auth, Github, GithubException, RateLimitExceededException

from backend.connectors.github.exceptions import (
    GitHubAPIError,
    GitHubAuthenticationError,
    GitHubNotFoundError,
    GitHubRateLimitError,
)


class GitHubClient:
    """Thin, typed façade over the GitHub REST API via *PyGithub*."""

    def __init__(self, token: str, per_page: int = 30) -> None:
        if not token:
            raise GitHubAuthenticationError(
                "A GitHub token is required.  "
                "Set the GITHUB_TOKEN environment variable."
            )
        self._github = Github(auth=Auth.Token(token), per_page=per_page)
        self._repo_cache: dict[str, Any] = {}

    # ── helpers ─────────────────────────────────────────────────────

    def _get_repo(self, repo_full_name: str) -> Any:
        if repo_full_name not in self._repo_cache:
            self._repo_cache[repo_full_name] = self._github.get_repo(repo_full_name)
        return self._repo_cache[repo_full_name]

    def _handle_exception(self, exc: GithubException) -> None:
        status = exc.status
        msg = str(exc.data) if exc.data else str(exc)
        if isinstance(exc, RateLimitExceededException):
            raise GitHubRateLimitError(msg, status=status) from exc
        if status == 401:
            raise GitHubAuthenticationError(msg, status=status) from exc
        if status == 404:
            raise GitHubNotFoundError(msg, status=status) from exc
        raise GitHubAPIError(msg, status=status) from exc

    def _raw_get(self, url: str) -> Any:
        """Helper to make raw GET requests via PyGithub's requester."""
        headers, data = self._github._Github__requester.requestJsonAndCheck("GET", url)
        return data

    @staticmethod
    def _paginate(paginated_list: Any, limit: int, offset: int = 0) -> list[Any]:
        items: list[Any] = []
        for i, item in enumerate(paginated_list):
            if i < offset:
                continue
            items.append(item)
            if len(items) >= limit:
                break
        return items

    # ── Repositories & Access ───────────────────────────────────────

    def list_repositories(
        self,
        page_size: int = 20,
        page_offset: int = 0,
        owner: Optional[str] = None,
        include_search_index_status: bool = False,
    ) -> list[dict[str, Any]]:
        try:
            if owner:
                repos = self._github.get_user(owner).get_repos()
            else:
                repos = self._github.get_user().get_repos()
            
            results = []
            for r in self._paginate(repos, page_size, page_offset):
                d = self._repo_to_dict(r)
                if include_search_index_status:
                    # In a real app we'd fetch search index status; for now just add key
                    d["search_index_status"] = "unknown"
                results.append(d)
            return results
        except GithubException as exc:
            self._handle_exception(exc)
            return []

    def list_repositories_by_affiliation(
        self,
        affiliation: str,
        page_size: int = 100,
        page_offset: int = 0,
    ) -> list[dict[str, Any]]:
        try:
            repos = self._github.get_user().get_repos(affiliation=affiliation)
            return [
                self._repo_to_dict(r)
                for r in self._paginate(repos, page_size, page_offset)
            ]
        except GithubException as exc:
            self._handle_exception(exc)
            return []

    def list_repositories_by_installation(
        self,
        installation_id: int,
        page_size: int = 20,
        page_offset: int = 0,
    ) -> list[dict[str, Any]]:
        try:
            url = f"/user/installations/{installation_id}/repositories?per_page={page_size}&page={(page_offset//page_size)+1}"
            data = self._raw_get(url)
            return data.get("repositories", [])
        except GithubException as exc:
            self._handle_exception(exc)
            return []

    def list_installations(self) -> list[dict[str, Any]]:
        try:
            data = self._raw_get("/user/installations")
            return data.get("installations", [])
        except GithubException as exc:
            self._handle_exception(exc)
            return []

    def list_installed_accounts(self) -> list[dict[str, Any]]:
        try:
            installations = self.list_installations()
            return [inst.get("account", {}) for inst in installations]
        except GithubException as exc:
            self._handle_exception(exc)
            return []

    def list_user_orgs(self) -> list[dict[str, Any]]:
        try:
            orgs = self._github.get_user().get_orgs()
            return [
                {"login": o.login, "id": o.id, "url": o.url}
                for o in orgs
            ]
        except GithubException as exc:
            self._handle_exception(exc)
            return []

    def list_user_org_memberships(self) -> list[dict[str, Any]]:
        try:
            data = self._raw_get("/user/memberships/orgs")
            return data if isinstance(data, list) else []
        except GithubException as exc:
            self._handle_exception(exc)
            return []

    # ── Issues ──────────────────────────────────────────────────────

    def list_recent_issues(self, top_k: int = 20) -> list[dict[str, Any]]:
        try:
            issues = self._github.get_user().get_issues(filter="all", state="all", sort="updated", direction="desc")
            return [self._issue_to_dict(i) for i in self._paginate(issues, top_k)]
        except GithubException as exc:
            self._handle_exception(exc)
            return []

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
        try:
            q = f"{query} state:{state}"
            if repository_full_name:
                q += f" repo:{repository_full_name}"
            kwargs = {}
            if sort != "best-match":
                kwargs["sort"] = sort
            if order:
                kwargs["order"] = order
            issues = self._github.search_issues(query=q, **kwargs)
            return [self._issue_to_dict(i) for i in self._paginate(issues, topn)]
        except GithubException as exc:
            self._handle_exception(exc)
            return []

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
        try:
            if not query and repository_full_name:
                # Shortcut to list recent commits in a repo
                repo = self._get_repo(repository_full_name)
                commits = repo.get_commits()
                return [self._commit_to_dict(c) for c in self._paginate(commits, topn)]
            
            q = query
            if repository_full_name:
                q += f" repo:{repository_full_name}"
            if org:
                q += f" org:{org}"
                
            kwargs = {}
            if sort != "best-match":
                kwargs["sort"] = sort
            if order:
                kwargs["order"] = order
            commits = self._github.search_commits(query=q, **kwargs)
            return [self._commit_to_dict(c) for c in self._paginate(commits, topn)]
        except GithubException as exc:
            self._handle_exception(exc)
            return []

    # ── Pull Requests ───────────────────────────────────────────────

    def get_pr_info(
        self, repository_full_name: str, pr_number: int
    ) -> dict[str, Any]:
        try:
            repo = self._get_repo(repository_full_name)
            pr = repo.get_pull(pr_number)
            return self._pr_to_dict(pr, detailed=True)
        except GithubException as exc:
            self._handle_exception(exc)
            return {}

    def get_users_recent_prs_in_repo(
        self,
        repository_full_name: str,
        limit: int = 20,
        state: str = "all",
        include_diff: bool = False,
        include_comments: bool = False,
    ) -> list[dict[str, Any]]:
        try:
            username = self._github.get_user().login
            q = f"is:pr repo:{repository_full_name} author:{username}"
            if state != "all":
                q += f" state:{state}"
            
            issues = self._github.search_issues(query=q, sort="updated", order="desc")
            results = []
            repo = self._get_repo(repository_full_name)
            
            for i in self._paginate(issues, limit):
                pr = repo.get_pull(i.number)
                d = self._pr_to_dict(pr, detailed=True)
                
                # These operations can be expensive, only fetch if requested
                if include_diff:
                    d["diff"] = self._raw_get(f"/repos/{repository_full_name}/pulls/{i.number}") # or pr.diff_url
                if include_comments:
                    d["comments"] = [c.body for c in pr.get_issue_comments()]
                results.append(d)
            return results
        except GithubException as exc:
            self._handle_exception(exc)
            return []

    def list_pr_changed_filenames(
        self, repo_full_name: str, pr_number: int
    ) -> list[str]:
        try:
            repo = self._get_repo(repo_full_name)
            pr = repo.get_pull(pr_number)
            return [f.filename for f in pr.get_files()]
        except GithubException as exc:
            self._handle_exception(exc)
            return []

    def fetch_pr_file_patch(
        self, repo_full_name: str, pr_number: int, path: str
    ) -> str:
        try:
            repo = self._get_repo(repo_full_name)
            pr = repo.get_pull(pr_number)
            for f in pr.get_files():
                if f.filename == path:
                    return f.patch or ""
            return ""
        except GithubException as exc:
            self._handle_exception(exc)
            return ""

    def fetch_pr_comments(
        self, repo_full_name: str, pr_number: int
    ) -> list[dict[str, Any]]:
        try:
            repo = self._get_repo(repo_full_name)
            pr = repo.get_pull(pr_number)
            timeline = []
            
            for c in pr.get_issue_comments():
                timeline.append({
                    "type": "issue_comment",
                    "user": c.user.login,
                    "body": c.body,
                    "created_at": c.created_at.isoformat(),
                })
            for r in pr.get_reviews():
                timeline.append({
                    "type": "review",
                    "user": r.user.login if r.user else "Unknown",
                    "body": r.body,
                    "state": r.state,
                    "created_at": r.submitted_at.isoformat() if r.submitted_at else None,
                })
            for c in pr.get_review_comments():
                timeline.append({
                    "type": "review_comment",
                    "user": c.user.login,
                    "body": c.body,
                    "path": c.path,
                    "created_at": c.created_at.isoformat(),
                })
                
            timeline.sort(key=lambda x: x["created_at"] or "")
            return timeline
        except GithubException as exc:
            self._handle_exception(exc)
            return []

    def list_pull_request_reviews(
        self, repo_full_name: str, pr_number: int
    ) -> list[dict[str, Any]]:
        try:
            repo = self._get_repo(repo_full_name)
            pr = repo.get_pull(pr_number)
            return [
                {
                    "id": r.id,
                    "user": r.user.login if r.user else "Unknown",
                    "body": r.body,
                    "state": r.state,
                    "submitted_at": r.submitted_at.isoformat() if r.submitted_at else None,
                }
                for r in pr.get_reviews()
            ]
        except GithubException as exc:
            self._handle_exception(exc)
            return []

    def list_pull_request_review_threads(
        self, repo_full_name: str, pr_number: int
    ) -> list[dict[str, Any]]:
        try:
            repo = self._get_repo(repo_full_name)
            pr = repo.get_pull(pr_number)
            return [
                {
                    "id": c.id,
                    "user": c.user.login,
                    "body": c.body,
                    "path": c.path,
                    "in_reply_to_id": c.in_reply_to_id,
                }
                for c in pr.get_review_comments()
            ]
        except GithubException as exc:
            self._handle_exception(exc)
            return []

    # ── GitHub Actions ──────────────────────────────────────────────

    def fetch_workflow_run_artifacts(
        self, repo_full_name: str, run_id: int, name: Optional[str] = None
    ) -> list[dict[str, Any]]:
        try:
            data = self._raw_get(f"/repos/{repo_full_name}/actions/runs/{run_id}/artifacts")
            artifacts = data.get("artifacts", [])
            if name:
                artifacts = [a for a in artifacts if a.get("name") == name]
            return artifacts
        except GithubException as exc:
            self._handle_exception(exc)
            return []

    def fetch_workflow_run_jobs(
        self, repo_full_name: str, run_id: int
    ) -> list[dict[str, Any]]:
        try:
            data = self._raw_get(f"/repos/{repo_full_name}/actions/runs/{run_id}/jobs")
            return data.get("jobs", [])
        except GithubException as exc:
            self._handle_exception(exc)
            return []

    def fetch_commit_workflow_runs(
        self, repo_full_name: str, commit_sha: str
    ) -> list[dict[str, Any]]:
        try:
            data = self._raw_get(f"/repos/{repo_full_name}/actions/runs?head_sha={commit_sha}")
            return data.get("workflow_runs", [])
        except GithubException as exc:
            self._handle_exception(exc)
            return []

    # ── dict serialisation helpers ──────────────────────────────────

    @staticmethod
    def _repo_to_dict(repo: Any, *, detailed: bool = False) -> dict[str, Any]:
        data: dict[str, Any] = {
            "name": repo.name,
            "full_name": repo.full_name,
            "owner": repo.owner.login if repo.owner else None,
            "description": repo.description,
            "html_url": repo.html_url,
            "language": repo.language,
            "stargazers_count": repo.stargazers_count,
            "forks_count": repo.forks_count,
            "open_issues_count": repo.open_issues_count,
            "private": repo.private,
            "archived": getattr(repo, "archived", False),
        }
        if detailed:
            data.update({
                "default_branch": repo.default_branch,
                "topics": repo.get_topics() if hasattr(repo, "get_topics") else [],
            })
        return data

    @staticmethod
    def _commit_to_dict(commit: Any) -> dict[str, Any]:
        return {
            "sha": commit.sha[:7] if commit.sha else "",
            "message": commit.commit.message if commit.commit else "",
            "author": commit.commit.author.name if commit.commit and commit.commit.author else None,
            "date": commit.commit.author.date.isoformat() if commit.commit and commit.commit.author and commit.commit.author.date else None,
            "html_url": commit.html_url,
        }

    @staticmethod
    def _issue_to_dict(issue: Any) -> dict[str, Any]:
        return {
            "number": issue.number,
            "title": issue.title,
            "state": issue.state,
            "body": (issue.body or "")[:500],
            "labels": [l.name for l in issue.labels],
            "html_url": issue.html_url,
        }

    @staticmethod
    def _pr_to_dict(pr: Any, *, detailed: bool = False) -> dict[str, Any]:
        data: dict[str, Any] = {
            "number": pr.number,
            "title": pr.title,
            "state": pr.state,
            "html_url": pr.html_url,
            "user": pr.user.login if pr.user else None,
        }
        if detailed:
            data.update({
                "body": (pr.body or "")[:1000],
                "additions": pr.additions,
                "deletions": pr.deletions,
                "changed_files": pr.changed_files,
                "mergeable": pr.mergeable,
            })
        return data
