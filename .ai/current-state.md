# Current State

## Implemented Features

### Core Functionality ✅
- **Single-user authentication** — Session-based, falls back to default user
- **Content indexing** — Markdown, Org-mode, PDF, DOCX, plaintext, images (OCR), GitHub, Instagram
- **Semantic search** — pgvector + sentence-transformers, cross-encoder reranking
- **Keyword search** — Date, file path, word filters (prefix `+`, `-`, `file:"..."`)
- **Chat pipeline** — WebSocket streaming with tool selection (Notes, Online, Webpage, Diagram)
- **Multi-provider LLM support** — OpenAI, Anthropic, Google Gemini, Ollama (OpenAI-compatible)
- **Conversation management** — Create, list, load, delete, title, export (Obsidian markdown)
- **Public sharing** — Share conversations via link, fork to private

### Agents & Automation ✅
- **Custom agents** — Personas with tools, chat model, privacy level, styling
- **Hidden agents** — Per-conversation ephemeral agents
- **Scheduled automations** — Cron-based chat tasks with email notifications
- **Model slots** — Server-wide defaults (chat_default, chat_advanced, think_free_fast, etc.)

### Memory & Learning ✅
- **Long-term memory** — Facts extracted from conversations, searchable across sessions
- **Memory toggle** — Per-user + server-level control (disabled/default-off/default-on)

### Integrations ✅
- **Telegram bot** — Full chat pipeline, per-chat history, allowlist
- **GitHub indexing** — PAT token, configurable repos/branches
- **Instagram indexing** — Post/reel captions + transcripts (yt-dlp)
- **Web search** — Exa, Firecrawl, Olostep, Direct HTTP scraping
- **Obsidian export** — Single conversation or all as zip

### Infrastructure ✅
- **Embedded Postgres** — `USE_EMBEDDED_DB=true` for zero-config deployments
- **Background scheduler** — APScheduler with leader election (ProcessLock)
- **Rate limiting** — Per-endpoint, tier-aware (trial vs subscribed)
- **Process locks** — Distributed locking for content indexing, migrations, scheduler
- **Telemetry** — Opt-in, batched upload (31 min interval)
- **Auto-migrations** — Runs on every startup
- **Static file serving** — FastAPI + Django collectstatic

## Partially Implemented Features

### 🟡 MCP (Model Context Protocol) Server
- **Model exists:** `database_mcpserver` table (migration 0096)
- **No API/router:** No `/api/mcp` endpoints
- **No client:** No stdio/SSE transport implementation
- **Status:** Schema only, likely from upstream extraction artifact

### 🟡 Voice/Speech
- **Removed:** Speech-to-text, text-to-speech (upstream had OpenAI TTS + Whisper)
- **Models exist:** `VoiceModelOption`, `UserVoiceModelConfig` (migrations 0048, 0080)
- **No implementation:** No processors, no API
- **Status:** Schema remnants from Khoj extraction

### 🟡 Image Generation
- **Removed:** DALL-E integration (upstream feature)
- **Models cleaned:** No image generation models in current schema
- **Status:** Fully removed per migration report

### 🟡 Web Client Build
- **Included:** Pre-built SPA in `src/pkos/interface/built/`
- **Source:** `src/interface/web/` (Bun + React) — not in repo
- **Rebuild:** Requires Node/Bun, not part of Python build
- **Status:** Works but can't be rebuilt from this repo alone

## Missing Features (from upstream Khoj)

| Feature | Status | Notes |
|---------|--------|-------|
| Multi-user / Organizations | ❌ Removed | Single-user by design |
| Stripe Billing | ❌ Removed | No payments |
| Notion Integration | ❌ Removed | External SaaS |
| WhatsApp / Twilio | ❌ Removed | External SaaS |
| Google OAuth | ❌ Removed | No auth providers |
| Gmail / Calendar | ❌ Removed | External SaaS |
| Slack Integration | ❌ Removed | External SaaS |
| Operator / Terrarium / E2B | ❌ Removed | Hosted sandbox |
| GitHub Actions Automation | ❌ Removed | CI infra |
| Webhooks / Share Links | ❌ Removed | Cloud-only |
| Agent Flow (DAG) | ❌ Removed | Complex orchestration |
| Email Agents | ❌ Removed | Messaging infra |

