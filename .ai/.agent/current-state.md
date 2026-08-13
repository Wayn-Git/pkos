# PKOS — Current Implementation State

This document provides a precise, honest accounting of what exists in the codebase today. Each item is categorised as **Implemented**, **Partially Implemented**, **Planned (Not Started)**, or **Missing/Broken**.

## ✅ Fully Implemented & Working

### GitHub Pipeline (Complete End-to-End)

| Component | Status | Evidence |
|-----------|--------|----------|
| **Connector** (`backend/connectors/github/client.py`) | ✅ Implemented | `GitHubClient` with repo caching, error hierarchy, all CRUD methods for repos/commits/issues/PRs |
| **Exceptions** (`backend/connectors/github/exceptions.py`) | ✅ Implemented | Clean 5-level hierarchy |
| **Service** (`backend/services/github_service.py`) | ✅ Implemented | 11 methods, all using `ThreadPoolExecutor` for parallelism |
| **Tools** (`backend/tools/github_tools.py`) | ✅ Implemented | 10 LangChain tools, `@lru_cache` singleton, verbose docstrings |
| **Tests** (`tests/test_github.py`) | ✅ Implemented | 13 integration tests across all 3 layers; fixtures in `conftest.py` |
| **Agent Wiring** | ✅ Works | `experiments/agent_playground.py`, `tests/LLM.py` both invoke agent successfully |

### Gmail Pipeline (Complete End-to-End)

| Component | Status | Evidence |
|-----------|--------|----------|
| **Connector** (`backend/connectors/gmail/client.py`) | ✅ Implemented | `GmailClient` with batch API, partial responses, metadata-first, TTL cache, delta sync, async wrappers |
| **Exceptions** (`backend/connectors/gmail/exceptions.py`) | ✅ Implemented | Clean 6-level hierarchy |
| **Service** (`backend/services/gmail_service.py`) | ✅ Implemented | 13 methods (+ async twins), `check_new_emails()` uses delta sync |
| **Tools** (`backend/tools/gmail_tools.py`) | ✅ Implemented | 11 sync + 11 async tools, `@lru_cache` singleton |
| **OAuth Config** | ✅ Works | `config/client_secret.json`, `config/gmail_token.json` present; `config.py` resolves paths |

### Configuration & Infrastructure

| Component | Status | Evidence |
|-----------|--------|----------|
| **Settings** (`backend/config.py`) | ✅ Implemented | `pydantic-settings`, project-root path resolution, `@lru_cache` `get_settings()` |
| **NVIDIA NIM LLM** | ✅ Works | `ChatNVIDIA` in experiments; `langchain-nvidia-ai-endpoints` in deps |
| **LangGraph Agent** | ✅ Works | `create_agent(llm, tools=github+gmail)` in experiments |
| **Dependency Management** | ✅ Works | `pyproject.toml` + `uv.lock`; `uv` for package management |

---

## ⚠️ Partially Implemented

| Area | What's Done | What's Missing |
|------|-------------|----------------|
| **Frontend** | Vite + React 19 + Tailwind scaffold exists | **Zero PKOS UI** — `App.jsx` is default Vite template (counter demo) |
| **FastAPI Server** | Dependencies installed (`fastapi`, `uvicorn`) | `main.py` is **empty**; no routes, no WebSocket, no entrypoint |
| **Test Coverage** | GitHub pipeline fully tested | **No Gmail tests**; no unit tests for service logic in isolation |
| **Error Handling** | Connector exceptions clean | Service/tool layers return empty dicts on error — callers can't distinguish failure modes |

---

## 📋 Planned (Not Started) — Per README Vision

### Data Layer
- [ ] **Django + Django ORM** — models, admin, migrations
- [ ] **PostgreSQL 14+ with pgvector** — vector search schema
- [ ] **Embedded PostgreSQL** (`USE_EMBEDDED_DB=true`) — zero-config deploy
- [ ] **APScheduler + django-apscheduler** — scheduled jobs/automations

### Intelligence Layer
- [ ] **Local embeddings** — `sentence-transformers` + pgvector indexing
- [ ] **Cross-encoder reranking** — precision improvement
- [ ] **Ollama local LLM** — primary inference backend (currently NVIDIA NIM only)
- [ ] **Optional cloud LLMs** — OpenAI, Anthropic, Gemini as fallbacks
- [ ] **Long-term memory** — extraction from conversations

### Ingestion / Connectors (New)
- [ ] **File uploads** — Markdown, Org-mode, PDF, DOCX, plaintext, images
- [ ] **WhatsApp connector** — message import
- [ ] **Calendar connector** — events import
- [ ] **Instagram connector** — posts/reels import
- [ ] **Obsidian vault export** — bidirectional sync

### Agent / Chat Features
- [ ] **WebSocket streaming** — token-by-token responses
- [ ] **Custom personas** — configurable tools/models per agent
- [ ] **Scheduled chat tasks** — recurring agent runs
- [ ] **Grounded citations** — every answer cites sources (documents, web, memory)
- [ ] **Web search fallback** — external info when local knowledge insufficient

### MCP / Protocol
- [ ] **MCP server wrapper** — expose PKOS as MCP server (`mcp`, `fastmcp` in deps)

### Frontend
- [ ] **Chat UI** — streaming message display, citations, tool call visibility
- [ ] **Knowledge browser** — search results, document viewer
- [ ] **Settings / integrations management** — OAuth flows, connector config
- [ ] **Automation dashboard** — scheduled tasks, memory viewer

---

## ❌ Missing / Broken

| Item | Status | Notes |
|------|--------|-------|
| `main.py` entrypoint | **Empty file** | 0 lines — cannot run server |
| Production test suite | **Missing** | Only GitHub integration tests; no CI/CD |
| Gmail test coverage | **Missing** | No `test_gmail.py`; Gmail service/tools untested |
| Error propagation | **Broken** | Services return `{}` on exception; tools return JSON of `{}` — LLM sees empty success |
| Logging | **Missing** | No structured logging; `print()` in tests only |
| Type checking | **Not configured** | No `pyright`, `mypy`, or `ruff` in `pyproject.toml` |
| CI/CD pipeline | **Missing** | No GitHub Actions, GitLab CI, etc. |
| Secrets management | **Manual** | `.env` committed (has real keys!); no `.env.example` |
| Database migrations | **N/A** | No Django/ORM yet |
| API documentation | **Missing** | No OpenAPI/Swagger (no FastAPI routes) |

---

## Inconsistencies with Existing Documentation

1. **README.md claims**: "Core functionality has been implemented, including content indexing, semantic search, chat pipeline, agents, automations, memory, Telegram bot, GitHub and Instagram indexing, and Obsidian export."
   - **Reality**: Only GitHub and Gmail pipelines exist. None of the others are implemented.

2. **README.md tech stack table**: Lists Django, PostgreSQL, pgvector, Ollama, sentence-transformers, CrossEncoder, APScheduler.
   - **Reality**: None of these are in `pyproject.toml` or codebase. Only FastAPI, LangChain, NVIDIA NIM, PyGithub, Gmail API are present.

3. **README.md target users**: Mentions "Obsidian users looking for AI chat features for their vault."
   - **Reality**: No Obsidian integration exists.

4. **architecture.md (in .ai/)**: Accurately reflects current state (marked as planned in roadmap table). This is the **source of truth** for current implementation.

---

## Test Results (Current)

```bash
# Run GitHub integration tests (requires GITHUB_TOKEN in .env)
.venv/bin/python -m pytest tests/test_github.py -v
# Result: 13 tests pass (if token valid and rate limits OK)
```

No other tests exist. Gmail pipeline is untested.