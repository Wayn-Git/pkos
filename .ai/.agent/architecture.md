# PKOS — Overview & Architecture

> **PKOS (Personal Knowledge OS)** — a single-user, self-hosted personal knowledge management system that runs entirely on your hardware. No accounts, no cloud dependencies, no subscription fees; it's just you and your data.

---

## 1. Project Overview

PKOS is a "second brain" that lets one person:

1. **Ingest knowledge** — upload Markdown, Org-mode, PDF, DOCX, plaintext, and images; connect WhatsApp, Gmail, Calendar, and GitHub repositories; import Instagram posts and reels.
2. **Search semantically** — vector search over content with pgvector and local embedding models, plus cross-encoder reranking for precision.
3. **Chat with knowledge** — grounded, cited answers from documents, with optional web search for external information.
4. **Run locally by default** — Ollama for local LLM inference; OpenAI, Anthropic, and Gemini are optional enhancements.
5. **Automate and remember** — scheduled chat tasks, long-term memory extraction from conversations, and custom agent personas.

### Design Philosophy

| Principle | Meaning |
|---|---|
| **Single-user simplicity** | No multi-tenancy, no organizations, no billing. One user = one server. |
| **Local-first** | Works fully offline with Ollama. Cloud APIs are optional. |
| **Self-contained** | Optional embedded PostgreSQL (`USE_EMBEDDED_DB=true`) for zero-config deployments. |
| **Extensible agents** | Personas have configurable tools and models, not hardcoded behaviors. |
| **Streaming-first** | WebSocket streaming for a responsive chat experience. |
| **Grounded answers** | Every response cites its sources — documents, web pages, or memories. |
| **Minimal dependencies** | SaaS integrations (Notion, Slack, WhatsApp, Stripe) were removed from the upstream Khoj project. |

### Origin

PKOS is derived from the open-source **Khoj** project. The upstream's SaaS integrations and multi-user features were stripped, and the codebase was restructured around a cleaner layered backend pattern (see §3).

---

## 2. Current Status

The repository is **early-stage, actively developed**. The working implementations today are the **GitHub** and **Gmail** knowledge pipelines:

- ✅ GitHub connector (auth, pagination, error translation, **repo caching**)
- ✅ Gmail connector (OAuth 2.0, **batch API**, **metadata-first search**)
- ✅ GitHub service (business logic / analytics, **parallelised API calls**)
- ✅ Gmail service (business logic, convenience queries)
- ✅ LangChain tools (for LLM agents, **singleton services**)
- ✅ LLM integration via NVIDIA NIM (`langchain-nvidia-ai-endpoints`)
- ✅ LangGraph `create_agent` wiring (see `experiments/agent_playground.py`)
- ✅ Integration test suite (`pytest`)

The rest of the README vision — Django, PostgreSQL/pgvector, Ollama, indexing, chat pipeline, automations, memory, Telegram bot, Obsidian export — is **planned, not yet implemented**.

---

## 3. Architecture

### 3.1 High-Level Layering

The backend follows a strict **connectors → services → tools** layering. This is the repository's architectural backbone and its reference pattern for future integrations (WhatsApp, Calendar, Instagram, etc.).

```
┌────────────────────────────────────────────────────────────────────┐
│                         AGENT / LLM  LAYER                          │
│   LangGraph create_agent(llm, tools) · ChatNVIDIA (NVIDIA NIM)     │
│   Language model decides which tools to call, reads tool docstrings │
└───────────────────────────────▲────────────────────────────────────┘
                                │ tool bindings (LangChain @tool)
┌───────────────────────────────┴────────────────────────────────────┐
│                          TOOLS  LAYER                               │
│   backend/tools/            thin LangChain tool wrappers            │
│   e.g. github_tools.py       each @tool wraps a Service method,     │
│                              verbose docstrings = LLM instructions  │
│   ⚡ @lru_cache singletons — services created once per process      │
└───────────────────────────────▲────────────────────────────────────┘
                                │
┌───────────────────────────────┴────────────────────────────────────┐
│                         SERVICE  LAYER                              │
│   backend/services/          PKOS business logic, NO LLM calls      │
│   e.g. github_service.py     composes connector calls, filters,     │
│                              ranks; returns structured dicts        │
│   ⚡ ThreadPoolExecutor — independent API calls run in parallel     │
└───────────────────────────────▲────────────────────────────────────┘
                                │
┌───────────────────────────────┴────────────────────────────────────┐
│                        CONNECTOR  LAYER                             │
│   backend/connectors/        low-level API adapters                 │
│   e.g. connectors/github/    raw SDK wrappers (PyGithub),           │
│   client.py                  error translation, plain dicts out     │
│   ⚡ Repo caching (GitHub), batch API (Gmail), metadata-first       │
└───────────────────────────────▲────────────────────────────────────┘
                                │ external APIs (GitHub REST, Gmail …)
┌───────────────────────────────┴────────────────────────────────────┐
│                       EXTERNAL  SYSTEMS                              │
│   GitHub REST API (via PyGithub) · Gmail API · NVIDIA NIM · .env    │
└─────────────────────────────────────────────────────────────────────┘
```

