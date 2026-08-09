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

The repository is **early-stage, actively developed**. The working implementation today is the **GitHub knowledge pipeline**:

- ✅ GitHub connector (auth, pagination, error translation)
- ✅ GitHub service (business logic / analytics)
- ✅ LangChain tools (for LLM agents)
- ✅ LLM integration via NVIDIA NIM (`langchain-nvidia-ai-endpoints`)
- ✅ LangGraph `create_agent` wiring (see `tests/LLM.py`)
- ✅ Integration test suite (`pytest`)

The rest of the README vision — Django, PostgreSQL/pgvector, Ollama, indexing, chat pipeline, automations, memory, Telegram bot, Obsidian export — is **planned, not yet implemented**.

---

## 3. Architecture

### 3.1 High-Level Layering

The backend follows a strict **connectors → services → tools** layering. This is the repository's architectural backbone and its reference pattern for future integrations (WhatsApp, Gmail, Instagram, etc.).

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
└───────────────────────────────▲────────────────────────────────────┘
                                │
┌───────────────────────────────┴────────────────────────────────────┐
│                         SERVICE  LAYER                              │
│   backend/services/          PKOS business logic, NO LLM calls      │
│   e.g. github_service.py     composes connector calls, filters,     │
│                              ranks; returns structured dicts        │
└───────────────────────────────▲────────────────────────────────────┘
                                │
┌───────────────────────────────┴────────────────────────────────────┐
│                        CONNECTOR  LAYER                             │
│   backend/connectors/        low-level API adapters                 │
│   e.g. connectors/github/    raw SDK wrappers (PyGithub),           │
│   client.py                  error translation, plain dicts out     │
└───────────────────────────────▲────────────────────────────────────┘
                                │ external APIs (GitHub REST …)
┌───────────────────────────────┴────────────────────────────────────┐
│                       EXTERNAL  SYSTEMS                              │
│   GitHub REST API (via PyGithub) · NVIDIA NIM API · .env secrets    │
└─────────────────────────────────────────────────────────────────────┘
```

**Dependency rule (top-down only):** tools → services → connectors. No layer reaches up. `backend/config.py` (pydantic-settings) is injected where credentials are needed.

### 3.2 Directory Structure

```
pkos/
├── .ai/                          # architecture docs (this file)
├── .env                          # secrets: NVIDIA_API_KEY (NOT committed)
├── main.py                       # empty — future FastAPI entrypoint
├── nvidia_test.py                # scratch test of NVIDIA NIM OpenAI-compatible API
├── pyproject.toml                # uv project manifest, deps, scripts
├── requirements.txt              # flattened dependency list (+ pytest, fastmcp)
├── uv.lock                       # locked dependency versions
├── backend/
│   ├── config.py                 # pydantic-settings Settings + get_settings()
│   ├── doc.md                    # documentation stub for the 3-layer pattern
│   │
│   ├── connectors/               # LAYER 1 — API adapters
│   │   ├── __init__.py
│   │   └── github/
│   │       ├── __init__.py
│   │       ├── client.py         # GitHubClient (PyGithub façade, plain dicts)
│   │       └── exceptions.py     # GitHubConnectorError hierarchy
│   │
│   ├── services/                 # LAYER 2 — business logic
│   │   └── github_service.py     # GitHubService (analytics, summaries, writes)
│   │
│   └── tools/                    # LAYER 3 — LLM tool bindings
│       └── github_tools.py       # 10 LangChain @tool wrappers + get_github_tools()
│
└── tests/
    ├── LLM.py                    # agent smoke test (creates agent, invokes LLM)
    └── test_github.py            # integration tests for all 3 layers
```

### 3.3 The GitHub Pipeline (reference implementation)

The GitHub feature demonstrates every layer end-to-end:

**Layer 1 — `connectors/github/client.py`**
- `GitHubClient` wraps **PyGithub** (`Auth.Token`, paginated lists).
- Converts PyGithub objects to **plain dicts** — no third-party objects leak.
- Translates PyGithub errors into the `exceptions.py` hierarchy: `GitHubAuthenticationError`, `GitHubNotFoundError`, `GitHubRateLimitError`, `GitHubAPIError` (all under `GitHubConnectorError`).
- Zero LangChain / LLM / business-logic imports.

**Layer 2 — `services/github_service.py`**
- `GitHubService` answers *PKOS-level questions* by composing connector calls: e.g., *"What have I been working on recently?"*
- Performs date-window filtering, ranking by commit count, staleness detection, and output shaping.
- **No LLM calls** — returns structured dicts for any consumer.

**Layer 3 — `tools/github_tools.py`**
- 10 LangChain `@tool` functions, each a thin wrapper over one service method.
- Docstrings are intentionally verbose — the LLM reads them to decide when to call.
- `get_github_tools()` returns the list for `create_agent(llm, tools=...)`.

**Agent wiring — `tests/LLM.py`**
- `ChatNVIDIA` LLM from `langchain-nvidia-ai-endpoints` (NVIDIA NIM, nemotron model, thinking enabled).
- `create_agent(llm, tools=get_github_tools())` (LangGraph) then `agent.invoke(...)`.

### 3.4 Configuration

`backend/config.py` uses **pydantic-settings**:

```python
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    nvidia_api_key: str = "…"
    github_token: str = "…"
