"""Gmail service — PKOS business logic on top of the Gmail connector.

This module answers *PKOS-level* questions such as "What emails did I
get this week?" by composing low-level :class:`GmailClient` calls,
filtering, and reshaping the data.

No LLM calls happen here.  The service returns structured dicts that
the LangChain tools (or any other consumer) can pass to the LLM for
interpretation.

Performance notes
-----------------
* All read methods have ``async`` twins (``a``-prefixed) that delegate
  to the client's async wrappers via ``asyncio.to_thread()``.
* The underlying ``GmailClient`` caches results per-query and
  per-message, so calling the same service method twice within the TTL
  window costs zero network round-trips.
* ``check_new_emails()`` uses Gmail's ``historyId`` delta sync to
  detect new mail without re-running a full search.
"""

from __future__ import annotations

import asyncio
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

    # ── cache management ────────────────────────────────────────────

    def clear_cache(self) -> None:
        """Flush the underlying client's in-memory cache.

        Call this when you know the mailbox state has changed
        externally (e.g. after a webhook notification).
        """
        self._client.clear_cache()

    # ── profile ─────────────────────────────────────────────────────

    def get_profile(self) -> dict[str, Any]:
        """Return the authenticated user's Gmail profile."""
        return self._client.get_profile()

    async def aget_profile(self) -> dict[str, Any]:
        """Async variant of :meth:`get_profile`."""
        return await self._client.aget_profile()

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

    async def asearch_emails(
        self,
        query: str,
        limit: int = 10,
        page_token: str | None = None,
    ) -> dict[str, Any]:
        """Async variant of :meth:`search_emails`."""
        return await self._client.asearch_messages(
            query=query, limit=limit, page_token=page_token
        )

    # ── read ────────────────────────────────────────────────────────

    def get_email(self, message_id: str) -> dict[str, Any]:
        """Retrieve a single email by its Gmail message ID.

        Use case: *"Open that email"*, *"Show me the full message"*.
        """
        return self._client.get_message(message_id)

    async def aget_email(self, message_id: str) -> dict[str, Any]:
        """Async variant of :meth:`get_email`."""
        return await self._client.aget_message(message_id)

    def get_conversation(self, thread_id: str) -> dict[str, Any]:
        """Retrieve all messages in a Gmail conversation thread.

        Use case: *"Show me the full conversation"*, *"What was the
        thread about?"*.
        """
        return self._client.get_thread(thread_id)

    async def aget_conversation(self, thread_id: str) -> dict[str, Any]:
        """Async variant of :meth:`get_conversation`."""
        return await self._client.aget_thread(thread_id)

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

    async def aget_recent_emails(
        self, days: int = 7, limit: int = 10
    ) -> dict[str, Any]:
        """Async variant of :meth:`get_recent_emails`."""
        cutoff = datetime.now(tz=timezone.utc) - timedelta(days=days)
        date_str = cutoff.strftime("%Y/%m/%d")
        query = f"after:{date_str}"
        result = await self._client.asearch_messages(
            query=query, limit=limit
        )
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
        """
        cutoff = datetime.now(tz=timezone.utc) - timedelta(days=days)
        date_str = cutoff.strftime("%Y/%m/%d")
        query = f"from:{sender} after:{date_str}"
        result = self._client.search_messages(query=query, limit=limit)
        result["sender"] = sender
        result["days"] = days
        result["since"] = cutoff.isoformat()
        return result

    async def aget_emails_from_sender(
        self,
        sender: str,
        days: int = 30,
        limit: int = 10,
    ) -> dict[str, Any]:
        """Async variant of :meth:`get_emails_from_sender`."""
        cutoff = datetime.now(tz=timezone.utc) - timedelta(days=days)
        date_str = cutoff.strftime("%Y/%m/%d")
        query = f"from:{sender} after:{date_str}"
        result = await self._client.asearch_messages(
            query=query, limit=limit
        )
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
        """
        cutoff = datetime.now(tz=timezone.utc) - timedelta(days=days)
        date_str = cutoff.strftime("%Y/%m/%d")
        query = f"{topic} after:{date_str}"
        result = self._client.search_messages(query=query, limit=limit)
        result["topic"] = topic
        result["days"] = days
        result["since"] = cutoff.isoformat()
        return result

    async def aget_emails_by_topic(
        self,
        topic: str,
        days: int = 30,
        limit: int = 10,
    ) -> dict[str, Any]:
        """Async variant of :meth:`get_emails_by_topic`."""
        cutoff = datetime.now(tz=timezone.utc) - timedelta(days=days)
        date_str = cutoff.strftime("%Y/%m/%d")
        query = f"{topic} after:{date_str}"
        result = await self._client.asearch_messages(
            query=query, limit=limit
        )
        result["topic"] = topic
        result["days"] = days
        result["since"] = cutoff.isoformat()
        return result

    # ── delta sync ──────────────────────────────────────────────────

    def check_new_emails(
        self,
        label: str = "INBOX",
    ) -> dict[str, Any]:
        """Check for new emails since the last check using historyId.

        **Much faster than ``get_recent_emails()``** for repeated
        polling — it only downloads changes since the last historyId,
        not all recent messages.

        Use case: *"Any new emails?"*, *"Has anything come in?"*

        Parameters
        ----------
        label:
            Only track changes affecting this label (default
            ``"INBOX"``).
        """
        delta = self._client.get_history(
            history_types=["messageAdded"],
            label_id=label,
        )

        added_ids = delta.get("messages_added", [])
        if not added_ids:
            return {
                "new_emails": [],
                "count": 0,
                "history_id": delta.get("new_history_id"),
                "status": "no_new_emails",
            }

        # Batch-fetch metadata for the newly added messages.
        from backend.connectors.gmail.client import (
            _METADATA_FIELDS,
        )

        raw = self._client._batch_get_messages(
            added_ids, fmt="metadata", fields=_METADATA_FIELDS,
        )
        from backend.connectors.gmail.client import GmailClient as _Cls

        emails = [_Cls._normalize_metadata(m) for m in raw]

        return {
            "new_emails": emails,
            "count": len(emails),
            "history_id": delta.get("new_history_id"),
            "status": "new_emails_found",
        }

    async def acheck_new_emails(
        self, label: str = "INBOX",
    ) -> dict[str, Any]:
        """Async variant of :meth:`check_new_emails`."""
        return await asyncio.to_thread(self.check_new_emails, label)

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

    async def alist_labels(self) -> dict[str, Any]:
        """Async variant of :meth:`list_labels`."""
        labels = await self._client.alist_labels()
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
        """
        return self._client.modify_labels(
            message_id, add_labels=add_labels, remove_labels=remove_labels
        )

    async def amodify_labels(
        self,
        message_id: str,
        add_labels: list[str] | None = None,
        remove_labels: list[str] | None = None,
    ) -> dict[str, Any]:
        """Async variant of :meth:`modify_labels`."""
        return await self._client.amodify_labels(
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
        """
        return self._client.send_message(
            to=to, subject=subject, body=body, cc=cc, bcc=bcc
        )

    async def asend_email(
        self,
        to: str,
        subject: str,
        body: str,
        cc: str = "",
        bcc: str = "",
    ) -> dict[str, Any]:
        """Async variant of :meth:`send_email`."""
        return await self._client.asend_message(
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
        """
        return self._client.create_draft(
            to=to, subject=subject, body=body, cc=cc, bcc=bcc
        )

    async def acreate_draft(
        self,
        to: str,
        subject: str,
        body: str,
        cc: str = "",
        bcc: str = "",
    ) -> dict[str, Any]:
        """Async variant of :meth:`create_draft`."""
        return await self._client.acreate_draft(
            to=to, subject=subject, body=body, cc=cc, bcc=bcc
        )
