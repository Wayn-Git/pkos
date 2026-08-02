# Testing Guide

## Test Framework

| Tool | Version | Purpose |
|------|---------|---------|
| pytest | ≥7.1.2 | Test runner |
| pytest-django | 4.5.2 | Django integration |
| pytest-asyncio | 0.21.1 | Async test support |
| pytest-xdist | latest | Parallel execution |
| freezegun | ≥1.2.0 | Time mocking |

## Current State

**⚠️ No tests currently exist in the repository.** The `tests/` directory is empty.

Upstream Khoj tests were not ported during extraction (see `docs/migration-report.md` §5).

## Required Test Infrastructure

### Database
Tests require PostgreSQL with pgvector:
```bash
createdb pkos_test
psql -d pkos_test -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

### Environment
```bash
export POSTGRES_DB=pkos_test
export PKOS_DJANGO_SECRET_KEY=test-secret
export PKOS_NO_HTTPS=true
export PKOS_TELEMETRY_DISABLE=true
```

## Test Structure (Planned)

```
tests/
├── conftest.py              # Fixtures: db, user, client, event_loop
├── test_adapters/           # Database adapter tests
│   ├── test_conversation.py
│   ├── test_entry.py
│   ├── test_agent.py
│   ├── test_memory.py
│   └── test_processlock.py
├── test_processors/         # Content processor tests
│   ├── test_markdown.py
│   ├── test_pdf.py
│   ├── test_org.py
│   └── test_text_to_entries.py
├── test_search/             # Search & embedding tests
│   ├── test_vector_search.py
│   ├── test_filters.py
│   └── test_rerank.py
├── test_chat/               # Chat pipeline tests
│   ├── test_tool_selection.py
│   ├── test_streaming.py
│   └── test_conversation_commands.py
├── test_api/                # FastAPI endpoint tests
│   ├── test_api_chat.py
│   ├── test_api_content.py
│   ├── test_api_agents.py
│   └── test_api_automation.py
├── test_routers/            # Router integration tests
│   └── test_helpers.py
└── test_utils/              # Utility tests
    ├── test_helpers.py
    ├── test_state.py
    └── test_initialization.py
```

## Key Fixtures (conftest.py)

```python
# tests/conftest.py
import pytest
import pytest_asyncio
from django.conf import settings

pytestmark = pytest.mark.django_db

@pytest.fixture(scope="session")
def django_db_setup():
    settings.DATABASES["default"]["NAME"] = "pkos_test"

@pytest.fixture
def default_user():
    from pkos.database.models import KhojUser
    return KhojUser.objects.create_user(
        username="test",
        email="test@example.com",
        password="testpass"
    )

@pytest.fixture
def api_client(default_user):
    from rest_framework.test import APIClient
    client = APIClient()
    client.force_authenticate(user=default_user)
    return client

@pytest_asyncio.fixture
async def async_client(default_user):
    from httpx import AsyncClient
    from pkos.main import app
    async with AsyncClient(app=app, base_url="http://test") as ac:
        # Set session for auth
        yield ac
```

## Running Tests

```bash
# All tests
uv run pytest

# Parallel (4 workers)
uv run pytest -n 4

# Specific module
uv run pytest tests/test_adapters/

# With coverage
uv run pytest --cov=src/pkos --cov-report=html

# Verbose
uv run pytest -v

# Async tests only
uv run pytest -k "async"
```

## Test Patterns

### Adapter Tests (Sync)
```python
# tests/test_adapters/test_conversation.py
import pytest
from pkos.database.adapters import ConversationAdapters

def test_create_conversation(default_user):
    conv = ConversationAdapters.create_conversation_session(default_user)
    assert conv.user == default_user
    assert conv.agent is not None

def test_get_conversation_by_user(default_user):
    conv = ConversationAdapters.create_conversation_session(default_user)
    fetched = ConversationAdapters.get_conversation_by_user(default_user, str(conv.id))
    assert fetched.id == conv.id
```

### Adapter Tests (Async)
```python
# tests/test_adapters/test_conversation.py
import pytest
from pkos.database.adapters import ConversationAdapters

@pytest.mark.asyncio
async def test_acreate_conversation(default_user):
    conv = await ConversationAdapters.acreate_conversation_session(default_user)
    assert conv.user == default_user

@pytest.mark.asyncio
async def test_aget_conversation_by_user(default_user):
    conv = await ConversationAdapters.acreate_conversation_session(default_user)
    fetched = await ConversationAdapters.aget_conversation_by_user(default_user, str(conv.id))
    assert fetched.id == conv.id
```

### Processor Tests
```python
# tests/test_processors/test_markdown.py
from pkos.processor.content.markdown.markdown_to_entries import MarkdownToEntries
from pkos.database.models import KhojUser

