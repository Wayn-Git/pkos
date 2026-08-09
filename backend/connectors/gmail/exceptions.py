"""Gmail connector exceptions.

A clean hierarchy so callers can handle specific failure modes
(auth, authorization, rate-limit, not-found) without coupling to
Google API internals.
"""

from __future__ import annotations


class GmailConnectorError(Exception):
    """Base exception for all Gmail connector errors."""

    def __init__(self, message: str, status: int | None = None) -> None:
        self.status = status
        super().__init__(message)


class GmailAuthenticationError(GmailConnectorError):
    """Raised when Gmail credentials are missing or the OAuth token is invalid."""


class GmailAuthorizationError(GmailConnectorError):
    """Raised when the OAuth token lacks the required Gmail scopes."""


class GmailNotFoundError(GmailConnectorError):
    """Raised when the requested Gmail resource (message, thread) does not exist."""


class GmailRateLimitError(GmailConnectorError):
    """Raised when the Gmail API quota has been exceeded."""


class GmailAPIError(GmailConnectorError):
    """Raised for any other Gmail API error."""
