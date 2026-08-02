# PKOS Coding Style Guide

## Naming Conventions

| Element | Convention | Example |
|---------|------------|---------|
| **Packages/Modules** | snake_case | `api_chat.py`, `text_to_entries.py` |
| **Classes** | PascalCase | `ChatMessageModel`, `TextToEntries`, `EmbeddingsModel` |
| **Functions/Methods** | snake_case | `aget_conversation_by_user`, `update_embeddings` |
| **Async Functions** | `a` prefix + snake_case | `aget_user_name`, `aupdate_agent` |
| **Variables** | snake_case | `conversation_id`, `chat_model` |
| **Constants** | UPPER_SNAKE_CASE | `DEFAULT_AGENT_NAME`, `SCHEDULE_LEADER_NAME` |
| **Enums** | PascalCase class, UPPER_SNAKE_CASE values | `class ModelType: OPENAI = "openai"` |
| **Django Models** | PascalCase, singular | `KhojUser`, `Entry`, `Agent` |
| **Database Fields** | snake_case | `created_at`, `file_path`, `hashed_value` |
| **Environment Variables** | `PKOS_` prefix, UPPER_SNAKE_CASE | `PKOS_OLLAMA_BASE_URL`, `PKOS_TELEGRAM_BOT_TOKEN` |
| **Pydantic Models** | PascalCase, suffix `Request`/`Response`/`Body` | `ChatRequestBody`, `ModifyAgentBody` |

## Folder Organization

```
src/pkos/
├── routers/          # FastAPI routers (one per domain)
│   ├── api_*.py      # API endpoints grouped by feature
├── processor/        # Business logic (content, conversation, embeddings)
│   ├── content/      # One module per file type
│   └── conversation/ # One module per LLM provider
├── database/
│   ├── models/       # Django models only
│   └── adapters/     # Data access (no business logic)
├── search_filter/    # Query parsing (one filter per file)
├── utils/            # Pure utilities (no Django/FastAPI deps)
└── configure.py      # App wiring (routes, middleware, init)
```

**Rules:**
- Routers only handle HTTP concerns (validation, serialization, auth)
- Business logic lives in `processor/` and `database/adapters/`
- Adapters are thin wrappers around Django ORM — no LLM calls
- `utils/` must not import Django or FastAPI

## Error Handling

### HTTP Exceptions
```python
from fastapi import HTTPException

# Use appropriate status codes
raise HTTPException(status_code=404, detail="Conversation not found")
raise HTTPException(status_code=400, detail="Invalid agent slug")
raise HTTPException(status_code=500, detail="Internal server error")
```

### Database Errors
```python
from django.db.utils import IntegrityError

try:
    obj = Model.objects.create(...)
except IntegrityError as e:
    logger.debug(f"Duplicate entry: {e}")
    raise HTTPException(status_code=409, detail="Already exists")
```

### Validation Errors
```python
from django.core.exceptions import ValidationError

def clean(self):
    if self.api_key is None:
        raise ValidationError({"api_key": "API key required"})
```

### Async Error Handling in Streaming
```python
async def event_generator(...):
    try:
        async for chunk in llm_stream:
            yield chunk
    except Exception as e:
        if not cancellation_event.is_set():
            logger.error(f"Streaming error: {e}", exc_info=True)
            yield error_event(str(e))
    finally:
        await cleanup()
```

## Logging

```python
import logging
logger = logging.getLogger(__name__)

# Levels
logger.debug("Detailed debug info")
logger.info("General operation: 📬 Updating content index")
logger.warning("Degraded operation: Falling back to local embeddings")
logger.error("Operation failed", exc_info=True)  # Include traceback

# Structured logging with context
logger.info(f"Chat response: latency={latency:.3f}s cost=${cost:.5f}")
```

**Prefix conventions:**
- `🚀` / `🚒` — Startup
- `📬` / `📪` — Content indexing
- `🔍` — Search
- `🤖` — Telegram bot
- `🔒` / `🔓` — Process locks
- `🌑` / `🌒` / `🌖` — Shutdown/Ready/Stopping

## Environment Variables

All config via environment variables with `PKOS_` prefix (or standard Django/Postgres names).

```python
# Good: explicit default, type conversion
OLLAMA_BASE_URL = os.getenv("PKOS_OLLAMA_BASE_URL", "http://localhost:11434/v1")
USE_EMBEDDED_DB = is_env_var_true("USE_EMBEDDED_DB")

# Helper for boolean env vars
def is_env_var_true(var_name: str) -> bool:
    return os.getenv(var_name, "").lower() in ("true", "1", "yes")
```

**Never** hardcode secrets. Use `.env.example` as template.

## Type Hints

```python
from typing import Optional, List, Dict, Any, Union
from pydantic import BaseModel, Field

# Function signatures
async def aget_conversation_by_user(
    user: KhojUser,
    conversation_id: str = None,
    title: str = None,
    create_new: bool = False,
) -> Optional[Conversation]:

# Pydantic models for API contracts
class ChatRequestBody(BaseModel):
    q: str
    n: Optional[int] = 5
    conversation_id: Optional[str] = None
    stream: bool = True
    images: Optional[List[str]] = None
```

**Requirements:**
- All public functions must have type hints
- Use `Optional[T]` not `T | None` (Python 3.10 compat)
- Pydantic models for all request/response bodies
- `from __future__ import annotations` not used (explicit imports)

## Formatting

Enforced by **ruff** (line-length=120, target-version=py310):