**Dependency rule (top-down only):** tools → services → connectors. No layer reaches up. `backend/config.py` (pydantic-settings) is injected where credentials are needed.

### 3.2 Directory Structure

```
pkos/
├── .ai/                          # architecture docs (this file)
├── .env                          # secrets (NOT committed)
├── main.py                       # empty — future FastAPI entrypoint
├── pyproject.toml                # uv project manifest, deps, scripts
├── requirements.txt              # flattened dependency list
├── uv.lock                       # locked dependency versions
│
├── backend/
│   ├── __init__.py               # proper Python package
│   ├── config.py                 # pydantic-settings Settings + get_settings()
│   │                             # resolves paths relative to project root
│   │
│   ├── connectors/               # LAYER 1 — API adapters
│   │   ├── __init__.py
│   │   ├── github/
│   │   │   ├── __init__.py
│   │   │   ├── client.py         # GitHubClient (PyGithub façade, repo caching)
│   │   │   └── exceptions.py     # GitHubConnectorError hierarchy
│   │   └── gmail/
│   │       ├── __init__.py
│   │       ├── client.py         # GmailClient (batch API, metadata-first)
│   │       └── exceptions.py     # GmailConnectorError hierarchy
│   │
│   ├── services/                 # LAYER 2 — business logic
│   │   ├── __init__.py
│   │   ├── github_service.py     # GitHubService (concurrent API calls)
│   │   └── gmail_service.py      # GmailService (convenience queries)
│   │
│   └── tools/                    # LAYER 3 — LLM tool bindings
│       ├── __init__.py
│       ├── github_tools.py       # 10 @tool wrappers + singleton service
│       └── gmail_tools.py        # 10 @tool wrappers + singleton service
│
├── tests/
│   ├── __init__.py               # proper test package
│   ├── conftest.py               # shared pytest fixtures
│   └── test_github.py            # integration tests for GitHub layers
│
├── experiments/                  # experimental / scratch scripts
│   ├── README.md
│   ├── nvidia_test.py            # NVIDIA NIM API scratch test
│   └── agent_playground.py       # interactive agent invocation
│
├── config/                       # credential / OAuth files
│   ├── README.md
│   ├── client_secret.json        # Google OAuth credentials (gitignored)
│   └── gmail_token.json          # Gmail OAuth token (gitignored)
│
└── scripts/                      # utility scripts (future)
```

### 3.3 The GitHub Pipeline (reference implementation)

The GitHub feature demonstrates every layer end-to-end:

**Layer 1 — `connectors/github/client.py`**
- `GitHubClient` wraps **PyGithub** (`Auth.Token`, paginated lists).
- Converts PyGithub objects to **plain dicts** — no third-party objects leak.
- **Caches `get_repo()` calls** — multiple methods called on the same repo share a single API round-trip.
- Translates PyGithub errors into the `exceptions.py` hierarchy: `GitHubAuthenticationError`, `GitHubNotFoundError`, `GitHubRateLimitError`, `GitHubAPIError` (all under `GitHubConnectorError`).
- Zero LangChain / LLM / business-logic imports.

**Layer 2 — `services/github_service.py`**
- `GitHubService` answers *PKOS-level questions* by composing connector calls: e.g., *"What have I been working on recently?"*
- Performs date-window filtering, ranking by commit count, staleness detection, and output shaping.
- **Independent API calls within a method run in parallel** via `ThreadPoolExecutor` (e.g., `get_repository_summary` fires 6 calls concurrently).
- **Cross-repo fan-out** (e.g., `get_recent_activity`, `get_most_active_repositories`) also runs concurrently.
- **No LLM calls** — returns structured dicts for any consumer.

**Layer 3 — `tools/github_tools.py`**
- 10 LangChain `@tool` functions, each a thin wrapper over one service method.
- Docstrings are intentionally verbose — the LLM reads them to decide when to call.
- **`@lru_cache` singleton** — the service and its underlying client are created once per process, not per tool call.
- `get_github_tools()` returns the list for `create_agent(llm, tools=...)`.

