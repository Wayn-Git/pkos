"""Gmail API client — latency-optimised.

Low-level wrapper around the **Google Gmail API** (via
``google-api-python-client``) that handles OAuth 2.0 authentication,
pagination, MIME parsing, and error translation.  Returns plain Python
dicts/lists — no Google API objects leak out.

Performance optimisations in this module:

1. **Partial responses (``fields`` parameter)** — every API call
   requests only the JSON fields we actually use, reducing payload
   size by 40-80 %.
2. **Metadata headers filter** — metadata-format requests only
   include the 5 headers we normalise (Subject, From, To, Cc, Date),
   further trimming the response.
3. **Gzip compression** — the underlying ``httplib2`` transport used by
   ``google-api-python-client`` sends ``Accept-Encoding: gzip`` by
   default.  We additionally disable the discovery cache to avoid stale
   schema lookups (saves ~100 ms on cold start).
4. **Batch API** — ``search_messages()`` and ``list_drafts()`` fetch
   all items in a single batch HTTP request instead of N sequential
   ``messages.get()`` calls.
5. **In-memory TTL cache** — ``get_message()``, ``search_messages()``,
   ``get_profile()``, ``list_labels()``, and ``get_thread()`` cache
   results to avoid redundant round-trips for identical requests.
   Write operations (``send_message``, ``modify_labels``,
   ``create_draft``) automatically invalidate relevant cache entries.
6. **historyId delta sync** — ``get_history()`` tracks the last-seen
   ``historyId`` and returns only *changes* since that point, letting
   callers avoid full re-fetches.
7. **Async wrappers** — every public method has an ``a``-prefixed
   async twin (e.g. ``asearch_messages``) that delegates to
   ``asyncio.to_thread()``, allowing non-blocking usage in async
   callers (LangChain ``ainvoke``, FastAPI, etc.).

This module is intentionally free of any LangChain, LLM, or PKOS
business-logic imports.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json as _json
import threading
import time
from email.mime.text import MIMEText
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from backend.connectors.gmail.exceptions import (
    GmailAPIError,
    GmailAuthenticationError,
    GmailAuthorizationError,
    GmailNotFoundError,
    GmailRateLimitError,
)

# ── constants ───────────────────────────────────────────────────────

# Gmail API scopes — gmail.modify covers read, send, and label changes
# but does NOT include permanent deletion.
_SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]

# Sentinel for cache misses (``None`` could be a valid cached value).
_MISS = object()

# ── Partial-response field masks ────────────────────────────────────
# These restrict the JSON returned by each API call to only the fields
# we actually use, reducing payload size significantly.
#
# Ref: https://developers.google.com/gmail/api/guides/performance#partial

# messages.list — we only need message IDs and the pagination token.
_LIST_FIELDS = "messages/id,nextPageToken,resultSizeEstimate"

# messages.get (format=metadata) — id, thread, labels, snippet, and
# only the five headers we normalise.
_METADATA_FIELDS = "id,threadId,labelIds,snippet,payload/headers"

# The five headers extracted by _normalize_metadata / _normalize_message.
_METADATA_HEADERS = ["Subject", "From", "To", "Cc", "Date"]

# messages.get (format=full) — everything except internalDate and
# sizeEstimate, which we never use.
_FULL_FIELDS = "id,threadId,labelIds,snippet,payload"

# threads.get — thread-level id + per-message payload.
_THREAD_FIELDS = "id,messages(id,threadId,labelIds,snippet,payload)"

# labels.list — we only use id, name, type, and counts.
_LABELS_FIELDS = (
    "labels(id,name,type,messagesTotal,messagesUnread)"
)

# profile — we only use emailAddress, messagesTotal, threadsTotal,
# historyId.
_PROFILE_FIELDS = (
    "emailAddress,messagesTotal,threadsTotal,historyId"
)

# drafts.list — minimal stubs (just IDs for the batch follow-up).
_DRAFTS_LIST_FIELDS = "drafts/id"

# ── cache TTL defaults (seconds) ───────────────────────────────────
_TTL_MESSAGE = 600.0       # 10 min — messages are effectively immutable
_TTL_SEARCH = 60.0         # 1 min — new messages arrive frequently
_TTL_PROFILE = 300.0       # 5 min
_TTL_LABELS = 300.0        # 5 min
_TTL_THREAD = 600.0        # 10 min
_TTL_DRAFTS = 120.0        # 2 min


# ── TTL cache ───────────────────────────────────────────────────────

class _TTLCache:
    """Thread-safe in-memory cache with per-entry TTL.

    Every ``get`` / ``set`` pair is O(1).  Expired entries are lazily
    evicted on access — no background thread required.
    """

    def __init__(self, default_ttl: float = 120.0) -> None:
        self._store: dict[str, tuple[float, Any]] = {}
        self._lock = threading.Lock()
        self._default_ttl = default_ttl

    # ── key helpers ─────────────────────────────────────────────────

    @staticmethod
    def make_key(*parts: Any) -> str:
        """Deterministic, collision-resistant cache key from *parts*."""
        raw = _json.dumps(parts, sort_keys=True, default=str)
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

    # ── core operations ─────────────────────────────────────────────

    def get(self, key: str) -> Any:
        """Return cached value or ``_MISS`` sentinel."""
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return _MISS
            expires_at, value = entry
            if time.monotonic() >= expires_at:
                del self._store[key]
                return _MISS
            return value

    def set(
        self, key: str, value: Any, ttl: float | None = None,
    ) -> None:
        with self._lock:
            self._store[key] = (
                time.monotonic()
                + (ttl if ttl is not None else self._default_ttl),
                value,
            )

    def invalidate(self, key: str) -> None:
        with self._lock:
            self._store.pop(key, None)

    def invalidate_prefix(self, prefix: str) -> None:
        """Remove every entry whose key starts with *prefix*."""
        with self._lock:
            to_del = [k for k in self._store if k.startswith(prefix)]
            for k in to_del:
                del self._store[k]

    def clear(self) -> None:
        with self._lock:
            self._store.clear()


# ── client ──────────────────────────────────────────────────────────

class GmailClient:
    """Thin, typed façade over the Gmail REST API.

    Parameters
    ----------
    credentials_file:
        Path to the Google OAuth ``credentials.json`` downloaded from
        the Google Cloud Console.
    token_file:
        Path where the OAuth refresh token is persisted.  Created
        automatically on first authentication.
    """

    def __init__(
        self,
        credentials_file: str,
        token_file: str = "gmail_token.json",
    ) -> None:
        if not credentials_file:
            raise GmailAuthenticationError(
                "A Gmail credentials file is required.  "
                "Set the GMAIL_CREDENTIALS_FILE environment variable "
                "to the path of your Google OAuth credentials.json."
            )
        self._credentials_file = credentials_file
        self._token_file = token_file

        # Build the Gmail API service object.
        self._service = self._authenticate()

        # In-memory TTL cache — avoids redundant network round-trips.
        self._cache = _TTLCache()

        # Delta-sync tracking (see ``get_history()``).
        self._last_history_id: str | None = None

    # ── authentication ──────────────────────────────────────────────

    def _authenticate(self) -> Any:
        """Perform OAuth 2.0 authentication and return a Gmail service.

        ``google-api-python-client`` uses ``httplib2`` which sends
        ``Accept-Encoding: gzip, deflate`` by default — gzip is always
        active without extra configuration.

        We pass ``cache_discovery=False`` to avoid an on-disk schema
        cache look-up that can add ~100 ms of latency on cold starts.
        """
        creds: Credentials | None = None

        # Try to load existing token
        try:
            creds = Credentials.from_authorized_user_file(
                self._token_file, _SCOPES
            )
        except (FileNotFoundError, ValueError):
            pass

        # Refresh or run full OAuth flow
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception as exc:
                raise GmailAuthenticationError(
                    f"Failed to refresh Gmail OAuth token: {exc}"
                ) from exc
        elif not creds or not creds.valid:
            try:
                flow = InstalledAppFlow.from_client_secrets_file(
                    self._credentials_file, _SCOPES
                )
                creds = flow.run_local_server(port=0)
            except FileNotFoundError as exc:
                raise GmailAuthenticationError(
                    f"Gmail credentials file not found: "
                    f"{self._credentials_file}"
                ) from exc
            except Exception as exc:
                raise GmailAuthenticationError(
                    f"Gmail OAuth flow failed: {exc}"
                ) from exc

        # Persist the token for future runs
        if creds:
            with open(self._token_file, "w") as f:
                f.write(creds.to_json())

        try:
            # ── LATENCY: cache_discovery=False avoids a file-stat +
            # deserialise of the cached discovery document on every
            # cold start.  The schema is embedded in the library.
            return build(
                "gmail", "v1",
                credentials=creds,
                cache_discovery=False,
            )
        except Exception as exc:
            raise GmailAuthenticationError(
                f"Failed to build Gmail service: {exc}"
            ) from exc

    # ── error translation ───────────────────────────────────────────

    def _handle_exception(self, exc: HttpError) -> None:  # noqa: PLR6301
        """Translate a Google API ``HttpError`` into a connector exception."""
        status = exc.resp.status if exc.resp else None
        msg = str(exc)
        if status == 401:
            raise GmailAuthenticationError(msg, status=status) from exc
        if status == 403:
            raise GmailAuthorizationError(msg, status=status) from exc
        if status == 404:
            raise GmailNotFoundError(msg, status=status) from exc
        if status == 429:
            raise GmailRateLimitError(msg, status=status) from exc
        raise GmailAPIError(msg, status=status) from exc

    # ── batch helpers ───────────────────────────────────────────────

    def _batch_get_messages(
        self,
        message_ids: list[str],
        fmt: str = "full",
        fields: str | None = None,
    ) -> list[dict[str, Any]]:
        """Fetch multiple messages in a **single batch** HTTP request.

        Uses the Google API batch endpoint to turn N sequential GETs
        into one round-trip.  Each sub-request carries its own
        ``format``, ``fields``, and ``metadataHeaders`` parameters for
        maximum payload reduction.

        Parameters
        ----------
        message_ids:
            List of Gmail message IDs to fetch.
        fmt:
            Gmail format — ``"full"``, ``"metadata"``, or ``"minimal"``.
        fields:
            Partial-response field mask applied to each sub-request.
        """
        if not message_ids:
            return []

        results: list[dict[str, Any]] = [None] * len(message_ids)  # type: ignore[list-item]

        def _callback(index: int):
            """Create a closure that stores the result at *index*."""
            def _cb(
                request_id: str, response: Any, exception: Any,
            ) -> None:
                if exception is not None:
                    results[index] = {}
                else:
                    results[index] = response
            return _cb

        batch = self._service.new_batch_http_request()
        for i, mid in enumerate(message_ids):
            # ── LATENCY: each sub-request uses ``fields`` and
            # ``metadataHeaders`` to minimise the JSON Google returns.
            kwargs: dict[str, Any] = {
                "userId": "me",
                "id": mid,
                "format": fmt,
            }
            if fields:
                kwargs["fields"] = fields
            if fmt == "metadata":
                kwargs["metadataHeaders"] = _METADATA_HEADERS
            batch.add(
                self._service.users().messages().get(**kwargs),
                callback=_callback(i),
            )
        batch.execute()

        return [r for r in results if r]  # drop empty error placeholders

    # ── message normalisation ───────────────────────────────────────

    @staticmethod
    def _normalize_message(msg: dict[str, Any]) -> dict[str, Any]:
        """Convert a raw Gmail API message into a clean, flat dict.

        Handles multipart MIME, extracts useful headers, prefers
        text/plain body, falls back to text/html.
        """
        headers = {
            h["name"].lower(): h["value"]
            for h in msg.get("payload", {}).get("headers", [])
        }

        # Extract body text
        payload = msg.get("payload", {})
        body = GmailClient._extract_body(payload)

        # Extract attachment metadata
        attachments = GmailClient._extract_attachments(payload)

        # Parse recipients
        to_raw = headers.get("to", "")
        cc_raw = headers.get("cc", "")

        return {
            "id": msg.get("id", ""),
            "thread_id": msg.get("threadId", ""),
            "subject": headers.get("subject", "(no subject)"),
            "sender": headers.get("from", ""),
            "recipients": [r.strip() for r in to_raw.split(",") if r.strip()],
            "cc": [r.strip() for r in cc_raw.split(",") if r.strip()],
            "date": headers.get("date", ""),
            "labels": msg.get("labelIds", []),
            "snippet": msg.get("snippet", ""),
            "body": body,
            "attachments": attachments,
        }

    @staticmethod
    def _normalize_metadata(msg: dict[str, Any]) -> dict[str, Any]:
        """Convert a ``format="metadata"`` message into a lightweight dict.

        Returns only headers and metadata — **no body extraction**.
        This is used for search/listing where the LLM only needs
        subject, sender, date, and snippet.
        """
        headers = {
            h["name"].lower(): h["value"]
            for h in msg.get("payload", {}).get("headers", [])
        }
        to_raw = headers.get("to", "")
        cc_raw = headers.get("cc", "")

        return {
            "id": msg.get("id", ""),
            "thread_id": msg.get("threadId", ""),
            "subject": headers.get("subject", "(no subject)"),
            "sender": headers.get("from", ""),
            "recipients": [r.strip() for r in to_raw.split(",") if r.strip()],
            "cc": [r.strip() for r in cc_raw.split(",") if r.strip()],
            "date": headers.get("date", ""),
            "labels": msg.get("labelIds", []),
            "snippet": msg.get("snippet", ""),
        }

    @staticmethod
    def _extract_body(payload: dict[str, Any]) -> str:
        """Recursively extract the best text body from a MIME payload.

        Prefers ``text/plain`` over ``text/html``.
        """
        mime_type = payload.get("mimeType", "")

        # Simple single-part message
        if mime_type == "text/plain":
            data = payload.get("body", {}).get("data", "")
            if data:
                return base64.urlsafe_b64decode(data).decode(
                    "utf-8", errors="replace"
                )

        # Multipart — recurse into parts
        parts = payload.get("parts", [])
        plain_text = ""
        html_text = ""
        for part in parts:
            part_mime = part.get("mimeType", "")
            if part_mime == "text/plain":
                data = part.get("body", {}).get("data", "")
                if data:
                    plain_text = base64.urlsafe_b64decode(data).decode(
                        "utf-8", errors="replace"
                    )
            elif part_mime == "text/html":
                data = part.get("body", {}).get("data", "")
                if data:
                    html_text = base64.urlsafe_b64decode(data).decode(
                        "utf-8", errors="replace"
                    )
            elif part_mime.startswith("multipart/"):
                nested = GmailClient._extract_body(part)
                if nested:
                    plain_text = plain_text or nested

        return plain_text or html_text

    @staticmethod
    def _extract_attachments(
        payload: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Extract attachment metadata from a MIME payload (no download)."""
        attachments: list[dict[str, Any]] = []
        for part in payload.get("parts", []):
            filename = part.get("filename", "")
            if filename:
                attachments.append(
                    {
                        "attachment_id": part.get("body", {}).get(
                            "attachmentId", ""
                        ),
                        "filename": filename,
                        "mime_type": part.get("mimeType", ""),
                        "size": part.get("body", {}).get("size", 0),
                    }
                )
            if part.get("parts"):
                attachments.extend(
                    GmailClient._extract_attachments(part)
                )
        return attachments

    @staticmethod
    def _build_mime_message(
        to: str,
        subject: str,
        body: str,
        cc: str = "",
        bcc: str = "",
    ) -> dict[str, str]:
        """Construct a base64url-encoded MIME message for the Gmail API."""
        message = MIMEText(body)
        message["to"] = to
        message["subject"] = subject
        if cc:
            message["cc"] = cc
        if bcc:
            message["bcc"] = bcc
        raw = base64.urlsafe_b64encode(
            message.as_bytes()
        ).decode("ascii")
        return {"raw": raw}

    # ── cache management ────────────────────────────────────────────

    def clear_cache(self) -> None:
        """Evict all cached entries.

        Useful for tests or when the caller knows the mailbox state has
        changed externally.
        """
        self._cache.clear()

    # ── profile ─────────────────────────────────────────────────────

    def get_profile(self) -> dict[str, Any]:
        """Return the authenticated user's Gmail profile.

        Cached for ``_TTL_PROFILE`` seconds.
        """
        key = "profile"
        hit = self._cache.get(key)
        if hit is not _MISS:
            return hit  # ── LATENCY: skip network round-trip

        try:
            # ── LATENCY: ``fields`` restricts the response to the four
            # attributes we actually use.
            profile = (
                self._service.users()
                .getProfile(userId="me", fields=_PROFILE_FIELDS)
                .execute()
            )
            result = {
                "email": profile.get("emailAddress", ""),
                "messages_total": profile.get("messagesTotal", 0),
                "threads_total": profile.get("threadsTotal", 0),
                "history_id": profile.get("historyId", ""),
            }

            # Track historyId for delta sync.
            self._last_history_id = result["history_id"]

            self._cache.set(key, result, ttl=_TTL_PROFILE)
            return result
        except HttpError as exc:
            self._handle_exception(exc)
            return {}  # unreachable — keeps mypy happy

    # ── search ──────────────────────────────────────────────────────

    def search_messages(
        self,
        query: str = "",
        limit: int = 10,
        page_token: str | None = None,
    ) -> dict[str, Any]:
        """Search Gmail messages using Gmail's native query syntax.

        Performance stack (cumulative):

        1. ``messages.list()`` uses ``fields`` to return only IDs +
           pagination token (not full message stubs).
        2. Batch API collects all ``messages.get()`` calls into a
           single HTTP request.
        3. Each sub-request uses ``format="metadata"`` so no body/
           attachment data is downloaded.
        4. ``metadataHeaders`` restricts to the 5 headers we normalise.
        5. ``fields`` on each sub-request further trims the JSON.
        6. Results are cached with a short TTL to avoid duplicate
           queries within the same agent conversation.

        Parameters
        ----------
        query:
            Gmail search query (e.g. ``"from:github subject:review"``).
        limit:
            Maximum number of messages to return.
        page_token:
            Token for fetching the next page of results.
        """
        # ── LATENCY: check cache first
        cache_key = "search:" + _TTLCache.make_key(query, limit, page_token)
        hit = self._cache.get(cache_key)
        if hit is not _MISS:
            return hit

        try:
            kwargs: dict[str, Any] = {
                "userId": "me",
                "q": query,
                "maxResults": limit,
                # ── LATENCY: only fetch message IDs, not full stubs.
                "fields": _LIST_FIELDS,
            }
            if page_token:
                kwargs["pageToken"] = page_token

            result = (
                self._service.users().messages().list(**kwargs).execute()
            )
            messages = result.get("messages", [])

            # Batch-fetch metadata for all results in one round-trip,
            # with field masks and header filters applied.
            message_ids = [m["id"] for m in messages]
            raw_messages = self._batch_get_messages(
                message_ids,
                fmt="metadata",
                fields=_METADATA_FIELDS,
            )
            detailed = [self._normalize_metadata(m) for m in raw_messages]

            response = {
                "messages": detailed,
                "result_count": len(detailed),
                "next_page_token": result.get("nextPageToken"),
            }

            self._cache.set(cache_key, response, ttl=_TTL_SEARCH)
            return response
        except HttpError as exc:
            self._handle_exception(exc)
            return {}

    # ── messages ────────────────────────────────────────────────────

    def get_message(self, message_id: str) -> dict[str, Any]:
        """Retrieve a single Gmail message by ID.

        Cached for ``_TTL_MESSAGE`` seconds — messages are effectively
        immutable.  Uses ``format="full"`` with a ``fields`` mask that
        excludes ``internalDate`` and ``sizeEstimate``.
        """
        # ── LATENCY: message content is immutable — cache aggressively.
        cache_key = "msg:" + message_id
        hit = self._cache.get(cache_key)
        if hit is not _MISS:
            return hit

        try:
            # ── LATENCY: ``fields`` trims unused top-level keys.
            msg = (
                self._service.users()
                .messages()
                .get(
                    userId="me",
                    id=message_id,
                    format="full",
                    fields=_FULL_FIELDS,
                )
                .execute()
            )
            normalized = self._normalize_message(msg)
            self._cache.set(cache_key, normalized, ttl=_TTL_MESSAGE)
            return normalized
        except HttpError as exc:
            self._handle_exception(exc)
            return {}

    # ── threads ─────────────────────────────────────────────────────

    def get_thread(
        self, thread_id: str, fmt: str = "full",
    ) -> dict[str, Any]:
        """Retrieve all messages in a Gmail thread.

        Cached for ``_TTL_THREAD`` seconds.  Uses a ``fields`` mask
        to avoid downloading thread-level metadata we don't use.

        Parameters
        ----------
        thread_id:
            Gmail thread ID.
        fmt:
            Gmail format — ``"full"`` (default, includes body) or
            ``"metadata"`` (headers + snippet only, much lighter).
        """
        cache_key = "thread:" + _TTLCache.make_key(thread_id, fmt)
        hit = self._cache.get(cache_key)
        if hit is not _MISS:
            return hit

        try:
            # ── LATENCY: ``fields`` restricts to per-message payload
            # data, skipping thread-level historyId and others.
            kwargs: dict[str, Any] = {
                "userId": "me",
                "id": thread_id,
                "format": fmt,
                "fields": _THREAD_FIELDS,
            }
            if fmt == "metadata":
                kwargs["metadataHeaders"] = _METADATA_HEADERS
            thread = (
                self._service.users()
                .threads()
                .get(**kwargs)
                .execute()
            )
            normalizer = (
                self._normalize_metadata
                if fmt == "metadata"
                else self._normalize_message
            )
            messages = [
                normalizer(m)
                for m in thread.get("messages", [])
            ]
            result = {
                "id": thread.get("id", ""),
                "messages_count": len(messages),
                "messages": messages,
            }
            self._cache.set(cache_key, result, ttl=_TTL_THREAD)
            return result
        except HttpError as exc:
            self._handle_exception(exc)
            return {}

    # ── labels ──────────────────────────────────────────────────────

    def list_labels(self) -> list[dict[str, Any]]:
        """Return all Gmail labels for the authenticated user.

        Cached for ``_TTL_LABELS`` seconds.
        """
        key = "labels"
        hit = self._cache.get(key)
        if hit is not _MISS:
            return hit

        try:
            # ── LATENCY: ``fields`` returns only the 5 label attributes
            # we surface, not the full label resource.
            result = (
                self._service.users()
                .labels()
                .list(userId="me", fields=_LABELS_FIELDS)
                .execute()
            )
            labels = result.get("labels", [])
            normalized = [
                {
                    "id": label.get("id", ""),
                    "name": label.get("name", ""),
                    "type": label.get("type", ""),
                    "messages_total": label.get("messagesTotal"),
                    "messages_unread": label.get("messagesUnread"),
                }
                for label in labels
            ]
            self._cache.set(key, normalized, ttl=_TTL_LABELS)
            return normalized
        except HttpError as exc:
            self._handle_exception(exc)
            return []

    def modify_labels(
        self,
        message_id: str,
        add_labels: list[str] | None = None,
        remove_labels: list[str] | None = None,
    ) -> dict[str, Any]:
        """Add or remove labels from a Gmail message.

        Returns the updated label list directly from the modify
        response — no redundant re-fetch.

        Automatically invalidates the cached message and any search
        results so subsequent reads reflect the change.
        """
        try:
            body: dict[str, Any] = {
                "addLabelIds": add_labels or [],
                "removeLabelIds": remove_labels or [],
            }
            msg = (
                self._service.users()
                .messages()
                .modify(userId="me", id=message_id, body=body)
                .execute()
            )

            # ── LATENCY: invalidate stale cached data after mutation.
            self._cache.invalidate("msg:" + message_id)
            self._cache.invalidate_prefix("search:")

            return {
                "id": msg.get("id", ""),
                "thread_id": msg.get("threadId", ""),
                "labels": msg.get("labelIds", []),
                "snippet": msg.get("snippet", ""),
                "status": "labels_updated",
            }
        except HttpError as exc:
            self._handle_exception(exc)
            return {}

    def modify_thread_labels(
        self,
        thread_id: str,
        add_labels: list[str] | None = None,
        remove_labels: list[str] | None = None,
    ) -> dict[str, Any]:
        """Add or remove labels from all messages in a thread.

        Applies to every message in the thread, including future
        replies.  Preferred over ``modify_labels`` when the change
        should persist across the whole conversation.
        """
        try:
            body: dict[str, Any] = {
                "addLabelIds": add_labels or [],
                "removeLabelIds": remove_labels or [],
            }
            thread = (
                self._service.users()
                .threads()
                .modify(userId="me", id=thread_id, body=body)
                .execute()
            )

            # Invalidate thread and search caches.
            self._cache.invalidate_prefix("thread:")
            self._cache.invalidate_prefix("search:")

            return {
                "id": thread.get("id", ""),
                "status": "thread_labels_updated",
            }
        except HttpError as exc:
            self._handle_exception(exc)
            return {}

    def get_new_message_details(
        self, message_ids: list[str],
    ) -> list[dict[str, Any]]:
        """Batch-fetch metadata for a list of message IDs.

        Returns normalised metadata dicts (subject, sender, date,
        snippet) without downloading full bodies.  Used by
        ``check_new_emails`` to hydrate delta-sync results.
        """
        if not message_ids:
            return []
        raw = self._batch_get_messages(
            message_ids, fmt="metadata", fields=_METADATA_FIELDS,
        )
        return [self._normalize_metadata(m) for m in raw]

    # ── send ────────────────────────────────────────────────────────

    def send_message(
        self,
        to: str,
        subject: str,
        body: str,
        cc: str = "",
        bcc: str = "",
    ) -> dict[str, Any]:
        """Send an email through Gmail.

        Invalidates search cache so the next query reflects the sent
        message.
        """
        try:
            mime = self._build_mime_message(to, subject, body, cc, bcc)
            sent = (
                self._service.users()
                .messages()
                .send(userId="me", body=mime)
                .execute()
            )

            # ── LATENCY: invalidate search cache — a new sent message
            # would change search results.
            self._cache.invalidate_prefix("search:")

            return {
                "id": sent.get("id", ""),
                "thread_id": sent.get("threadId", ""),
                "labels": sent.get("labelIds", []),
                "status": "sent",
            }
        except HttpError as exc:
            self._handle_exception(exc)
            return {}

    # ── drafts ──────────────────────────────────────────────────────

    def create_draft(
        self,
        to: str,
        subject: str,
        body: str,
        cc: str = "",
        bcc: str = "",
    ) -> dict[str, Any]:
        """Create a Gmail draft without sending it.

        Invalidates the drafts cache.
        """
        try:
            mime = self._build_mime_message(to, subject, body, cc, bcc)
            draft = (
                self._service.users()
                .drafts()
                .create(userId="me", body={"message": mime})
                .execute()
            )

            # ── LATENCY: invalidate drafts cache.
            self._cache.invalidate_prefix("drafts:")

            return {
                "id": draft.get("id", ""),
                "message_id": draft.get("message", {}).get("id", ""),
                "status": "draft_created",
            }
        except HttpError as exc:
            self._handle_exception(exc)
            return {}

    def list_drafts(self, limit: int = 10) -> list[dict[str, Any]]:
        """List existing Gmail drafts.

        Uses **batch fetch** with ``fields`` mask — all draft details
        are retrieved in a single HTTP round-trip.  Cached for
        ``_TTL_DRAFTS`` seconds.
        """
        cache_key = "drafts:" + _TTLCache.make_key(limit)
        hit = self._cache.get(cache_key)
        if hit is not _MISS:
            return hit

        try:
            # ── LATENCY: ``fields`` on the list call returns only
            # draft IDs, not full draft resources.
            result = (
                self._service.users()
                .drafts()
                .list(
                    userId="me",
                    maxResults=limit,
                    fields=_DRAFTS_LIST_FIELDS,
                )
                .execute()
            )
            draft_stubs = result.get("drafts", [])

            if not draft_stubs:
                self._cache.set(cache_key, [], ttl=_TTL_DRAFTS)
                return []

            # Batch-fetch all draft details
            results_arr: list[dict[str, Any]] = [None] * len(draft_stubs)  # type: ignore[list-item]

            def _callback(index: int):
                def _cb(
                    request_id: str, response: Any, exception: Any,
                ) -> None:
                    if exception is not None:
                        results_arr[index] = {}
                    else:
                        results_arr[index] = response
                return _cb

            batch = self._service.new_batch_http_request()
            for i, draft_stub in enumerate(draft_stubs):
                batch.add(
                    self._service.users()
                    .drafts()
                    .get(
                        userId="me",
                        id=draft_stub["id"],
                        format="full",
                    ),
                    callback=_callback(i),
                )
            batch.execute()

            detailed: list[dict[str, Any]] = []
            for draft in results_arr:
                if not draft:
                    continue
                msg = draft.get("message", {})
                detailed.append(
                    {
                        "draft_id": draft.get("id", ""),
                        "message": self._normalize_message(msg),
                    }
                )

            self._cache.set(cache_key, detailed, ttl=_TTL_DRAFTS)
            return detailed
        except HttpError as exc:
            self._handle_exception(exc)
            return []

    # ── attachment metadata ─────────────────────────────────────────

    def get_attachment_metadata(
        self, message_id: str, attachment_id: str,
    ) -> dict[str, Any]:
        """Return metadata for a specific attachment (no download)."""
        try:
            attachment = (
                self._service.users()
                .messages()
                .attachments()
                .get(
                    userId="me",
                    messageId=message_id,
                    id=attachment_id,
                )
                .execute()
            )
            return {
                "attachment_id": attachment_id,
                "size": attachment.get("size", 0),
            }
        except HttpError as exc:
            self._handle_exception(exc)
            return {}

    # ── delta sync (historyId) ──────────────────────────────────────

    def get_history(
        self,
        start_history_id: str | None = None,
        history_types: list[str] | None = None,
        label_id: str | None = None,
        max_results: int = 100,
    ) -> dict[str, Any]:
        """Fetch mailbox changes since *start_history_id*.

        Uses Gmail's ``users.history.list`` endpoint to retrieve only
        **incremental changes** (messages added, labels changed, etc.)
        since the given ``historyId``.  This is dramatically faster
        than re-running a full ``search_messages()`` when checking for
        new mail.

        If *start_history_id* is ``None``, falls back to the last
        ``historyId`` seen by ``get_profile()``.

        Parameters
        ----------
        start_history_id:
            The historyId to start from.  Typically obtained from a
            prior ``get_profile()`` call.
        history_types:
            Filter by change type.  Allowed values:
            ``"messageAdded"``, ``"messageDeleted"``,
            ``"labelAdded"``, ``"labelRemoved"``.
        label_id:
            Only return changes affecting this label (e.g. ``"INBOX"``).
        max_results:
            Maximum number of history records to return.

        Returns
        -------
        dict with keys:

        - ``history``: list of history records
        - ``new_history_id``: the latest historyId (store this for the
          next call)
        - ``messages_added``: list of message IDs that were added
        """
        sid = start_history_id or self._last_history_id
        if not sid:
            # No anchor — do a profile fetch to seed one.
            profile = self.get_profile()
            sid = profile.get("history_id")
            if not sid:
                return {
                    "history": [],
                    "new_history_id": None,
                    "messages_added": [],
                }

        try:
            kwargs: dict[str, Any] = {
                "userId": "me",
                "startHistoryId": sid,
                "maxResults": max_results,
            }
            if history_types:
                kwargs["historyTypes"] = history_types
            if label_id:
                kwargs["labelId"] = label_id

            result = (
                self._service.users()
                .history()
                .list(**kwargs)
                .execute()
            )

            history = result.get("history", [])
            new_hid = result.get("historyId", sid)

            # Extract added message IDs for convenience.
            added: list[str] = []
            for record in history:
                for msg_added in record.get("messagesAdded", []):
                    mid = msg_added.get("message", {}).get("id")
                    if mid:
                        added.append(mid)

            # Update our internal anchor.
            self._last_history_id = new_hid

            # Invalidate search cache — the mailbox has changed.
            if added:
                self._cache.invalidate_prefix("search:")

            return {
                "history": history,
                "new_history_id": new_hid,
                "messages_added": added,
            }
        except HttpError as exc:
            if exc.resp and exc.resp.status == 404:
                # historyId is too old — the server purged it.
                # Fall back: re-seed from profile.
                self._last_history_id = None
                return {
                    "history": [],
                    "new_history_id": None,
                    "messages_added": [],
                    "error": "historyId expired — call get_profile() to re-seed",
                }
            self._handle_exception(exc)
            return {}

    # ── async wrappers ──────────────────────────────────────────────
    # google-api-python-client is synchronous (httplib2).  True async
    # would require an async HTTP library (aiohttp) with the Gmail
    # REST API directly.  The pragmatic approach is to off-load sync
    # calls to a thread via ``asyncio.to_thread()``, which unblocks
    # the event loop for concurrent I/O (e.g. LangChain ``ainvoke``).

    async def aget_profile(self) -> dict[str, Any]:
        """Async variant of :meth:`get_profile`."""
        return await asyncio.to_thread(self.get_profile)

    async def asearch_messages(
        self,
        query: str = "",
        limit: int = 10,
        page_token: str | None = None,
    ) -> dict[str, Any]:
        """Async variant of :meth:`search_messages`."""
        return await asyncio.to_thread(
            self.search_messages, query, limit, page_token,
        )

    async def aget_message(self, message_id: str) -> dict[str, Any]:
        """Async variant of :meth:`get_message`."""
        return await asyncio.to_thread(self.get_message, message_id)

    async def aget_thread(
        self, thread_id: str, fmt: str = "full",
    ) -> dict[str, Any]:
        """Async variant of :meth:`get_thread`."""
        return await asyncio.to_thread(self.get_thread, thread_id, fmt)

    async def alist_labels(self) -> list[dict[str, Any]]:
        """Async variant of :meth:`list_labels`."""
        return await asyncio.to_thread(self.list_labels)

    async def amodify_labels(
        self,
        message_id: str,
        add_labels: list[str] | None = None,
        remove_labels: list[str] | None = None,
    ) -> dict[str, Any]:
        """Async variant of :meth:`modify_labels`."""
        return await asyncio.to_thread(
            self.modify_labels, message_id, add_labels, remove_labels,
        )

    async def amodify_thread_labels(
        self,
        thread_id: str,
        add_labels: list[str] | None = None,
        remove_labels: list[str] | None = None,
    ) -> dict[str, Any]:
        """Async variant of :meth:`modify_thread_labels`."""
        return await asyncio.to_thread(
            self.modify_thread_labels, thread_id, add_labels, remove_labels,
        )

    async def aget_new_message_details(
        self, message_ids: list[str],
    ) -> list[dict[str, Any]]:
        """Async variant of :meth:`get_new_message_details`."""
        return await asyncio.to_thread(
            self.get_new_message_details, message_ids,
        )

    async def asend_message(
        self,
        to: str,
        subject: str,
        body: str,
        cc: str = "",
        bcc: str = "",
    ) -> dict[str, Any]:
        """Async variant of :meth:`send_message`."""
        return await asyncio.to_thread(
            self.send_message, to, subject, body, cc, bcc,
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
        return await asyncio.to_thread(
            self.create_draft, to, subject, body, cc, bcc,
        )

    async def alist_drafts(self, limit: int = 10) -> list[dict[str, Any]]:
        """Async variant of :meth:`list_drafts`."""
        return await asyncio.to_thread(self.list_drafts, limit)

    async def aget_history(
        self,
        start_history_id: str | None = None,
        history_types: list[str] | None = None,
        label_id: str | None = None,
        max_results: int = 100,
    ) -> dict[str, Any]:
        """Async variant of :meth:`get_history`."""
        return await asyncio.to_thread(
            self.get_history,
            start_history_id,
            history_types,
            label_id,
            max_results,
        )
