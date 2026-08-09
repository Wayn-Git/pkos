"""Gmail API client.

Low-level wrapper around the **Google Gmail API** (via
``google-api-python-client``) that handles OAuth 2.0 authentication,
pagination, MIME parsing, and error translation.  Returns plain Python
dicts/lists — no Google API objects leak out.

This module is intentionally free of any LangChain, LLM, or PKOS
business-logic imports.
"""

from __future__ import annotations

import base64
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

# Gmail API scopes — gmail.modify covers read, send, and label changes
# but does NOT include permanent deletion.
_SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]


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
        self._service = self._authenticate()

    # ── authentication ──────────────────────────────────────────────

    def _authenticate(self) -> Any:
        """Perform OAuth 2.0 authentication and return a Gmail service."""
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
            return build("gmail", "v1", credentials=creds)
        except Exception as exc:
            raise GmailAuthenticationError(
                f"Failed to build Gmail service: {exc}"
            ) from exc

    # ── helpers ─────────────────────────────────────────────────────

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
        body = ""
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
                # Nested multipart — recurse
                nested = GmailClient._extract_body(part)
                if nested:
                    plain_text = plain_text or nested

        return plain_text or html_text

    @staticmethod
    def _extract_attachments(payload: dict[str, Any]) -> list[dict[str, Any]]:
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
            # Recurse into nested multipart
            if part.get("parts"):
                attachments.extend(GmailClient._extract_attachments(part))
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

    # ── profile ─────────────────────────────────────────────────────

    def get_profile(self) -> dict[str, Any]:
        """Return the authenticated user's Gmail profile."""
        try:
            profile = (
                self._service.users()
                .getProfile(userId="me")
                .execute()
            )
            return {
                "email": profile.get("emailAddress", ""),
                "messages_total": profile.get("messagesTotal", 0),
                "threads_total": profile.get("threadsTotal", 0),
                "history_id": profile.get("historyId", ""),
            }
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

        Parameters
        ----------
        query:
            Gmail search query (e.g. ``"from:github subject:review"``).
        limit:
            Maximum number of messages to return.
        page_token:
            Token for fetching the next page of results.
        """
        try:
            kwargs: dict[str, Any] = {
                "userId": "me",
                "q": query,
                "maxResults": limit,
            }
            if page_token:
                kwargs["pageToken"] = page_token

            result = self._service.users().messages().list(**kwargs).execute()
            messages = result.get("messages", [])

            # Fetch full message details for each result
            detailed: list[dict[str, Any]] = []
            for msg_stub in messages:
                msg = (
                    self._service.users()
                    .messages()
                    .get(userId="me", id=msg_stub["id"], format="full")
                    .execute()
                )
                detailed.append(self._normalize_message(msg))

            return {
                "messages": detailed,
                "result_count": len(detailed),
                "next_page_token": result.get("nextPageToken"),
            }
        except HttpError as exc:
            self._handle_exception(exc)
            return {}

    # ── messages ────────────────────────────────────────────────────

    def get_message(self, message_id: str) -> dict[str, Any]:
        """Retrieve a single Gmail message by ID.

        Returns a normalized message dict with headers, body, and
        attachment metadata.
        """
        try:
            msg = (
                self._service.users()
                .messages()
                .get(userId="me", id=message_id, format="full")
                .execute()
            )
            return self._normalize_message(msg)
        except HttpError as exc:
            self._handle_exception(exc)
            return {}

    # ── threads ─────────────────────────────────────────────────────

    def get_thread(self, thread_id: str) -> dict[str, Any]:
        """Retrieve all messages in a Gmail thread.

        Returns a dict with the thread ID and a list of normalized
        messages in chronological order.
        """
        try:
            thread = (
                self._service.users()
                .threads()
                .get(userId="me", id=thread_id, format="full")
                .execute()
            )
            messages = [
                self._normalize_message(m)
                for m in thread.get("messages", [])
            ]
            return {
                "id": thread.get("id", ""),
                "messages_count": len(messages),
                "messages": messages,
            }
        except HttpError as exc:
            self._handle_exception(exc)
            return {}

    # ── labels ──────────────────────────────────────────────────────

    def list_labels(self) -> list[dict[str, Any]]:
        """Return all Gmail labels for the authenticated user."""
        try:
            result = (
                self._service.users().labels().list(userId="me").execute()
            )
            labels = result.get("labels", [])
            return [
                {
                    "id": label.get("id", ""),
                    "name": label.get("name", ""),
                    "type": label.get("type", ""),
                    "messages_total": label.get("messagesTotal"),
                    "messages_unread": label.get("messagesUnread"),
                }
                for label in labels
            ]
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

        Parameters
        ----------
        message_id:
            The Gmail message ID.
        add_labels:
            Label IDs to add.
        remove_labels:
            Label IDs to remove.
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
            return self._normalize_message(
                self._service.users()
                .messages()
                .get(userId="me", id=msg["id"], format="full")
                .execute()
            )
        except HttpError as exc:
            self._handle_exception(exc)
            return {}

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

        Constructs a proper MIME message and sends it via the Gmail API.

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
        try:
            mime = self._build_mime_message(to, subject, body, cc, bcc)
            sent = (
                self._service.users()
                .messages()
                .send(userId="me", body=mime)
                .execute()
            )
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
        try:
            mime = self._build_mime_message(to, subject, body, cc, bcc)
            draft = (
                self._service.users()
                .drafts()
                .create(userId="me", body={"message": mime})
                .execute()
            )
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

        Parameters
        ----------
        limit:
            Maximum number of drafts to return.
        """
        try:
            result = (
                self._service.users()
                .drafts()
                .list(userId="me", maxResults=limit)
                .execute()
            )
            drafts = result.get("drafts", [])
            detailed: list[dict[str, Any]] = []
            for draft_stub in drafts:
                draft = (
                    self._service.users()
                    .drafts()
                    .get(userId="me", id=draft_stub["id"], format="full")
                    .execute()
                )
                msg = draft.get("message", {})
                detailed.append(
                    {
                        "draft_id": draft.get("id", ""),
                        "message": self._normalize_message(msg),
                    }
                )
            return detailed
        except HttpError as exc:
            self._handle_exception(exc)
            return []

    # ── attachment metadata ─────────────────────────────────────────

    def get_attachment_metadata(
        self, message_id: str, attachment_id: str
    ) -> dict[str, Any]:
        """Return metadata for a specific attachment (no download).

        Parameters
        ----------
        message_id:
            The Gmail message ID containing the attachment.
        attachment_id:
            The attachment ID from the message payload.
        """
        try:
            attachment = (
                self._service.users()
                .messages()
                .attachments()
                .get(userId="me", messageId=message_id, id=attachment_id)
                .execute()
            )
            return {
                "attachment_id": attachment_id,
                "size": attachment.get("size", 0),
            }
        except HttpError as exc:
            self._handle_exception(exc)
            return {}
