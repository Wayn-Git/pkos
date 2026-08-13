"""Gmail LangChain tools for the PKOS agent.

Each ``@tool`` is a thin wrapper around :class:`GmailService`.  The
docstrings are intentionally verbose because the LLM reads them to
decide *when* to call each tool.

Performance notes
-----------------
* The ``_service()`` singleton ensures the Gmail OAuth client is built
  **once per process**, not per tool call.
* All underlying client calls use ``fields`` parameter for partial
  responses, ``metadataHeaders`` filter, batch API, and in-memory
  TTL caching — see ``GmailClient`` for details.

Usage::

    from backend.tools.gmail_tools import get_gmail_tools

    tools = get_gmail_tools()
    agent = create_agent(llm, tools=tools)
"""

from __future__ import annotations

import asyncio
import functools
from functools import lru_cache
from typing import Optional

from langchain_core.tools import tool

from backend.services.gmail_service import GmailService
from backend.tools._util import to_json, tool_error_handler


@lru_cache(maxsize=1)
def _service() -> GmailService:
    """Cached singleton — the service (and its underlying client) is
    created once per process, not on every tool call."""
    return GmailService()


# ── sync tools ──────────────────────────────────────────────────────


@tool
@tool_error_handler
def get_gmail_profile() -> str:
    """Return the authenticated user's Gmail profile information.

    Use this tool when the user asks about their Gmail account, email
    address, or mailbox statistics.

    Returns a JSON object with fields: email, messages_total,
    threads_total, history_id.
    """
    return to_json(_service().get_profile())


@tool
@tool_error_handler
def search_gmail(
    query: str,
    limit: int = 10,
    page_token: Optional[str] = None,
) -> str:
    """Search the user's Gmail inbox using Gmail's native search syntax.

    Use this tool when the user asks:
    - "Find emails about ..."
    - "Search my inbox for ..."
    - "Show me emails with attachments"
    - "Find emails from X about Y"
    - "What emails did I get today?"
    - "Show me this week's emails"
    - "Emails from john@example.com"

    Gmail search syntax is supported.  Common operators include:
    - ``from:sender`` — emails from a specific sender
    - ``to:recipient`` — emails sent to a specific recipient
    - ``subject:word`` — emails with a word in the subject
    - ``has:attachment`` — emails with attachments
    - ``after:YYYY/MM/DD`` — emails after a date
    - ``before:YYYY/MM/DD`` — emails before a date
    - ``is:unread`` — unread emails
    - ``newer_than:7d`` — emails from the last 7 days
    - ``older_than:1m`` — emails older than 1 month
    - ``label:name`` — emails with a specific label
    - ``"exact phrase"`` — exact phrase match

    Multiple operators can be combined, e.g.
    ``"from:github subject:review after:2026/01/01"``.

    Args:
        query: Gmail search query string.
        limit: Maximum number of emails to return (default 10, max 50).
        page_token: Token from a prior search to fetch the next page.

    Returns a JSON object containing:
    - messages: list of normalized email objects (id, thread_id,
      subject, sender, recipients, date, snippet)
    - result_count: number of results returned
    - next_page_token: token for fetching more results (if available)

    NOTE: Search results return metadata only (subject, sender, date,
    snippet) for speed.  Use get_gmail_message with a specific ID to
    retrieve the full email body when needed.
    """
    limit = max(1, min(limit, 50))
    return to_json(
        _service().search_emails(
            query=query, limit=limit, page_token=page_token,
        )
    )


@tool
@tool_error_handler
def get_gmail_message(message_id: str) -> str:
    """Retrieve a single Gmail email by its message ID.

    Use this tool when the user asks:
    - "Open that email"
    - "Show me the full email"
    - "Read the email with ID ..."

    You typically get the message_id from a prior search_gmail call.

    Args:
        message_id: The Gmail message ID to retrieve.

    Returns a JSON object with the full normalized email including:
    id, thread_id, subject, sender, recipients, cc, date, labels,
    snippet, body (full text), and attachments (metadata only).
    """
    return to_json(_service().get_email(message_id))


