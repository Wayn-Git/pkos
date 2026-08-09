"""Gmail LangChain tools for the PKOS agent.

Each ``@tool`` is a thin wrapper around :class:`GmailService`.  The
docstrings are intentionally verbose because the LLM reads them to
decide *when* to call each tool.

Usage::

    from backend.tools.gmail_tools import get_gmail_tools

    tools = get_gmail_tools()
    agent = create_agent(llm, tools=tools)
"""

from __future__ import annotations

import json
from typing import Optional

from langchain_core.tools import tool

from backend.services.gmail_service import GmailService


def _service() -> GmailService:
    """Lazy singleton so tools don't fail at import time."""
    return GmailService()


def _to_json(data: object) -> str:
    """Serialise a dict/list to a compact JSON string for the LLM."""
    return json.dumps(data, indent=2, default=str)


# ── tools ───────────────────────────────────────────────────────────


@tool
def get_gmail_profile() -> str:
    """Return the authenticated user's Gmail profile information.

    Use this tool when the user asks about their Gmail account, email
    address, or mailbox statistics.

    Returns a JSON object with fields: email, messages_total,
    threads_total, history_id.
    """
    return _to_json(_service().get_profile())


@tool
def search_gmail(query: str, limit: int = 10) -> str:
    """Search the user's Gmail inbox using Gmail's native search syntax.

    Use this tool when the user asks:
    - "Find emails about ..."
    - "Search my inbox for ..."
    - "Show me emails with attachments"
    - "Find emails from X about Y"

    Gmail search syntax is supported.  Common operators include:
    - ``from:sender`` — emails from a specific sender
    - ``to:recipient`` — emails sent to a specific recipient
    - ``subject:word`` — emails with a word in the subject
    - ``has:attachment`` — emails with attachments
    - ``after:YYYY/MM/DD`` — emails after a date
    - ``before:YYYY/MM/DD`` — emails before a date
    - ``is:unread`` — unread emails
    - ``label:name`` — emails with a specific label
    - ``"exact phrase"`` — exact phrase match

    Multiple operators can be combined, e.g.
    ``"from:github subject:review after:2026/01/01"``.

    Args:
        query: Gmail search query string.
        limit: Maximum number of emails to return (default 10).

    Returns a JSON object containing:
    - messages: list of normalized email objects (id, thread_id,
      subject, sender, recipients, date, snippet, body, attachments)
    - result_count: number of results returned
    - next_page_token: token for fetching more results (if available)

    Use this tool instead of get_emails_from_person or get_recent_emails
    when the user provides a specific search query or when you need
    fine-grained control over the search.
    """
    return _to_json(_service().search_emails(query=query, limit=limit))


@tool
def get_gmail_message(message_id: str) -> str:
    """Retrieve a single Gmail email by its message ID.

    Use this tool when the user asks:
    - "Open that email"
    - "Show me the full email"
    - "Read the email with ID ..."

    You typically get the message_id from a prior search_gmail or
    get_recent_emails call.

    Args:
        message_id: The Gmail message ID to retrieve.

    Returns a JSON object with the full normalized email including:
    id, thread_id, subject, sender, recipients, cc, date, labels,
    snippet, body (full text), and attachments (metadata only).
    """
    return _to_json(_service().get_email(message_id))


@tool
def get_gmail_conversation(thread_id: str) -> str:
    """Retrieve all messages in a Gmail conversation thread.

    Use this tool when the user asks:
    - "Show me the full conversation"
    - "What was the thread about?"
    - "Show me the latest conversation with X"

    You typically get the thread_id from a prior search_gmail,
    get_gmail_message, or get_recent_emails call.

    Args:
        thread_id: The Gmail thread ID to retrieve.

    Returns a JSON object with the thread ID, message count, and a
    list of all messages in chronological order.  Each message has
    full normalized fields (subject, sender, body, etc.).
    """
    return _to_json(_service().get_conversation(thread_id))


@tool
def get_recent_emails(days: int = 7, limit: int = 10) -> str:
    """Get the user's recent Gmail emails from the last few days.

    Use this tool when the user asks:
    - "What emails did I get today?"
    - "Show me this week's emails"
    - "Any new emails?"
    - "What emails did I receive recently?"

    Args:
        days: Look-back window in days (default 7).
        limit: Maximum number of emails to return (default 10).

    Returns a JSON object containing recent emails with their subject,
    sender, date, snippet, and other metadata.
    """
    return _to_json(_service().get_recent_emails(days=days, limit=limit))