```

- Environment variables are auto-loaded from the root `.env`.
- `get_settings()` is `@lru_cache`d so the file is read once per process.
- **Extend `Settings` with new connector tokens (Gmail, Calendar, WhatsApp …) as integrations are added.**

> ⚠️ **Security note:** `backend/config.py` currently contains **hardcoded real API keys as defaults**. These must be moved out to `.env` / environment variables before any commit is made public — the repo currently risks leaking the GitHub PAT and NVIDIA key.

### 3.5 LLM Provider: NVIDIA NIM

- Primary provider is **NVIDIA NIM** via `langchain-nvidia-ai-endpoints` (`ChatNVIDIA`), accessed through the OpenAI-compatible endpoint `https://integrate.api.nvidia.com/v1` (`nvidia_test.py`).
- `nvidia_test.py` demonstrates direct OpenAI-client calls against a NIM model (`poolside/laguna-xs-2.1`).
- `tests/LLM.py` binds the agent to `nvidia/nemotron-3-ultra-550b-a55b` with a large reasoning budget.

### 3.6 Dependencies

| Package | Purpose |
|---|---|
| `fastapi`, `uvicorn` | Future REST/WebSocket API server |
| `langchain`, `langchain-core` | Agent/tool framework |
| `langchain-nvidia-ai-endpoints` | NVIDIA NIM LLM provider |
| `langgraph`, `langgraph-prebuilt` | Agent orchestration (`create_agent`) |
| `mcp`, `fastmcp` | Model Context Protocol — planned MCP wrapper (`backend/_MCPWrapper_FutureUseCase/`) |
| `pydantic-settings` | Configuration management |
| `PyGithub` | GitHub REST API client |
| `httpx`, `python-dotenv` | HTTP client, env loading |
| `pytest` | Test runner |

---

## 4. Planned Architecture (Vision)

The roadmap targets the README's full PKM features, organized by layer:

### 4.1 API & Server Layer
- **FastAPI** (REST) + **WebSocket** streaming for chat responses.
- `main.py` becomes the uvicorn entrypoint.
- Maybe: MCP server wrapper (`backend/_MCPWrapper_FutureUseCase/`) to expose PKOS tools over the Model Context Protocol.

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
- WhatsApp, Gmail, Calendar, GitHub (done), Instagram, file uploads (Markdown/Org/PDF/DOCX/plaintext/images), Obsidian vault export.

### 4.5 Agents
- Custom **personas** with configurable tools and models — agents are behavior-driven by tool selection, not hardcoded logic.

---

## 5. Data Flow Examples

### Query path (today)
```
user prompt
  → LangGraph agent (create_agent)
  → LLM (ChatNVIDIA / NVIDIA NIM) reads tool docstrings
  → calls backend/tools/github_tools.py
  → backend/services/github_service.py (filtering/ranking)
  → backend/connectors/github/client.py (PyGithub)
  → GitHub REST API
  → structured dicts flow back up, JSON-serialized for the LLM
  → agent returns final answer to the user
```

### Write path (today)
```
agent → create_github_issue tool → GitHubService.create_bug_report()
      → GitHubClient.create_issue() → GitHub REST API (POST)
```

---

## 6. Roadmap & Gaps

| Area | Status |
|---|---|
| GitHub connector/service/tools | ✅ implemented + tested |
| NVIDIA NIM LLM wiring | ✅ implemented |
| LangGraph agent wiring | ✅ implemented |
| FastAPI entrypoint (`main.py`) | ⬜ empty — to be written |
| Django + ORM models | ⬜ planned |
| PostgreSQL + pgvector indexing | ⬜ planned |
| Embeddings + reranking | ⬜ planned |
| Ollama local provider | ⬜ planned |
| File ingest (MD/PDF/DOCX/images) | ⬜ planned |
| WhatsApp/Gmail/Calendar/Instagram connectors | ⬜ planned |
| Automations / scheduler / memory | ⬜ planned |
| WebSocket chat streaming | ⬜ planned |
| Frontend | ⬜ not started |
| MCP server wrapper | ⬜ stubbed (`_MCPWrapper_FutureUseCase/`) |

### Immediate hardening items
1. Remove hardcoded API keys from `backend/config.py` (use `.env` only).
2. Delete the stray `backend/connectors /github/` directory (note the space) containing a junk `github_connector.py` stub.
3. Fill in `backend/doc.md` (the layer-pattern documentation stub).
4. Add `backend/` TOML module packaging (`pskos` script in `pyproject.toml` points to a missing module).