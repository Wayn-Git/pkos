"""GitHub connector exceptions.

A clean hierarchy so callers can handle specific failure modes
(auth, rate-limit, not-found) without coupling to PyGithub internals.
"""

from __future__ import annotations


class GitHubConnectorError(Exception):
    """Base exception for all GitHub connector errors."""

    def __init__(self, message: str, status: int | None = None) -> None:
        self.status = status
        super().__init__(message)


class GitHubAuthenticationError(GitHubConnectorError):
    """Raised when the GitHub token is missing or invalid."""


class GitHubNotFoundError(GitHubConnectorError):
    """Raised when the requested GitHub resource does not exist."""


class GitHubRateLimitError(GitHubConnectorError):
    """Raised when the GitHub API rate limit has been exceeded."""


class GitHubAPIError(GitHubConnectorError):
    """Raised for any other GitHub API error."""