def test_markdown_chunking(default_user):
    processor = MarkdownToEntries()
    files = {"test.md": "# Header\n\nContent here.\n\n## Sub\n\nMore content."}
    added, deleted = processor.process(files, default_user)
    assert added > 0
```

### API Tests (FastAPI)
```python
# tests/test_api/test_api_chat.py
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_chat_history(api_client, default_user):
    # Create conversation via adapter
    from pkos.database.adapters import ConversationAdapters
    conv = ConversationAdapters.create_conversation_session(default_user)
    
    response = api_client.get(f"/api/chat/history?conversation_id={conv.id}")
    assert response.status_code == 200
    assert "response" in response.json()
```

### WebSocket Tests
```python
# tests/test_api/test_websocket.py
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_chat_websocket(default_user):
    from pkos.main import app
    async with AsyncClient(app=app, base_url="http://test") as ac:
        # Set session cookie for auth
        ac.cookies.set("sessionid", "test-session")
        
        async with ac.websocket_connect("/api/chat") as ws:
            await ws.send_json({
                "q": "Hello",
                "stream": True,
                "conversation_id": None
            })
            
            # Receive events
            events = []
            async for msg in ws:
                events.append(msg.json())
                if msg.json().get("type") == "end_response":
                    break
            
            assert any(e["type"] == "message" for e in events)
```

### Search Tests
```python
# tests/test_search/test_vector_search.py
import pytest
import numpy as np

@pytest.mark.asyncio
async def test_semantic_search(default_user):
    from pkos.database.adapters import EntryAdapters
    from pkos.utils.state import embeddings_model
    
    # Index test content
    from pkos.processor.content.plaintext.plaintext_to_entries import PlaintextToEntries
    processor = PlaintextToEntries()
    files = {"test.txt": "Python is a programming language."}
    processor.process(files, default_user)
    
    # Search
    model = list(embeddings_model.values())[0]
    query_vec = model.embed_query("programming")
    results = EntryAdapters.search_with_embeddings(
        "programming", query_vec, default_user, max_results=5
    )
    assert len(results) > 0
    assert "Python" in results[0].compiled
```

## Mocking External Services

### Ollama / OpenAI
```python
# tests/conftest.py
from unittest.mock import AsyncMock, patch

@pytest.fixture(autouse=True)
def mock_llm():
    with patch("pkos.processor.conversation.openai.gpt.openai_send_message_to_model") as mock:
        mock.return_value = AsyncMock(
            text="Test response",
            thought=None,
            usage={"prompt_tokens": 10, "completion_tokens": 20, "cost": 0.001}
        )
        yield mock
```

### Web Search
```python
@pytest.fixture
def mock_web_search():
    with patch("pkos.routers.helpers.search_online") as mock:
        mock.return_value = AsyncMock(return_value={})
        yield mock
```

### Embedding Models
```python
@pytest.fixture(autouse=True)
def mock_embeddings():
    from pkos.utils import state
    from unittest.mock import MagicMock
    
    mock_model = MagicMock()
    mock_model.embed_query.return_value = [0.1] * 384
    mock_model.embed_documents.return_value = [[0.1] * 384]
    
    state.embeddings_model = {"test": mock_model}
    state.cross_encoder_model = {"test": MagicMock()}
    yield
    state.embeddings_model.clear()
    state.cross_encoder_model.clear()
```

## Coverage Goals

| Module | Target |
|--------|--------|
| `database/adapters/` | 90% |
| `processor/content/` | 80% |
| `processor/conversation/` | 70% |
| `routers/helpers.py` | 80% |
| `routers/api_chat.py` | 60% |
| `utils/` | 85% |

## CI Integration (GitHub Actions)

```yaml
# .github/workflows/test.yml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: pgvector/pgvector:pg16
        env:
          POSTGRES_DB: pkos_test
          POSTGRES_PASSWORD: postgres
        ports: [5432:5432]
        options: >-
          --health-cmd="pg_isready -U postgres"
          --health-interval=10s
          --health-timeout=5s
          --health-retries=5
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v3
      - run: uv sync --all-extras
      - run: uv run pytest -n auto --tb=short
```

## Known Testing Challenges

1. **Django + Async** — Mixed sync/async ORM calls require `sync_to_async` and `database_sync_to_async`
2. **Global State** — `utils/state.py` must be reset between tests
3. **Model Loading** — Embedding models download on first run (slow, network-dependent)
4. **Process Locks** — `ProcessLock` table needs cleanup between tests
5. **Scheduler** — APScheduler jobs need to be paused/cleared in fixtures

## Recommended First Tests to Port

1. `ConversationAdapters` CRUD (high value, low complexity)
2. `EntryAdapters` search & filter logic
3. `TextToEntries.split_entries_by_max_tokens()` (pure function)
4. `search_filter/` — WordFilter, DateFilter, FileFilter (pure functions)
5. `helpers.py` — `get_conversation_command`, `defilter_query`, `gather_raw_query_files`