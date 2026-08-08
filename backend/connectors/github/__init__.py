"""GitHub connector package.

Exposes :class:`GitHubClient` and the exception hierarchy for
convenient imports::

    from backend.connectors.github import GitHubClient, GitHubNotFoundError
"""

from backend.connectors.github.client import GitHubClient
from backend.connectors.github.exceptions import (
    GitHubAPIError,
    GitHubAuthenticationError,
    GitHubConnectorError,
    GitHubNotFoundError,
    GitHubRateLimitError,
)

__all__ = [
    "GitHubClient",
    "GitHubAPIError",
    "GitHubAuthenticationError",
    "GitHubConnectorError",
    "GitHubNotFoundError",
    "GitHubRateLimitError",
]