## Technical Debt

### High Priority
1. **No test suite** — `tests/` directory empty. Upstream tests not ported. Critical for regressions.
2. **MCP server stub** — Dead code (model + migration) with no implementation. Should remove or implement.
3. **Voice model stubs** — `VoiceModelOption`, `UserVoiceModelConfig` models unused. Clean up.
4. **Hardcoded defaults** — Some model names, prompts scattered. Should centralize in DB config.

### Medium Priority
5. **Connection cleanup hack** — `AsyncCloseConnectionsMiddleware` calls `close_old_connections()` twice (sync + async). Root cause: mixed `sync_to_async` / `run_in_threadpool` usage.
6. **Global state** — `utils/state.py` holds models, cache, scheduler. Hard to test, potential race conditions.
7. **Duplicate search logic** — `execute_search` in `helpers.py` + `text_search.py` + `EntryAdapters.search_with_embeddings`. Consolidate.
8. **Large router files** — `api_chat.py` (1300+ lines), `helpers.py` (1500+ lines). Split into submodules.
9. **Migration 0100 cleanup** — `remove_excised_features` suggests orphaned tables/columns may remain.

### Low Priority
10. **Type ignore comments** — Several `# type: ignore` in adapters due to Django ORM async/sync mismatch.
11. **Telemetry server** — `constants.telemetry_server` points to external endpoint. Should be configurable or removed.
12. **Admin actions** — No custom Django admin actions for bulk operations (reindex, delete user data).

## Known Issues

| Issue | Location | Severity |
|-------|----------|----------|
| WebSocket disconnect handling may leak connections | `api_chat.py:event_generator()` | Medium |
| Query cache (`state.query_cache`) never evicted, grows unbounded | `utils/state.py` | Medium |
| `ProcessLock` max_duration 12h may be too short for large reindex | `configure.py`, `models.py` | Low |
| Cross-encoder reranking not applied to agent-scoped searches | `helpers.py:execute_search()` | Medium |
| Instagram transcripts require `yt-dlp` at runtime (not in deps) | `api_content.py`, `instagram_to_entries.py` | Low |
| OCR (`rapidocr-onnxruntime`) downloads model at runtime | `image_to_entries.py` | Low |
| `DJANGO_ALLOW_ASYNC_UNSAFE=true` set globally | `main.py:123` | Medium (security) |
| No health check endpoint for load balancers | `api.py:/health` only returns user email | Low |

## Areas Needing Refactoring

### 1. Chat Pipeline (`api_chat.py` + `helpers.py`)
- **Problem:** 2000+ lines across two files, mixed concerns (HTTP, business logic, streaming)
- **Target:** Split into `chat/handlers.py`, `chat/streaming.py`, `chat/tools.py`, `chat/memory.py`

### 2. Search Layer
- **Problem:** Three layers (`EntryAdapters.search_with_embeddings`, `text_search.query`, `execute_search`) with overlapping responsibility
- **Target:** Single `SearchService` class with clear interface

### 3. Global State (`utils/state.py`)
- **Problem:** Module-level mutable dicts, no encapsulation
- **Target:** `StateManager` class with dependency injection

### 4. Content Processors
- **Problem:** Each processor duplicates `update_embeddings` logic via inheritance
- **Target:** Composition over inheritance — `ContentIndexer` service

### 5. LLM Provider Abstraction
- **Problem:** `send_message_to_model_wrapper` has provider-specific logic scattered
- **Target:** Unified `LLMClient` interface with provider adapters

## Migration Status from Khoj

| Category | Status |
|----------|--------|
| Core models | ✅ Migrated & cleaned |
| Migrations | ✅ 101 applied cleanly |
| API routes | ✅ All core endpoints |
| Content processors | ✅ All file types |
| Conversation providers | ✅ OpenAI, Anthropic, Google, Ollama |
| Embeddings | ✅ Local + HF + OpenAI |
| Telegram bot | ✅ New in PKOS |
| Instagram loader | ✅ New in PKOS |
| Obsidian export | ✅ New in PKOS |
| Tests | ❌ Not ported |
| Documentation | 🟡 Partial (setup, migration report) |
| Web client source | ❌ Not included (built only) |