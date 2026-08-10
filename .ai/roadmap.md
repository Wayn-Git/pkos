# PKOS — Roadmap & Next Steps

Based strictly on the current implementation and project direction (README vision + architecture.md), this document outlines the logical next steps and unfinished work, prioritised by dependency order.

---

## Phase 0: Foundation & Hygiene (Immediate — Week 1)

*These unblock everything else and fix current risks.*

| Task | Description | Effort | Dependencies |
|------|-------------|--------|--------------|
| **0.1 Secure credentials** | Move `.env` to `.gitignore`; create `.env.example` template; rotate exposed keys (NVIDIA, GitHub, Gemini) | 30 min | — |
| **0.2 Add lint/typecheck** | Add `ruff`, `mypy`/`pyright` to `pyproject.toml`; configure pre-commit hooks | 1 hr | — |
| **0.3 Fix `main.py`** | Implement minimal FastAPI app with `/health` and tool-proxy endpoints | 2 hrs | FastAPI, uvicorn deps installed |
| **0.4 Add Gmail tests** | Create `tests/test_gmail.py` mirroring `test_github.py`; add fixtures to `conftest.py` | 2 hrs | Gmail OAuth configured |
| **0.5 Move `tests/LLM.py`** | Move to `experiments/llm_agent_test.py`; it's not a test | 10 min | — |

**Deliverable**: Clean repo, runnable server skeleton, test coverage for both pipelines.

---

## Phase 1: Core Server & API (Week 2–3)

*Build the FastAPI REST layer that exposes the existing tool/service logic.*

| Task | Description | Effort | Dependencies |
|------|-------------|--------|--------------|
| **1.1 FastAPI app structure** | `main.py` → `FastAPI()` with lifespan, CORS, exception handlers, router includes | 2 hrs | Phase 0.3 |
| **1.2 Tool proxy endpoints** | `POST /api/tools/{tool_name}` → invokes LangChain tool, returns JSON; auth via API key header | 4 hrs | Phase 1.1 |
| **1.3 GitHub REST endpoints** | `GET /api/github/repos`, `GET /api/github/repos/{owner}/{name}`, `GET /api/github/activity`, `POST /api/github/issues` | 4 hrs | Phase 1.2 |
| **1.4 Gmail REST endpoints** | `GET /api/gmail/messages`, `POST /api/gmail/search`, `GET /api/gmail/threads/{id}`, `POST /api/gmail/drafts`, `POST /api/gmail/send` | 4 hrs | Phase 1.2 |
| **1.5 WebSocket chat endpoint** | `WS /ws/chat` — streaming agent responses (token-by-token); integrates with LangGraph streaming | 6 hrs | Phase 1.1, LangGraph |
| **1.6 OpenAPI docs** | Auto-generated at `/docs`; add examples for each endpoint | 1 hr | Phase 1.1 |

**Deliverable**: Full REST + WS API exposing all current GitHub/Gmail capabilities; Swagger UI at `/docs`.

---

## Phase 2: Data Layer & Vector Search (Week 3–5)

*Implement the persistence and semantic search foundation from the README vision.*

| Task | Description | Effort | Dependencies |
|------|-------------|--------|--------------|
| **2.1 Django project setup** | `django-admin startproject pkos_django`; configure settings, PostgreSQL, pgvector extension | 4 hrs | PostgreSQL 14+ running |
| **2.2 Core models** | `Document`, `Chunk`, `Embedding`, `Source`, `SyncLog`, `Memory`, `Automation`, `Persona` | 6 hrs | Phase 2.1 |
| **2.3 pgvector integration** | Enable `vector` extension; `VectorField` for embeddings; HNSW index configuration | 3 hrs | Phase 2.2 |
| **2.4 Embedding pipeline** | `sentence-transformers` local model (e.g., `bge-base-en-v1.5`); batch embedding job; store in `Chunk.embedding` | 6 hrs | Phase 2.3, `sentence-transformers` dep |
| **2.5 Cross-encoder reranker** | `CrossEncoder` (e.g., `cross-encoder/ms-marco-MiniLM-L-6-v2`); rerank top-20 from vector search | 3 hrs | Phase 2.4 |
| **2.6 Ingestion workers** | Celery + Redis or APScheduler jobs: `sync_github`, `sync_gmail`, `embed_chunks` | 6 hrs | Phase 2.2, Phase 1.3/1.4 |
| **2.7 Unified search endpoint** | `POST /api/search` → vector search + rerank → return cited chunks with source metadata | 4 hrs | Phase 2.5 |

**Deliverable**: Persistent knowledge base with semantic search API; GitHub/Gmail content indexed and searchable.

---

## Phase 3: Intelligence & Chat (Week 5–7)

*Grounded chat with citations, local LLM support, memory, personas.*

| Task | Description | Effort | Dependencies |
|------|-------------|--------|--------------|
| **3.1 Ollama integration** | `ollama-python` client; model pull/management; fallback chain: Ollama → NVIDIA NIM → Gemini | 4 hrs | Ollama installed locally |
| **3.2 Chat agent with tools** | LangGraph agent: `search_knowledge` tool (calls `/api/search`), `web_search` tool, `get_memory` tool | 6 hrs | Phase 2.7 |
| **3.3 Streaming responses** | WebSocket token streaming with `on_llm_new_token` callback; cite sources inline | 4 hrs | Phase 1.5, Phase 3.2 |
| **3.4 Long-term memory** | Extract facts/preferences from conversations (periodic LLM call); store in `Memory` model; inject relevant memories in chat context | 6 hrs | Phase 2.2, Phase 3.2 |
| **3.5 Persona system** | `Persona` model: name, system_prompt, tool_subset, model_config; `/api/personas` CRUD; agent loads persona config | 4 hrs | Phase 2.2, Phase 3.2 |
| **3.6 Citation formatting** | Standardised citation format: `[source:chunk_id:score]`; frontend renders as clickable links to source | 2 hrs | Phase 3.3 |