```bash
uv run ruff check src/pkos      # Lint
uv run ruff format src/pkos     # Format
```

**Key rules:**
- 120 char line length
- Double quotes for strings
- Trailing commas in multi-line structures
- No `E501` (line too long) — ignored in config

## Component Structure

### FastAPI Router
```python
# api_chat.py
from fastapi import APIRouter, Depends, Request
from starlette.authentication import requires

api_chat = APIRouter()
logger = logging.getLogger(__name__)

@api_chat.get("/history")
@requires(["authenticated"])
def chat_history(request: Request, conversation_id: str = None):
    user = request.user.object
    # Delegate to adapter
    conversation = ConversationAdapters.get_conversation_by_user(user, conversation_id)
    return {"status": "ok", "response": conversation.conversation_log}
```

### Database Adapter
```python
# database/adapters/__init__.py
class ConversationAdapters:
    @staticmethod
    @require_valid_user
    def get_conversation_by_user(user: KhojUser, conversation_id: str = None) -> Optional[Conversation]:
        # Sync version
        ...

    @staticmethod
    @arequire_valid_user
    async def aget_conversation_by_user(...) -> Optional[Conversation]:
        # Async version (preferred for FastAPI)
        ...
```

### Processor (Content)
```python
# processor/content/markdown/markdown_to_entries.py
from pkos.processor.content.text_to_entries import TextToEntries

class MarkdownToEntries(TextToEntries):
    def process(self, files: dict[str, str], user: KhojUser, regenerate: bool = False) -> Tuple[int, int]:
        entries = self.parse_markdown(files)
        entries = self.split_entries_by_max_tokens(entries)
        return self.update_embeddings(user, entries, "markdown", "computer")
```

## Patterns to Follow

### 1. Sync + Async Adapter Pairs
```python
# Sync for Django management commands, background jobs
@require_valid_user
def get_conversation_by_user(user: KhojUser, ...) -> Conversation:

# Async for FastAPI handlers
@arequire_valid_user
async def aget_conversation_by_user(user: KhojUser, ...) -> Conversation:
    return await sync_to_async(get_conversation_by_user)(user, ...)
```

### 2. Process Locks for Concurrency Control
```python
# In configure.py scheduled jobs
@schedule.repeat(schedule.every(22).to(25).hours)
@clean_connections
def update_content_index_regularly():
    ProcessLockAdapters.run_with_lock(
        update_content_index, ProcessLock.Operation.INDEX_CONTENT, max_duration_in_seconds=7200
    )
```

### 3. Connection Cleanup Decorator
```python
def clean_connections(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        close_old_connections()
        try:
            return func(*args, **kwargs)
        finally:
            close_old_connections()
    return wrapper
```

### 4. Rate Limiting via Adapters
```python
# In routers/helpers.py
class ApiUserRateLimiter:
    def __init__(self, limit: int, window: int, slug: str):
        ...

    async def __call__(self, request: Request, user: KhojUser):
        # Check UserRequests table, raise 429 if exceeded
```

### 5. Global State for Models
```python
# utils/state.py
embeddings_model: Dict[str, EmbeddingsModel] = {}
cross_encoder_model: Dict[str, CrossEncoderModel] = {}
query_cache: Dict[UUID, LRU] = {}
telemetry: List[dict] = []

# Initialized in configure.py:initialize_server()
```

### 6. Streaming with Cancellation
```python
cancellation_event = asyncio.Event()

async def monitor_disconnection():
    while not cancellation_event.is_set():
        if request.is_disconnected():
            cancellation_event.set()
        await asyncio.sleep(0.1)

# Check cancellation_event.is_set() before each yield
```

## Patterns to Avoid

| Anti-Pattern | Why | Alternative |
|--------------|-----|-------------|
| Business logic in routers | Hard to test, couples HTTP to logic | Delegate to `processor/` or `adapters/` |
| Direct ORM in routers | Bypasses validation, inconsistent | Use `DatabaseAdapters` |
| Blocking calls in async functions | Blocks event loop | Use `sync_to_async` or `run_in_executor` |
| Global mutable state without locks | Race conditions | Use `ProcessLock` or `asyncio.Lock` |
| `print()` statements | Not captured in logs | Use `logger.debug/info/warning/error` |
| Bare `except:` | Swallows critical errors | Catch specific exceptions |
| Hardcoded model names | Can't configure via admin | Use `ChatModel` / `SearchModelConfig` from DB |
| `khoj` imports | Upstream naming | Use `pkos` package everywhere |

## Django-Specific Conventions

- **Model names**: Singular (`Entry`, not `Entries`)
- **Foreign keys**: `related_name` plural (`fileobject_set`, `githubrepoconfig`)
- **Abstract base**: `DbBaseModel` with `created_at`/`updated_at`
- **Signals**: Use `@receiver(pre_save, sender=Model)` for validation
- **Migrations**: Auto-generated, never edit by hand
- **Admin**: Register in `database/admin.py` with `unfold` widgets

## Testing Conventions

```python
# pytest-django style
@pytest.mark.django_db
async def test_aget_conversation_by_user(default_user):
    conversation = await ConversationAdapters.acreate_conversation_session(default_user)
    fetched = await ConversationAdapters.aget_conversation_by_user(default_user, str(conversation.id))
    assert fetched.id == conversation.id
```

- Tests in `tests/` (currently empty — needs porting from upstream)
- Use `pytest-asyncio` for async tests
- Fixtures in `conftest.py` for user, db setup