### 3.4 The Gmail Pipeline

**Layer 1 — `connectors/gmail/client.py`**
- `GmailClient` wraps the **Google Gmail API** with OAuth 2.0 authentication.
- **Partial responses (`fields` parameter)** — every API call specifies a field mask, reducing JSON payload size by 40-80%. `messages.list()` returns only IDs; metadata gets return only the 5 headers we normalise.
- **`metadataHeaders` filter** — metadata-format requests only include `Subject`, `From`, `To`, `Cc`, `Date`.
- **Batch API** for `search_messages()` and `list_drafts()` — N sequential HTTP calls → 1 batch request.
- **Two-tier retrieval**: search uses `format="metadata"` (headers + snippet only); `get_message()` uses `format="full"` (with body).
- **In-memory TTL cache** (`_TTLCache`) — `get_message()` (10 min), `search_messages()` (1 min), `get_profile()` (5 min), `list_labels()` (5 min), `get_thread()` (10 min). Write operations auto-invalidate relevant cache entries.
- **`cache_discovery=False`** — skips the on-disk discovery document cache (~100 ms cold-start saving).
- **Gzip** — `httplib2` sends `Accept-Encoding: gzip, deflate` by default (no config needed).
- **`historyId` delta sync** — `get_history()` tracks incremental mailbox changes for fast "any new mail?" checks.
- **Async wrappers** — every public method has an `a`-prefixed async variant via `asyncio.to_thread()`.
- **Eliminated redundant re-fetch** in `modify_labels()`.
- Translates Google `HttpError` into the `exceptions.py` hierarchy.

**Layer 2 — `services/gmail_service.py`**
- `GmailService` answers PKOS-level queries: recent emails, emails by sender/topic.
- **`check_new_emails()`** — uses `historyId` delta sync for fast repeated polling.
- Composes Gmail query syntax with date filtering.
- **Async twins** for every public method (`aget_recent_emails`, `asearch_emails`, etc.).
- `clear_cache()` for manual cache invalidation.
- No LLM calls.

**Layer 3 — `tools/gmail_tools.py`**
- 11 sync LangChain `@tool` functions + 11 async variants.
- Includes `check_new_emails` (historyId delta sync tool).
- `get_gmail_tools()` (sync) and `get_gmail_tools_async()` (async) for agent binding.
- **`@lru_cache` singleton** — Gmail OAuth service built once per process.

### 3.5 Configuration

`backend/config.py` uses **pydantic-settings** with **project-root path resolution**:

```python
_PROJECT_ROOT = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_PROJECT_ROOT / ".env"),
        ...
    )
    nvidia_api_key: str = ""
    github_token: str = ""
    gmail_credentials_file: str = "config/client_secret.json"
    gmail_token_file: str = "config/gmail_token.json"

    @model_validator(mode="after")
    def _resolve_paths(self) -> "Settings":
        # Resolves relative paths against _PROJECT_ROOT
        ...
```

- Relative credential paths are resolved against the **project root**, not CWD — scripts work from any directory.
- `get_settings()` is `@lru_cache`d so the `.env` is read once per process.
- **Extend `Settings` with new connector tokens as integrations are added.**

### 3.6 LLM Provider: NVIDIA NIM

- Primary provider is **NVIDIA NIM** via `langchain-nvidia-ai-endpoints` (`ChatNVIDIA`), accessed through the OpenAI-compatible endpoint `https://integrate.api.nvidia.com/v1`.
- `experiments/nvidia_test.py` demonstrates direct OpenAI-client calls against a NIM model.
- `experiments/agent_playground.py` binds the agent to a NIM model with both GitHub and Gmail tools.

### 3.7 Performance Design

| Optimisation | Where | Impact |
|---|---|---|
| **Partial responses (`fields`)** | Gmail — every API call | 40-80% payload reduction per call |
| **`metadataHeaders` filter** | Gmail `search_messages` batch | Only 5 headers returned, not 20+ |
| **Batch API** | Gmail `search_messages`, `list_drafts` | N+1 HTTP calls → 1 batch call |
| **Metadata-first** | Gmail search results | No body download for listings; full body on demand |
| **In-memory TTL cache** | Gmail `_TTLCache` on all read methods | Zero network cost for repeated queries |
| **`cache_discovery=False`** | Gmail `build()` | ~100 ms cold-start saving |
| **historyId delta sync** | Gmail `get_history()` / `check_new_emails()` | Only fetch changes, not full mailbox |
| **Async wrappers** | Gmail — all public methods | Non-blocking I/O for async callers |
| **Concurrent fan-out** | GitHub service methods | 5 serial calls → 1 wall-clock round-trip |
| **Repo caching** | GitHub connector | Repeated `get_repo()` calls share a single API call |
| **Singleton services** | Tool layer (`@lru_cache`) | Service/client created once per process |
| **No redundant re-fetch** | Gmail `modify_labels` | Eliminated extra GET after PATCH |