**Deliverable**: Working chat UI with grounded answers, citations, memory, and persona switching.

---

## Phase 4: Additional Connectors (Week 7–10)

*Each follows the established 3-layer pattern (connector/service/tools). Can be parallelised.*

| Connector | Key Capabilities | Est. Effort |
|-----------|------------------|-------------|
| **WhatsApp** | Export parser (Android/iOS), message threading, media handling | 1 week |
| **Calendar** | Google Calendar API (OAuth), events, attendees, recurring rules | 1 week |
| **Instagram** | Graph API, posts/reels/media, captions, hashtags | 1 week |
| **File Upload** | Markdown/Org/PDF/DOCX/txt/images; OCR for images; chunking | 1 week |
| **Obsidian Vault** | Bidirectional sync, frontmatter, wikilinks, canvas files | 1 week |

**Pattern for each**:
1. `backend/connectors/<name>/client.py` + `exceptions.py`
2. `backend/services/<name>_service.py`
3. `backend/tools/<name>_tools.py`
4. Add to `config.py` Settings
5. Tests + agent wiring

---

## Phase 5: Automation & Polish (Week 10–12)

| Task | Description | Effort | Dependencies |
|------|-------------|--------|--------------|
| **5.1 Scheduled automations** | APScheduler + django-apscheduler; `Automation` model (cron, prompt, persona); background worker | 1 week | Phase 2.2, Phase 3.5 |
| **5.2 Frontend chat UI** | React + Tailwind: streaming messages, citations, tool calls, persona selector, settings | 2 weeks | Phase 1.5, Phase 3.3 |
| **5.3 Knowledge browser** | Search results view, document viewer, source drill-down | 1 week | Phase 2.7 |
| **5.4 Settings/Integrations UI** | OAuth flows, token management, sync status, model selection | 1 week | Phase 4 |
| **5.5 MCP server wrapper** | `fastmcp` exposing PKOS tools as MCP server for Claude/other clients | 3 days | `fastmcp` dep, Phase 1.2 |
| **5.6 Export/Backup** | SQLite/JSON dump of all data; restore command | 2 days | Phase 2.2 |

---

## Phase 6: Production Hardening (Ongoing)

| Area | Tasks |
|------|-------|
| **Security** | API key authentication, rate limiting, input validation, secret scanning |
| **Observability** | Structured logging (`structlog`), metrics (Prometheus), tracing (OpenTelemetry) |
| **Testing** | Unit tests (mocked), integration tests (CI), contract tests, load tests |
| **CI/CD** | GitHub Actions: lint, typecheck, test, build, deploy (Docker) |
| **Documentation** | API docs, architecture decision records (ADRs), user guide |
| **Packaging** | Docker image, single-binary (PyInstaller?), Homebrew, Scoop |

---

## Dependency Graph (Critical Path)

```
Phase 0 (Foundation)
    │
    ├─→ Phase 1 (FastAPI Server) ──→ Phase 3 (Chat) ──→ Phase 5 (UI/Automation)
    │
    └─→ Phase 2 (Data Layer + Search) ──→ Phase 3 (Chat)
    │
    └─→ Phase 4 (Connectors) ──────────→ Phase 5 (UI/Settings)
```

**Key insight**: Phase 1 and Phase 2 can run in parallel after Phase 0. Phase 3 needs both. Phase 4 is parallelisable. Phase 5 needs Phase 3 + 4.

---

## Recommended First 3 Sprints

### Sprint 1 (Week 1): "Clean & Runnable"
- [ ] 0.1 Secure credentials (rotate keys!)
- [ ] 0.2 Lint/typecheck (ruff + pyright)
- [ ] 0.3 Minimal FastAPI in `main.py` (`/health`, `/docs`)
- [ ] 0.4 Gmail integration tests
- [ ] 0.5 Reorganise experiments

### Sprint 2 (Week 2): "API Layer"
- [ ] 1.1 FastAPI app structure with routers
- [ ] 1.2 Generic tool proxy endpoint
- [ ] 1.3 GitHub REST endpoints
- [ ] 1.4 Gmail REST endpoints
- [ ] 1.6 OpenAPI documentation

### Sprint 3 (Week 3): "Data Foundation"
- [ ] 2.1 Django + PostgreSQL + pgvector setup
- [ ] 2.2 Core models (Document, Chunk, Source, Embedding)
- [ ] 2.3 pgvector extension + HNSW index
- [ ] 2.4 Embedding pipeline with sentence-transformers

---

## Effort Summary

| Phase | Weeks | Parallelisable |
|-------|-------|----------------|
| 0: Foundation | 1 | No (sequential) |
| 1: Server/API | 2 | Partially (endpoints independent) |
| 2: Data/Search | 3 | No (sequential models → pipeline) |
| 3: Intelligence | 3 | Partially (Ollama + agent parallel) |
| 4: Connectors | 4 | **Yes** (each connector independent) |
| 5: Automation/UI | 3 | Partially (UI + backend parallel) |
| 6: Hardening | Ongoing | — |

**Total to MVP (Phases 0–3)**: ~7–8 weeks for one developer.
**Total to Full Vision (Phases 0–5)**: ~14–16 weeks.