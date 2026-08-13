"""GitHub LangChain tools for the PKOS agent.

Each ``@tool`` is a thin wrapper around :class:`GitHubService`.
The docstrings are intentionally verbose because the LLM reads them to
decide *when* to call each tool.

Usage::

    from backend.tools.github_tools import get_github_tools

    tools = get_github_tools()
    agent = create_agent(llm, tools=tools)
"""

from __future__ import annotations

from functools import lru_cache
from typing import Optional

from langchain_core.tools import tool

from backend.services.github_service import GitHubService
from backend.tools._util import to_json, tool_error_handler


@lru_cache(maxsize=1)
def _service() -> GitHubService:
    """Cached singleton — the service (and its underlying client) is
    created once per process, not on every tool call."""
    return GitHubService()


# ── Repositories & Access ───────────────────────────────────────────

@tool
@tool_error_handler
def list_repositories(
    page_size: int = 20,
    page_offset: int = 0,
    owner: Optional[str] = None,
    include_search_index_status: bool = False,
) -> str:
    """Lists repositories accessible to the authenticated GitHub account.

    This is the general-purpose repository discovery tool. Use it when you
    need to determine which repositories the connected GitHub account can access.

    Args:
        page_size: Maximum number of repositories to return. Default: 20.
        page_offset: Zero-based pagination offset. Default: 0.
        owner: Restricts results to repositories owned by a specific user or org.
        include_search_index_status: Includes metadata indicating whether
            repository code-search indexing is available.
    """
    return to_json(_service().list_repositories(
        page_size=page_size,
        page_offset=page_offset,
        owner=owner,
        include_search_index_status=include_search_index_status,
    ))

@tool
@tool_error_handler
def list_repositories_by_affiliation(
    affiliation: str,
    page_size: int = 100,
    page_offset: int = 0,
) -> str:
    """Lists repositories accessible based on GitHub affiliation.

    Affiliation describes how the user is related to the repository, such as
    being the owner, collaborator, or organization member.

    Args:
        affiliation: GitHub affiliation filter (e.g. "owner", "collaborator",
            "organization_member").
        page_size: Maximum number of results. Default: 100.
        page_offset: Zero-based pagination offset. Default: 0.
    """
    return to_json(_service().list_repositories_by_affiliation(
        affiliation=affiliation,
        page_size=page_size,
        page_offset=page_offset,
    ))

@tool
@tool_error_handler
def list_repositories_by_installation(
    installation_id: int,
    page_size: int = 20,
    page_offset: int = 0,
) -> str:
    """Lists repositories accessible through a specific GitHub App installation.

    Args:
        installation_id: GitHub App installation ID.
        page_size: Maximum number of repositories. Default: 20.
        page_offset: Pagination offset. Default: 0.
    """
    return to_json(_service().list_repositories_by_installation(
        installation_id=installation_id,
        page_size=page_size,
        page_offset=page_offset,
    ))

@tool
@tool_error_handler
def list_installations() -> str:
    """Lists all organizations where the user has installed the GitHub App."""
    return to_json(_service().list_installations())

@tool
@tool_error_handler
def list_installed_accounts() -> str:
    """Lists all accounts where the user has installed the GitHub App."""
    return to_json(_service().list_installed_accounts())

@tool
@tool_error_handler
def list_user_orgs() -> str:
    """Lists organizations that the authenticated GitHub user belongs to."""
    return to_json(_service().list_user_orgs())

@tool
@tool_error_handler
def list_user_org_memberships() -> str:
    """Lists the authenticated user's organization memberships."""
    return to_json(_service().list_user_org_memberships())


# ── Issues ──────────────────────────────────────────────────────────

@tool
@tool_error_handler
def list_recent_issues(top_k: int = 20) -> str:
    """Returns the most recent GitHub issues accessible to the user.

    Use this when you want a quick overview of recent issues without
    constructing a search query.

    Args:
        top_k: Maximum number of issues to return. Default: 20.
    """
    return to_json(_service().list_recent_issues(top_k=top_k))

@tool
@tool_error_handler
def search_issues(
    query: str,
    repository_full_name: Optional[str] = None,
    repository_id: Optional[int] = None,
    repository_url: Optional[str] = None,
    topn: int = 20,
    sort: str = "best-match",
    order: str = "desc",
    state: str = "open",
) -> str:
    """Searches GitHub issues using GitHub's issue-search syntax.

    Args:
        query: GitHub issue search query.
        repository_full_name: Restricts search to a repository (owner/name).
        repository_id: Restricts search using a repository ID.
        repository_url: Restricts search using a repository URL.
        topn: Maximum number of results. Default: 20.
        sort: "best-match", "created", "updated", "comments", "reactions", or "interactions".
        order: "asc" or "desc".
        state: "open" or "closed".
    """
    return to_json(_service().search_issues(
        query=query,
        repository_full_name=repository_full_name,
        repository_id=repository_id,
        repository_url=repository_url,
        topn=topn,
        sort=sort,
        order=order,
        state=state,
    ))


# ── Commits ─────────────────────────────────────────────────────────