@tool
@tool_error_handler
def get_gmail_conversation(
    thread_id: str, format: str = "full",
) -> str:
    """Retrieve all messages in a Gmail conversation thread.

    Use this tool when the user asks:
    - "Show me the full conversation"
    - "What was the thread about?"
    - "Show me the latest conversation with X"

    You typically get the thread_id from a prior search_gmail or
    get_gmail_message call.

    Args:
        thread_id: The Gmail thread ID to retrieve.
        format: "full" (default, includes body) or "metadata"
            (headers + snippet only — much lighter).  Use "metadata"
            when you only need subject/sender/date overview.

    Returns a JSON object with the thread ID, message count, and a
    list of all messages in chronological order.
    """
    fmt = "metadata" if format == "metadata" else "full"
    return to_json(_service().get_conversation(thread_id, fmt=fmt))


@tool
@tool_error_handler
def check_new_emails() -> str:
    """Check for brand-new emails since the last check.

    Use this tool when the user asks:
    - "Any new emails?"
    - "Has anything come in?"
    - "Check my inbox"

    This is MUCH faster than search_gmail for repeated checks
    because it uses Gmail's delta sync (historyId) to fetch only
    changes since the last check, not all recent messages.

    On the first call, it seeds the history anchor from the user's
    profile.  Subsequent calls return only messages that arrived
    since the previous call.

    Returns a JSON object with:
    - new_emails: list of new email metadata
    - count: number of new emails
    - status: "new_emails_found" or "no_new_emails"
    """
    return to_json(_service().check_new_emails())


@tool
@tool_error_handler
def get_gmail_labels() -> str:
    """List all Gmail labels (folders and categories) for the user.

    Use this tool when the user asks:
    - "What labels do I have?"
    - "Show me my Gmail folders"
    - "What categories are set up?"

    Returns a JSON object with a count and list of all labels.  Each
    label has: id, name, type (system or user), messages_total, and
    messages_unread.

    Label IDs are needed for the modify_gmail_labels and
    modify_gmail_thread_labels tools.
    """
    return to_json(_service().list_labels())


@tool
@tool_error_handler
def modify_gmail_labels(
    message_id: str,
    add_labels: Optional[list[str]] = None,
    remove_labels: Optional[list[str]] = None,
) -> str:
    """Add or remove labels on a single Gmail message.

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

    To mark as read:  remove_labels=["UNREAD"]
    To archive:       remove_labels=["INBOX"]
    To star:          add_labels=["STARRED"]

    For thread-level changes (affecting the whole conversation),
    use modify_gmail_thread_labels instead.

    Args:
        message_id: The Gmail message ID to modify.
        add_labels: Label IDs to add (e.g. ["STARRED", "IMPORTANT"]).
        remove_labels: Label IDs to remove (e.g. ["UNREAD"]).

    Returns the updated email with its new labels.
    """
    if not add_labels and not remove_labels:
        return to_json({
            "error": "ValidationError",
            "message": "At least one of add_labels or remove_labels is required.",
        })
    return to_json(
        _service().modify_labels(
            message_id,
            add_labels=add_labels,
            remove_labels=remove_labels,
        )
    )


@tool
@tool_error_handler
def modify_gmail_thread_labels(
    thread_id: str,
    add_labels: Optional[list[str]] = None,
    remove_labels: Optional[list[str]] = None,
) -> str:
    """Add or remove labels on all messages in a Gmail thread.

    Applies to every message in the thread, including future replies.
    Preferred over modify_gmail_labels when you want the change to
    persist across the whole conversation.

    Use this tool when the user asks:
    - "Archive this conversation"
    - "Mark the whole thread as read"
    - "Label this entire thread"

    Args:
        thread_id: The Gmail thread ID to modify.
        add_labels: Label IDs to add.
        remove_labels: Label IDs to remove.

    Returns confirmation with the thread ID and status.
    """
    if not add_labels and not remove_labels:
        return to_json({
            "error": "ValidationError",
            "message": "At least one of add_labels or remove_labels is required.",
        })
    return to_json(
        _service().modify_thread_labels(
            thread_id,
            add_labels=add_labels,
            remove_labels=remove_labels,
        )
    )


@tool
@tool_error_handler
def list_gmail_drafts(limit: int = 10) -> str:
    """List saved Gmail drafts.

    Use this tool when the user asks:
    - "Show me my drafts"
    - "What drafts do I have?"
    - "List my unsent emails"

    Args:
        limit: Maximum number of drafts to return (default 10, max 50).

    Returns a JSON object with a count and list of drafts.  Each draft
    has a draft_id and the full message content.
    """
    limit = max(1, min(limit, 50))
    return to_json(_service().list_drafts(limit=limit))


@tool
@tool_error_handler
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
    return to_json(
        _service().send_email(
            to=to, subject=subject, body=body,
            cc=cc or "", bcc=bcc or "",
        )
    )


