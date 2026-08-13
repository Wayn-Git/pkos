"""Shared helpers for the PKOS tool layer.

Avoids duplicating ``_to_json`` and error-handling boilerplate across
every ``*_tools.py`` module.
"""

from __future__ import annotations

import functools
import json
from typing import Any, Callable

from backend.connectors.github.exceptions import GitHubConnectorError
from backend.connectors.gmail.exceptions import GmailConnectorError


def to_json(data: object) -> str:
    """Serialise a dict/list to a compact JSON string for the LLM."""
    return json.dumps(data, indent=2, default=str)


def tool_error_handler(fn: Callable[..., str]) -> Callable[..., str]:
    """Decorator that catches connector exceptions at the tool boundary.

    Returns a clean JSON error string the LLM can interpret instead of
    letting raw tracebacks propagate.
    """

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> str:
        try:
            return fn(*args, **kwargs)
        except (GmailConnectorError, GitHubConnectorError) as exc:
            return to_json({
                "error": type(exc).__name__,
                "message": str(exc),
                "status": getattr(exc, "status", None),
            })

    # Preserve the original for async generation (LangChain inspects
    # the function, not the wrapper, for schema extraction).
    wrapper.__wrapped__ = fn  # type: ignore[attr-defined]
    return wrapper
