"""Gmail service — PKOS business logic on top of the Gmail connector.

This module answers *PKOS-level* questions such as "What emails did I
get this week?" by composing low-level :class:`GmailClient` calls,
filtering, and reshaping the data.

No LLM calls happen here.  The service returns structured dicts that
the LangChain tools (or any other consumer) can pass to the LLM for
interpretation.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from backend.config import get_settings
from backend.connectors.gmail import GmailClient


def _get_client() -> GmailClient:
    """Instantiate a :class:`GmailClient` from the global settings."""
    settings = get_settings()
    return GmailClient(
        credentials_file=settings.gmail_credentials_file,
        token_file=settings.gmail_token_file,
    )


class GmailService:
    """High-level Gmail operations tailored to the PKOS use-cases.

    Parameters
    ----------
    client:
        An optional pre-built :class:`GmailClient`.  When *None* the
        service creates one from the application settings automatically.
    """

    def __init__(self, client: GmailClient | None = None) -> None:
        self._client = client or _get_client()

    # ── profile ─────────────────────────────────────────────────────

    def get_profile(self) -> dict[str, Any]:
        """Return the authenticated user's Gmail profile."""
        return self._client.get_profile()

    # ── search ──────────────────────────────────────────────────────

    def search_emails(
        self,
        query: str,
        limit: int = 10,
        page_token: str | None = None,
    ) -> dict[str, Any]:
        """Search Gmail using native Gmail query syntax.

        Use case: *"Find emails from GitHub"*, *"Search for emails
        about machine learning"*.

        Parameters
        ----------
        query:
            Gmail search query (e.g. ``"from:github"``,
            ``"subject:interview after:2026/01/01"``).
        limit:
            Maximum number of results (default 10).
        page_token:
            Token for paginated results.
        """
        return self._client.search_messages(
            query=query, limit=limit, page_token=page_token
        )

    # ── read ────────────────────────────────────────────────────────

    def get_email(self, message_id: str) -> dict[str, Any]:
        """Retrieve a single email by its Gmail message ID.

        Use case: *"Open that email"*, *"Show me the full message"*.
        """
        return self._client.get_message(message_id)

    def get_conversation(self, thread_id: str) -> dict[str, Any]:
        """Retrieve all messages in a Gmail conversation thread.

        Use case: *"Show me the full conversation"*, *"What was the
        thread about?"*.
        """
        return self._client.get_thread(thread_id)

    # ── convenience queries ─────────────────────────────────────────

    def get_recent_emails(
        self, days: int = 7, limit: int = 10
    ) -> dict[str, Any]:
        """Emails received within the last *days* days.

        Use case: *"What emails did I get this week?"*
        """
        cutoff = datetime.now(tz=timezone.utc) - timedelta(days=days)
        date_str = cutoff.strftime("%Y/%m/%d")
        query = f"after:{date_str}"
        result = self._client.search_messages(query=query, limit=limit)
        result["days"] = days
        result["since"] = cutoff.isoformat()
        return result

    def get_emails_from_sender(
        self,
        sender: str,
        days: int = 30,
        limit: int = 10,
    ) -> dict[str, Any]:
        """Emails from a specific sender within the last *days* days.

        Use case: *"Emails from john@example.com"*, *"What did GitHub
        send me?"*.

        Parameters
        ----------
        sender:
            Email address or name to search for.
        days:
            Look-back window in days (default 30).
        limit:
            Maximum number of results (default 10).
        """
        cutoff = datetime.now(tz=timezone.utc) - timedelta(days=days)
        date_str = cutoff.strftime("%Y/%m/%d")
        query = f"from:{sender} after:{date_str}"
        result = self._client.search_messages(query=query, limit=limit)
        result["sender"] = sender
        result["days"] = days
        result["since"] = cutoff.isoformat()
        return result

    def get_emails_by_topic(
        self,
        topic: str,
        days: int = 30,
        limit: int = 10,
    ) -> dict[str, Any]:
        """Emails matching a topic/keyword within the last *days* days.

        Use case: *"Emails about machine learning internships"*.

        Parameters
        ----------
        topic:
            Keyword or phrase to search for.
        days:
            Look-back window in days (default 30).
        limit:
            Maximum number of results (default 10).
        """
        cutoff = datetime.now(tz=timezone.utc) - timedelta(days=days)
        date_str = cutoff.strftime("%Y/%m/%d")
        query = f"{topic} after:{date_str}"
        result = self._client.search_messages(query=query, limit=limit)
        result["topic"] = topic
        result["days"] = days
        result["since"] = cutoff.isoformat()
        return result

    # ── labels ──────────────────────────────────────────────────────

    def list_labels(self) -> dict[str, Any]:
        """Return all Gmail labels.

        Use case: *"What labels do I have?"*
        """
        labels = self._client.list_labels()
        return {
            "count": len(labels),
            "labels": labels,
        }

    def modify_labels(
        self,
        message_id: str,
        add_labels: list[str] | None = None,
        remove_labels: list[str] | None = None,
    ) -> dict[str, Any]:
        """Add or remove labels on a Gmail message.

        Use case: *"Mark this as important"*, *"Remove the UNREAD
        label"*.

        Parameters
        ----------
        message_id:
            The Gmail message ID.
        add_labels:
            Label IDs to add to the message.
        remove_labels:
            Label IDs to remove from the message.
        """
        return self._client.modify_labels(
            message_id, add_labels=add_labels, remove_labels=remove_labels
        )

    # ── write ───────────────────────────────────────────────────────

    def send_email(
        self,
        to: str,
        subject: str,
        body: str,
        cc: str = "",
        bcc: str = "",
    ) -> dict[str, Any]:
        """Send an email through Gmail.

        Use case: *"Send an email to X saying …"*.

        Parameters
        ----------
        to:
            Recipient email address(es), comma-separated.
        subject:
            Email subject line.
        body:
            Plain-text email body.
        cc:
            CC recipients, comma-separated.
        bcc:
            BCC recipients, comma-separated.
        """
        return self._client.send_message(
            to=to, subject=subject, body=body, cc=cc, bcc=bcc
        )

    def create_draft(
        self,
        to: str,
        subject: str,
        body: str,
        cc: str = "",
        bcc: str = "",
    ) -> dict[str, Any]:
        """Create a Gmail draft without sending.

        Use case: *"Draft an email to X"*, *"Prepare an email but
        don't send it yet"*.

        Parameters
        ----------
        to:
            Recipient email address(es), comma-separated.
        subject:
            Email subject line.
        body:
            Plain-text email body.
        cc:
            CC recipients, comma-separated.
        bcc:
            BCC recipients, comma-separated.
        """
        return self._client.create_draft(
            to=to, subject=subject, body=body, cc=cc, bcc=bcc
        )
