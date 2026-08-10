"""GitHub LangChain tools for the PKOS agent.

Each ``@tool`` is a thin wrapper around :class:`GitHubService`.  The
docstrings are intentionally verbose because the LLM reads them to
decide *when* to call each tool.

Usage::

    from backend.tools.github_tools import get_github_tools

    tools = get_github_tools()
    agent = create_agent(llm, tools=tools)
"""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Optional

from langchain_core.tools import tool

from backend.services.github_service import GitHubService


@lru_cache(maxsize=1)
def _service() -> GitHubService:
    """Cached singleton — the service (and its underlying client) is
    created once per process, not on every tool call."""
    return GitHubService()


def _to_json(data: object) -> str:
    """Serialise a dict/list to a compact JSON string for the LLM."""
    return json.dumps(data, indent=2, default=str)


# ── tools ───────────────────────────────────────────────────────────


@tool
def get_github_profile() -> str:
    """Return the authenticated GitHub user's profile information.

    Use this tool when the user asks about their GitHub account, username,
    bio, follower count, or profile details.

    Returns a JSON object with fields: login, name, bio, public_repos,
    followers, following, created_at, avatar_url, html_url.
    """
    return _to_json(_service().get_profile())


@tool
def get_recent_repositories(days: int = 30, limit: int = 10) -> str:
    """List GitHub repositories the user has pushed to recently.

    Use this tool when the user asks:
    - "What repositories have I been actively working on?"
    - "Show me my recent projects"
    - "What repos did I touch this month?"

    Args:
        days: Look-back window in days (default 30).
        limit: Maximum number of repositories to return (default 10).

    Returns a JSON object containing a list of recently-pushed repositories
    with name, description, language, and timestamps.
    """
    return _to_json(_service().get_recent_repositories(days=days, limit=limit))


@tool
def get_repository_info(owner: str, repo: str) -> str:
    """Get a detailed summary of a specific GitHub repository.

    Use this tool when the user asks:
    - "Tell me about this repository"
    - "What does <repo> do?"
    - "Summarise <owner>/<repo>"

    Args:
        owner: The GitHub user or organisation that owns the repository.
        repo: The repository name.

    Returns a JSON object with repository details, a README preview,
    language breakdown, recent commits, open issues, and open PRs.
    """
    return _to_json(_service().get_repository_summary(owner, repo))


@tool
def get_repository_activity(owner: str, repo: str, days: int = 14) -> str:
    """Get recent activity (commits, issues, PRs) for a repository.

    Use this tool when the user asks:
    - "What changed in <repo> recently?"
    - "Show me recent commits in <repo>"
    - "What's been happening in this repo?"

    Args:
        owner: The GitHub user or organisation that owns the repository.
        repo: The repository name.
        days: Look-back window in days (default 14).

    Returns a JSON object with commit, issue, and PR counts and details
    for the specified period.
    """
    return _to_json(
        _service().get_repository_activity(owner, repo, days=days)
    )


@tool
def get_recent_github_activity(days: int = 7, limit: int = 10) -> str:
    """Get the user's recent GitHub activity across all repositories.

    Use this tool when the user asks:
    - "What was I working on this week?"
    - "What have I been committing recently?"
    - "Show me my recent GitHub activity"

    Args:
        days: Look-back window in days (default 7).
        limit: Maximum number of repositories to include (default 10).

    Returns a JSON object listing active repositories and their recent
    commits within the specified period.
    """
    return _to_json(_service().get_recent_activity(days=days, repo_limit=limit))


@tool
def get_most_active_repositories(days: int = 30, limit: int = 5) -> str:
    """Rank the user's repositories by commit activity.

    Use this tool when the user asks:
    - "What is my most active repository?"
    - "Which repos have the most commits?"
    - "Where have I been spending my time?"

    Args:
        days: Look-back window in days (default 30).
        limit: Maximum number of repositories to return (default 5).

    Returns a JSON object with repositories sorted by commit count
    in descending order.
    """
    return _to_json(
        _service().get_most_active_repositories(days=days, limit=limit)
    )


@tool
def get_abandoned_repositories(inactive_days: int = 90, limit: int = 10) -> str:
    """Find repositories the user hasn't worked on in a long time.

    Use this tool when the user asks:
    - "Which repositories have I stopped working on?"
    - "What projects have I abandoned?"
    - "Show me inactive repos"

    Args:
        inactive_days: A repo is considered abandoned if it has not been
            pushed to in this many days (default 90).
        limit: Maximum number of repositories to return (default 10).

    Returns a JSON object listing repositories with no push activity
    since the cutoff date, excluding forks and archived repos.
    """
    return _to_json(
        _service().get_abandoned_repositories(
            inactive_days=inactive_days, limit=limit
        )
    )


@tool
def get_repository_health(owner: str, repo: str) -> str:
    """Assess the health of a GitHub repository.

    Use this tool when the user asks:
    - "How healthy is this repository?"
    - "Are there stale PRs in <repo>?"
    - "Show me repo health / maintenance status"

    Args:
        owner: The GitHub user or organisation that owns the repository.
        repo: The repository name.

    Returns a JSON object with open issue/PR counts, stale PR details,
    recent commit frequency, and the last push timestamp.
    """
    return _to_json(_service().get_repository_health(owner, repo))


@tool
def get_stale_pull_requests(days: int = 14, limit: int = 10) -> str:
    """Find open pull requests that haven't been updated recently.

    Use this tool when the user asks:
    - "Are there any stale pull requests?"
    - "Show me PRs that need attention"
    - "Which PRs have been sitting idle?"

    Args:
        days: A PR is considered stale if it hasn't been updated in this
            many days (default 14).
        limit: Maximum number of stale PRs to return (default 10).

    Returns a JSON object listing stale open PRs across the user's
    repositories, sorted oldest-first.
    """
    return _to_json(_service().get_stale_pull_requests(days=days, limit=limit))


@tool
def create_github_issue(
    owner: str,
    repo: str,
    title: str,
    description: str,
    steps_to_reproduce: Optional[str] = None,
) -> str:
    """Create a new bug-report issue in a GitHub repository.

    Use this tool when the user asks:
    - "Create an issue in <repo>"
    - "File a bug report for <repo>"
    - "Open a GitHub issue"

    Args:
        owner: The GitHub user or organisation that owns the repository.
        repo: The repository name.
        title: A short, descriptive issue title.
        description: Detailed description of the bug or request.
        steps_to_reproduce: Optional step-by-step reproduction instructions.

    Returns a JSON object with the created issue's number, title, URL,
    and other details.
    """
    return _to_json(
        _service().create_bug_report(
            owner,
            repo,
            title=title,
            description=description,
            steps_to_reproduce=steps_to_reproduce or "",
        )
    )


# ── tool list helper ────────────────────────────────────────────────


def get_github_tools() -> list:
    """Return all GitHub tools for binding to a LangChain agent.

    Usage::

        from backend.tools.github_tools import get_github_tools
        agent = create_agent(llm, tools=get_github_tools())
    """
    return [
        get_github_profile,
        get_recent_repositories,
        get_repository_info,
        get_repository_activity,
        get_recent_github_activity,
        get_most_active_repositories,
        get_abandoned_repositories,
        get_repository_health,
        get_stale_pull_requests,
        create_github_issue,
    ]
