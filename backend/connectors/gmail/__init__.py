"""Gmail connector package.

Exposes :class:`GmailClient` and the exception hierarchy for
convenient imports::

    from backend.connectors.gmail import GmailClient, GmailNotFoundError
"""

from backend.connectors.gmail.client import GmailClient
from backend.connectors.gmail.exceptions import (
    GmailAPIError,
    GmailAuthenticationError,
    GmailAuthorizationError,
    GmailConnectorError,
    GmailNotFoundError,
    GmailRateLimitError,
)

__all__ = [
    "GmailClient",
    "GmailAPIError",
    "GmailAuthenticationError",
    "GmailAuthorizationError",
    "GmailConnectorError",
    "GmailNotFoundError",
    "GmailRateLimitError",
]