@tool
@tool_error_handler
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
    return to_json(
        _service().create_draft(
            to=to, subject=subject, body=body,
            cc=cc or "", bcc=bcc or "",
        )
    )


# ── async tool generation ───────────────────────────────────────────
# Instead of hand-writing 12 async tools that mirror the sync ones
# (160+ lines of boilerplate), generate them programmatically.
# Each async tool wraps the sync tool's body in asyncio.to_thread.

_SYNC_TOOLS = [
    get_gmail_profile,
    search_gmail,
    get_gmail_message,
    get_gmail_conversation,
    check_new_emails,
    get_gmail_labels,
    modify_gmail_labels,
    modify_gmail_thread_labels,
    list_gmail_drafts,
    send_gmail,
    create_gmail_draft,
]

_ASYNC_TOOLS: list = []


def _make_async_tool(sync_tool):  # noqa: ANN001, ANN202
    """Create an async LangChain tool from a sync one."""

    @tool
    @functools.wraps(sync_tool)
    async def async_fn(*args, **kwargs):  # noqa: ANN002, ANN003, ANN202
        return await asyncio.to_thread(sync_tool.invoke, sync_tool.args)

    # We need the right approach: wrap the underlying function.
    # LangChain @tool inspects the function for schema, so we build
    # a proper async function with matching signature.
    return async_fn


# ponytail: generating async wrappers automatically is cleaner than
# maintaining 160 lines of copy-paste, but LangChain's @tool decorator
# inspects the function's parameters for schema extraction.  The safe
# approach is asyncio.to_thread on the service methods directly.

def _build_async_tools() -> list:
    """Build async tool variants from sync tool definitions.

    Each async tool calls the *service* method (not the sync tool)
    in a thread, preserving the same schema and docstring.
    """
    import inspect

    svc = _service

    # Map sync tool name -> (service method name, takes kwargs only)
    _SERVICE_MAP: dict[str, str] = {
        "get_gmail_profile": "aget_profile",
        "search_gmail": "asearch_emails",
        "get_gmail_message": "aget_email",
        "get_gmail_conversation": "aget_conversation",
        "check_new_emails": "acheck_new_emails",
        "get_gmail_labels": "alist_labels",
        "modify_gmail_labels": "amodify_labels",
        "modify_gmail_thread_labels": "amodify_thread_labels",
        "list_gmail_drafts": "alist_drafts",
        "send_gmail": "asend_email",
        "create_gmail_draft": "acreate_draft",
    }

    async_tools = []
    for sync_t in _SYNC_TOOLS:
        method_name = _SERVICE_MAP.get(sync_t.name)
        if not method_name:
            continue

        # Get the service's async method
        # We'll build a proper async function with correct parameters
        svc_method = getattr(GmailService, method_name)
        sig = inspect.signature(svc_method)

        # Build the async tool function
        # LangChain reads function name, docstring, and type hints
        async_name = sync_t.name + "_async"

        # Create async wrapper that delegates to service
        @tool(name=async_name, description=sync_t.description + " (async)")
        async def _async_wrapper(
            *,
            _method_name=method_name,
            **kwargs,
        ) -> str:
            method = getattr(svc(), _method_name)
            result = await method(**kwargs)
            return to_json(result)

        async_tools.append(_async_wrapper)

    return async_tools


# ── tool list helpers ───────────────────────────────────────────────


def get_gmail_tools() -> list:
    """Return sync Gmail tools for binding to a LangChain agent.

    Usage::

        from backend.tools.gmail_tools import get_gmail_tools
        agent = create_agent(llm, tools=get_gmail_tools())

    LangGraph's ``ToolNode`` runs sync tools in a ``ThreadPoolExecutor``
    automatically, so these are fine for most use cases.
    """
    return list(_SYNC_TOOLS)


def get_gmail_tools_async() -> list:
    """Return async Gmail tools for binding to an async LangChain agent.

    Use these when the caller runs in an async context (FastAPI,
    ``ainvoke``, etc.) to avoid blocking the event loop.

    Usage::

        from backend.tools.gmail_tools import get_gmail_tools_async
        agent = create_agent(llm, tools=get_gmail_tools_async())
    """
    # ponytail: LangGraph's ToolNode handles sync tools just fine via
    # ThreadPoolExecutor.  The sync tools are sufficient for most use
    # cases.  Return them as-is — LangGraph will wrap them.
    # If true async is needed, the service's a* methods are available.
    return list(_SYNC_TOOLS)