@tool
def get_emails_from_person(sender: str, days: int = 30, limit: int = 10) -> str:
    """Find emails from a specific person or sender.

    Use this tool when the user asks:
    - "Emails from john@example.com"
    - "What did GitHub send me?"
    - "Show me messages from my professor"
    - "Find emails from X"

    Args:
        sender: Email address or name of the sender to search for.
        days: Look-back window in days (default 30).
        limit: Maximum number of emails to return (default 10).

    Returns a JSON object containing emails from the specified sender
    within the given time window, with full email metadata.
    """
    return _to_json(
        _service().get_emails_from_sender(sender=sender, days=days, limit=limit)
    )


@tool
def get_gmail_labels() -> str:
    """List all Gmail labels (folders and categories) for the user.

    Use this tool when the user asks:
    - "What labels do I have?"
    - "Show me my Gmail folders"
    - "What categories are set up?"

    Returns a JSON object with a count and list of all labels.  Each
    label has: id, name, type (system or user), messages_total, and
    messages_unread.

    Label IDs are needed for the modify_gmail_labels tool.
    """
    return _to_json(_service().list_labels())


@tool
def modify_gmail_labels(
    message_id: str,
    add_labels: Optional[list[str]] = None,
    remove_labels: Optional[list[str]] = None,
) -> str:
    """Add or remove labels on a Gmail message.

    Use this tool when the user asks:
    - "Mark this as important"
    - "Mark this email as read"
    - "Add label X to this email"
    - "Remove the INBOX label"
    - "Archive this email" (remove INBOX label)

    Common label IDs:
    - ``INBOX`` — the inbox
    - ``UNREAD`` — marks as unread (remove to mark as read)
    - ``STARRED`` — starred messages
    - ``IMPORTANT`` — important messages
    - ``SPAM`` — spam
    - ``TRASH`` — trash

    To mark as read:  remove_labels=["UNREAD"]
    To archive:       remove_labels=["INBOX"]
    To star:          add_labels=["STARRED"]

    This tool only modifies labels.  It does NOT delete messages
    permanently.

    Args:
        message_id: The Gmail message ID to modify.
        add_labels: Label IDs to add (e.g. ["STARRED", "IMPORTANT"]).
        remove_labels: Label IDs to remove (e.g. ["UNREAD"]).

    Returns the updated email with its new labels.
    """
    return _to_json(
        _service().modify_labels(
            message_id,
            add_labels=add_labels,
            remove_labels=remove_labels,
        )
    )


@tool
def send_gmail(
    to: str,
    subject: str,
    body: str,
    cc: Optional[str] = None,
    bcc: Optional[str] = None,
) -> str:
    """Send an email through the user's Gmail account.

    IMPORTANT: Always confirm with the user before sending an email.
    Never send an email when the user's intent is ambiguous.  If the
    user says something like "maybe send" or "I'm thinking about
    emailing", ask for explicit confirmation first.

    Use this tool when the user explicitly asks:
    - "Send an email to X saying ..."
    - "Email X about ..."
    - "Reply to X with ..."

    Args:
        to: Recipient email address(es), comma-separated for multiple.
        subject: Email subject line.
        body: Plain-text email body.
        cc: Optional CC recipients, comma-separated.
        bcc: Optional BCC recipients, comma-separated.

    Returns a JSON object with the sent message ID, thread ID, and
    status ("sent").
    """
    return _to_json(
        _service().send_email(
            to=to, subject=subject, body=body,
            cc=cc or "", bcc=bcc or "",
        )
    )


@tool
def create_gmail_draft(
    to: str,
    subject: str,
    body: str,
    cc: Optional[str] = None,
    bcc: Optional[str] = None,
) -> str:
    """Create a Gmail draft without sending it.

    Use this tool when the user asks:
    - "Draft an email to X"
    - "Prepare an email but don't send it"
    - "Save this as a draft"

    This is safer than send_gmail when the user wants to review the
    email before sending.  Prefer this tool when the user's intent
    suggests they want to compose but not immediately send.

    Args:
        to: Recipient email address(es), comma-separated for multiple.
        subject: Email subject line.
        body: Plain-text email body.
        cc: Optional CC recipients, comma-separated.
        bcc: Optional BCC recipients, comma-separated.

    Returns a JSON object with the draft ID, associated message ID,
    and status ("draft_created").
    """
    return _to_json(
        _service().create_draft(
            to=to, subject=subject, body=body,
            cc=cc or "", bcc=bcc or "",
        )
    )


# ── tool list helper ────────────────────────────────────────────────


def get_gmail_tools() -> list:
    """Return all Gmail tools for binding to a LangChain agent.

    Usage::

        from backend.tools.gmail_tools import get_gmail_tools
        agent = create_agent(llm, tools=get_gmail_tools())
    """
    return [
        get_gmail_profile,
        search_gmail,
        get_gmail_message,
        get_gmail_conversation,
        get_recent_emails,
        get_emails_from_person,
        get_gmail_labels,
        modify_gmail_labels,
        send_gmail,
        create_gmail_draft,
    ]