### 3.8 Dependencies

| Package | Purpose |
|---|---|
| `fastapi`, `uvicorn` | Future REST/WebSocket API server |
| `langchain`, `langchain-core` | Agent/tool framework |
| `langchain-nvidia-ai-endpoints` | NVIDIA NIM LLM provider |
| `langgraph`, `langgraph-prebuilt` | Agent orchestration (`create_agent`) |
| `mcp`, `fastmcp` | Model Context Protocol — planned MCP wrapper |
| `pydantic-settings` | Configuration management |
| `PyGithub` | GitHub REST API client |
| `google-api-python-client`, `google-auth`, `google-auth-oauthlib` | Gmail API + OAuth 2.0 |
| `httpx`, `python-dotenv` | HTTP client, env loading |
| `pytest` | Test runner |

---

## 4. Planned Architecture (Vision)

The roadmap targets the README's full PKM features, organized by layer:

### 4.1 API & Server Layer
- **FastAPI** (REST) + **WebSocket** streaming for chat responses.
- `main.py` becomes the uvicorn entrypoint.

### 4.2 Data Layer
- **Django + Django ORM** for models and admin.
- **PostgreSQL 14+ with pgvector** for vector search; embedded mode via `USE_EMBEDDED_DB=true`.
- Scheduled jobs via **APScheduler + django-apscheduler** (automations, recurring chat tasks).

### 4.3 Intelligence Layer
- **Local embeddings**: `sentence-transformers` (local models) + pgvector.
- **Reranking**: CrossEncoder from sentence-transformers.
- **LLM**: Ollama local inference by default; OpenAI / Anthropic / Gemini optional.
- **Long-term memory**: extracted from conversations during chat.

### 4.4 Integration Layer (connector pattern)
Each source becomes a `connectors/<source>/` package with the same three-layer pattern:
- WhatsApp, Gmail (done), Calendar, GitHub (done), Instagram, file uploads (Markdown/Org/PDF/DOCX/plaintext/images), Obsidian vault export.

### 4.5 Agents
- Custom **personas** with configurable tools and models — agents are behavior-driven by tool selection, not hardcoded logic.

---

## 5. Data Flow Examples

### Query path (today)
```
user prompt
  → LangGraph agent (create_agent)
  → LLM (ChatNVIDIA / NVIDIA NIM) reads tool docstrings
  → calls backend/tools/github_tools.py or gmail_tools.py
  → @lru_cache singleton service (no re-creation)
  → backend/services/ (concurrent API calls via ThreadPoolExecutor)
  → backend/connectors/ (cached repos, batch Gmail API, metadata-first)
  → GitHub REST API / Gmail API
  → structured dicts flow back up, JSON-serialized for the LLM
  → agent returns final answer to the user
```

### Write path (today)
```
agent → create_github_issue tool → GitHubService.create_bug_report()
      → GitHubClient.create_issue() → GitHub REST API (POST)

agent → send_gmail tool → GmailService.send_email()
      → GmailClient.send_message() → Gmail API (POST)
```

---

## 6. Roadmap & Gaps

| Area | Status |
|---|---|
| GitHub connector/service/tools | ✅ implemented + tested + optimised |
| Gmail connector/service/tools | ✅ implemented + optimised |
| NVIDIA NIM LLM wiring | ✅ implemented |
| LangGraph agent wiring | ✅ implemented |
| Project reorganisation | ✅ clean structure |
| FastAPI entrypoint (`main.py`) | ⬜ empty — to be written |
| Django + ORM models | ⬜ planned |
| PostgreSQL + pgvector indexing | ⬜ planned |
| Embeddings + reranking | ⬜ planned |
| Ollama local provider | ⬜ planned |
| File ingest (MD/PDF/DOCX/images) | ⬜ planned |
| WhatsApp/Calendar/Instagram connectors | ⬜ planned |
| Automations / scheduler / memory | ⬜ planned |
| WebSocket chat streaming | ⬜ planned |
| Frontend | ⬜ not started |
| MCP server wrapper | ⬜ planned |