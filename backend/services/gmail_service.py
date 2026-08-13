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

    def get_conversation(
        self, thread_id: str, fmt: str = "full",
    ) -> dict[str, Any]:
        """Retrieve all messages in a Gmail conversation thread.

        Use case: *"Show me the full conversation"*, *"What was the
        thread about?"*.

        Parameters
        ----------
        thread_id:
            Gmail thread ID.
        fmt:
            ``"full"`` (default, includes body) or ``"metadata"``
            (headers + snippet only — much lighter).
        """
        return self._client.get_thread(thread_id, fmt=fmt)

    async def aget_conversation(
        self, thread_id: str, fmt: str = "full",
    ) -> dict[str, Any]:
        """Async variant of :meth:`get_conversation`."""
        return await self._client.aget_thread(thread_id, fmt=fmt)

    # ── delta sync ──────────────────────────────────────────────────

    def check_new_emails(
        self,
        label: str = "INBOX",
    ) -> dict[str, Any]:
        """Check for new emails since the last check using historyId.

        **Much faster than a full search** for repeated polling — it
        only downloads changes since the last historyId, not all
        recent messages.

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

        # Batch-fetch metadata via the connector's public method.
        emails = self._client.get_new_message_details(added_ids)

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

    def modify_thread_labels(
        self,
        thread_id: str,
        add_labels: list[str] | None = None,
        remove_labels: list[str] | None = None,
    ) -> dict[str, Any]:
        """Add or remove labels on all messages in a thread.

        Preferred when the change should persist across the whole
        conversation (incl. future replies).
        """
        return self._client.modify_thread_labels(
            thread_id, add_labels=add_labels, remove_labels=remove_labels
        )

    async def amodify_thread_labels(
        self,
        thread_id: str,
        add_labels: list[str] | None = None,
        remove_labels: list[str] | None = None,
    ) -> dict[str, Any]:
        """Async variant of :meth:`modify_thread_labels`."""
        return await self._client.amodify_thread_labels(
            thread_id, add_labels=add_labels, remove_labels=remove_labels
        )

    # ── drafts ──────────────────────────────────────────────────────

    def list_drafts(self, limit: int = 10) -> dict[str, Any]:
        """Return saved Gmail drafts.

        Use case: *"Show me my drafts"*.
        """
        drafts = self._client.list_drafts(limit=limit)
        return {
            "count": len(drafts),
            "drafts": drafts,
        }

    async def alist_drafts(self, limit: int = 10) -> dict[str, Any]:
        """Async variant of :meth:`list_drafts`."""
        drafts = await self._client.alist_drafts(limit=limit)
        return {
            "count": len(drafts),
            "drafts": drafts,
        }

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