@tool
@tool_error_handler
def search_commits(
    query: str,
    repository_full_name: Optional[str] = None,
    repository_id: Optional[int] = None,
    repository_url: Optional[str] = None,
    org: Optional[str] = None,
    topn: int = 20,
    sort: str = "best-match",
    order: str = "desc",
) -> str:
    """Searches GitHub commits globally, by organization, or within repos.

    Can also be used to retrieve recent commits from a repository by providing
    an empty query string ("") and specifying repository_full_name.

    Args:
        query: Commit search text.
        repository_full_name: Repository restriction.
        repository_id: Repository ID restriction.
        repository_url: Repository URL restriction.
        org: Organization restriction.
        topn: Maximum results. Default: 20.
        sort: "best-match", "author-date", or "committer-date".
        order: "asc" or "desc".
    """
    return to_json(_service().search_commits(
        query=query,
        repository_full_name=repository_full_name,
        repository_id=repository_id,
        repository_url=repository_url,
        org=org,
        topn=topn,
        sort=sort,
        order=order,
    ))


# ── Pull Requests ───────────────────────────────────────────────────

@tool
@tool_error_handler
def get_pr_info(repository_full_name: str, pr_number: int) -> str:
    """Retrieves metadata about a specific pull request.

    Does not provide the actual code diff.
    """
    return to_json(_service().get_pr_info(
        repository_full_name=repository_full_name,
        pr_number=pr_number,
    ))

@tool
@tool_error_handler
def get_users_recent_prs_in_repo(
    repository_full_name: str,
    limit: int = 20,
    state: str = "all",
    include_diff: bool = False,
    include_comments: bool = False,
) -> str:
    """Lists recent pull requests created by the authenticated user in a repo.

    Args:
        repository_full_name: Repository in owner/name format.
        limit: Maximum PRs returned. Default: 20.
        state: "open", "closed", or "all". Default: "all".
        include_diff: Include PR diff. Default: false.
        include_comments: Include PR comments. Default: false.
    """
    return to_json(_service().get_users_recent_prs_in_repo(
        repository_full_name=repository_full_name,
        limit=limit,
        state=state,
        include_diff=include_diff,
        include_comments=include_comments,
    ))

@tool
@tool_error_handler
def list_pr_changed_filenames(
    repo_full_name: str,
    pr_number: int,
) -> str:
    """Lists every filename changed by a specific pull request.

    Use this as an important discovery step before requesting individual
    file patches.
    """
    return to_json(_service().list_pr_changed_filenames(
        repo_full_name=repo_full_name,
        pr_number=pr_number,
    ))

@tool
@tool_error_handler
def fetch_pr_file_patch(
    repo_full_name: str,
    pr_number: int,
    path: str,
) -> str:
    """Retrieves the patch/diff for one specific changed file in a PR.

    The path must exactly match a path returned by list_pr_changed_filenames.
    """
    return to_json(_service().fetch_pr_file_patch(
        repo_full_name=repo_full_name,
        pr_number=pr_number,
        path=path,
    ))

@tool
@tool_error_handler
def fetch_pr_comments(
    repo_full_name: str,
    pr_number: int,
) -> str:
    """Retrieves the discussion timeline of a merged PR.

    Combines issue comments, inline review comments, and review submissions.
    """
    return to_json(_service().fetch_pr_comments(
        repo_full_name=repo_full_name,
        pr_number=pr_number,
    ))

@tool
@tool_error_handler
def list_pull_request_reviews(
    repo_full_name: str,
    pr_number: int,
) -> str:
    """Lists formal review submissions on a pull request."""
    return to_json(_service().list_pull_request_reviews(
        repo_full_name=repo_full_name,
        pr_number=pr_number,
    ))

@tool
@tool_error_handler
def list_pull_request_review_threads(
    repo_full_name: str,
    pr_number: int,
) -> str:
    """Lists inline review threads on a PR, including resolution status."""
    return to_json(_service().list_pull_request_review_threads(
        repo_full_name=repo_full_name,
        pr_number=pr_number,
    ))


# ── GitHub Actions ──────────────────────────────────────────────────

@tool
@tool_error_handler
def fetch_workflow_run_artifacts(
    repo_full_name: str,
    run_id: int,
    name: Optional[str] = None,
) -> str:
    """Retrieves artifacts produced by a specific GitHub Actions workflow run.

    Args:
        repo_full_name: Repository in owner/name format.
        run_id: GitHub Actions workflow run ID.
        name: Optional artifact-name filter.
    """
    return to_json(_service().fetch_workflow_run_artifacts(
        repo_full_name=repo_full_name,
        run_id=run_id,
        name=name,
    ))

@tool
@tool_error_handler
def fetch_workflow_run_jobs(
    repo_full_name: str,
    run_id: int,
) -> str:
    """Retrieves jobs executed as part of a GitHub Actions workflow run."""
    return to_json(_service().fetch_workflow_run_jobs(
        repo_full_name=repo_full_name,
        run_id=run_id,
    ))

@tool
@tool_error_handler
def fetch_commit_workflow_runs(
    repo_full_name: str,
    commit_sha: str,
) -> str:
    """Retrieves workflow runs associated with a specific commit."""
    return to_json(_service().fetch_commit_workflow_runs(
        repo_full_name=repo_full_name,
        commit_sha=commit_sha,
    ))


# ── tool list helper ────────────────────────────────────────────────

def get_github_tools() -> list:
    """Return all GitHub tools for binding to a LangChain agent."""
    return [
        list_repositories,
        list_repositories_by_affiliation,
        list_repositories_by_installation,
        list_installations,
        list_installed_accounts,
        list_user_orgs,
        list_user_org_memberships,
        list_recent_issues,
        search_issues,
        search_commits,
        get_pr_info,
        get_users_recent_prs_in_repo,
        list_pr_changed_filenames,
        fetch_pr_file_patch,
        fetch_pr_comments,
        list_pull_request_reviews,
        list_pull_request_review_threads,
        fetch_workflow_run_artifacts,
        fetch_workflow_run_jobs,
        fetch_commit_workflow_runs,
    ]
