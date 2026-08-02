# Important Files Reference

## Entry Points

### `src/pkos/main.py`
**Purpose:** Main entry point — initializes Django, runs migrations, collects static files, creates FastAPI app, mounts Django admin, starts uvicorn server.

**Important because:**
- Bootstraps entire application
- Runs Django migrations on every startup
- Initializes background scheduler (APScheduler)
- Sets up process locks for leader election
- Handles both direct run and gunicorn deployment

### `src/pkos/configure.py`
**Purpose:** Application wiring — routes, middleware, server initialization, scheduled jobs.

**Important because:**
- Includes all FastAPI routers (`configure_routes`)
- Configures middleware stack (auth, sessions, HTTPS redirect, connection cleanup)
- Initializes embedding models, cross-encoders, default agent (`initialize_server`)
- Defines all scheduled jobs (content reindex, telemetry, cleanup, scheduler wakeup)
- Sets up Telegram bot polling

### `src/pkos/app/settings.py`
**Purpose:** Django settings — database, installed apps, middleware, static files, security.

**Important because:**
- Configures PostgreSQL (or embedded pgserver)
- Defines `INSTALLED_APPS` (auth, contenttypes, database, admin, unfold, apscheduler)
- Sets up session/CSRF cookies for subdomain support
- Configures `django-unfold` admin theme

## Database Layer

### `src/pkos/database/models/__init__.py`
**Purpose:** All Django ORM models (700+ lines).

**Key Models:**
- `KhojUser` — Custom user model (email, phone, verification)
- `ChatModel` — LLM configurations (OpenAI, Anthropic, Google, Ollama)
- `Agent` — Personas with tools, chat model, privacy level
- `Conversation` — Chat sessions with JSON message log
- `Entry` — Document chunks with pgvector embeddings
- `FileObject` — Full raw text of indexed files
- `SearchModelConfig` — Embedding model configuration (bi-encoder, cross-encoder)
- `UserMemory` — Long-term extracted facts
- `ServerChatSettings` — Server-wide model slots (default, advanced, think-free-fast, etc.)
- `ProcessLock` — Distributed locking for background jobs
- `WebScraper` — Web search/scraping service configs
- `PublicConversation` — Shareable conversation links

### `src/pkos/database/adapters/__init__.py`
**Purpose:** Data access layer — all database operations (sync + async).

**Key Adapter Classes:**
- `ConversationAdapters` — CRUD for conversations, chat model resolution, memory checks
- `AgentAdapters` — Agent CRUD, default agent, chat model resolution per agent
- `EntryAdapters` — Semantic search, filtering, embedding updates, file management
- `FileObjectAdapters` — Full-text file storage/retrieval
- `UserMemoryAdapters` — Memory save/search/delete
- `AutomationAdapters` — Scheduled job metadata
- `ProcessLockAdapters` — Distributed locking primitives

**Patterns:**
- `@require_valid_user` / `@arequire_valid_user` decorators enforce user argument
- Sync methods for Django commands/background jobs
- Async methods (`a*`) for FastAPI handlers
- `run_with_lock` for critical sections

### `src/pkos/database/migrations/`
**Purpose:** 101 Django migrations tracking schema evolution.

**Notable migrations:**
- `0001_khojuser.py` — Initial user model
- `0003_vector_extension.py` — pgvector extension
- `0007_add_conversation.py` — Conversation model
- `0017_searchmodel.py` / `0018_searchmodelconfig_*` — Embedding config models
- `0031_agent_conversation_agent.py` — Agent + conversation link
- `0045_fileobject.py` — FileObject model
- `0076_rename_openaiprocessorconversationconfig_aimodelapi_and_more.py` — Major refactor
- `0096_mcpserver.py` — MCP server config (unused in PKOS)
- `0099_usermemory.py` — Long-term memory
- `0100_remove_excised_features.py` — Cleanup from Khoj extraction

## API Routers

### `src/pkos/routers/api.py`
**Purpose:** Core API endpoints — search, settings, health, user info.

**Endpoints:**
- `GET /api/search` — Semantic/keyword search
- `GET /api/update` — Trigger content reindex
- `GET /api/settings` — User configuration
- `PATCH /api/user/name` — Update display name
- `PATCH /api/user/memory` — Toggle memory
- `GET /api/health` — Health check
- `GET /api/v1/user` — User info + version
- `DELETE /api/self` — Delete account

### `src/pkos/routers/api_chat.py`
**Purpose:** Chat pipeline — WebSocket streaming, conversation management, export.

**Key Endpoints:**
- `WebSocket /api/chat` — Streaming chat (main endpoint)
- `GET /api/chat/history` — Load conversation
- `POST /api/chat/sessions` — Create new conversation
- `DELETE /api/chat/history` — Clear conversation
- `GET /api/chat/sessions` — List conversations
- `GET /api/chat/export/obsidian` — Export all as zip
- `GET /api/chat/export/obsidian/{id}` — Export single as markdown
- `POST /api/chat/share` — Create public share link
- `POST /api/chat/share/fork` — Fork public to private
- `PATCH /api/chat/title` — Set/generate title

**Internal:**
- `event_generator()` — Core streaming logic with tool selection, context gathering, LLM streaming
- `ConversationCommand` enum: `Notes`, `General`, `Online`, `Webpage`, `Diagram`, `AutomatedTask`

### `src/pkos/routers/api_content.py`
**Purpose:** Content ingestion — files, GitHub, Instagram.

**Endpoints:**
- `PUT/PATCH /api/content` — Upload/index files
- `DELETE /api/content/file` — Delete by filename
- `DELETE /api/content/files` — Bulk delete
- `GET /api/content/files` — List files (paginated)
- `GET /api/content/file` — Get file content
- `DELETE /api/content/type/{type}` — Delete all of type
- `GET/POST/DELETE /api/content/github` — GitHub config
- `GET/POST/DELETE /api/content/instagram` — Instagram config
- `POST /api/content/convert` — Convert uploaded files to text
- `GET /api/content/size` — Indexed data size
- `GET /api/content/types` — Configured content types

### `src/pkos/routers/api_agents.py`
**Purpose:** Agent management — CRUD for personas.

**Endpoints:**
- `GET /api/agents` — List accessible agents
- `GET /api/agents/{slug}` — Get agent details
- `POST /api/agents` — Create agent
- `PATCH /api/agents` — Update agent
- `DELETE /api/agents/{slug}` — Delete agent
- `GET /api/agents/conversation` — Get agent for conversation
- `POST/PATCH /api/agents/hidden` — Hidden agents for conversations

### `src/pkos/routers/api_automation.py`
**Purpose:** Scheduled chat automations.

**Endpoints:**
- `GET /api/automation` — List automations
- `POST /api/automation` — Create automation (cron + query)
- `DELETE /api/automation/{id}` — Delete automation
- `GET /api/automation/{id}/lastrun` — Last execution time

### `src/pkos/routers/api_memories.py`
**Purpose:** Long-term memory management.

**Endpoints:**
- `GET /api/memories` — List memories
- `DELETE /api/memories/{id}` — Delete memory

### `src/pkos/routers/api_model.py`
**Purpose:** Chat model management (admin-facing).

**Endpoints:**
- `GET /api/model` — List models
- `POST /api/model` — Create model (OpenAI/Anthropic/Google/Ollama)
- `PATCH /api/model/{id}` — Update model
- `DELETE /api/model/{id}` — Delete model
- `GET /api/model/default` — Get default model
- `POST /api/model/sync` — Sync models from OpenAI-compatible endpoint

### `src/pkos/routers/telegram_bot.py`
**Purpose:** Telegram bot integration.

**Features:**
- Long-polls Bot API every 3 seconds
- Per-chat conversation history
- Full chat pipeline (documents, online search, memories)
- Allowlist via `PKOS_TELEGRAM_ALLOWED_CHAT_IDS`

### `src/pkos/routers/web_client.py`
**Purpose:** Web UI routes — serves Jinja2 templates for SPA.

**Routes:**
- `/` — Main app (redirects to `/home` if unauthenticated)
- `/home` — Landing page
- `/chat` — Chat interface
- `/search` — Search interface
- `/settings` — Settings page
- `/agents` — Agent management
- `/automations` — Automation config
- `/share/chat/{slug}` — Public conversation view
- `/login` — Login redirect

### `src/pkos/routers/helpers.py`
**Purpose:** Shared router utilities — rate limiters, search execution, chat utilities.

**Key Components:**
- `ApiUserRateLimiter`, `ApiIndexedDataLimiter`, `ConversationCommandRateLimiter`
- `execute_search()` — Unified search entry point
- `aget_data_sources_and_output_format()` — LLM tool selection
- `search_documents()` — Document search with inferred queries
- `agenerate_chat_response()` — LLM call with fallback models
- `send_message_to_model_wrapper()` — Multi-provider LLM dispatch
- `extract_questions()` — Query decomposition for search
- `generate_mermaidjs_diagram()` — Diagram generation
- `ai_update_memories()` — Background memory extraction

## Processor Layer

### `src/pkos/processor/content/text_to_entries.py`
**Purpose:** Base class for all content processors — chunking, hashing, embedding updates.

**Key Methods:**
- `split_entries_by_max_tokens()` — RecursiveCharacterTextSplitter
- `update_embeddings()` — Diff current vs DB, generate embeddings, bulk insert
- `mark_entries_for_update()` — Incremental update logic
- `hash_func()` — MD5 for content deduplication

### `src/pkos/processor/content/*/`
**Purpose:** File-type-specific parsers extending `TextToEntries`.

| Module | Handles |
|--------|---------|
| `markdown/markdown_to_entries.py` | `.md`, `.markdown` |
| `org_mode/org_to_entries.py` | `.org` (custom OrgNode parser) |
| `pdf/pdf_to_entries.py` | `.pdf` (pymupdf) |
| `docx/docx_to_entries.py` | `.docx` (python-docx) |
| `plaintext/plaintext_to_entries.py` | `.txt`, `.text` |
| `images/image_to_entries.py` | Images (OCR via rapidocr) |
| `github/github_to_entries.py` | GitHub repos (PAT) |
| `instagram/instagram_to_entries.py` | Instagram posts/reels (yt-dlp) |

### `src/pkos/processor/conversation/`
**Purpose:** LLM provider implementations.

| Module | Provider |
|--------|----------|
| `openai/gpt.py` | OpenAI, Ollama, vLLM, LM Studio |
| `anthropic/anthropic_chat.py` | Anthropic Claude |
| `google/gemini_chat.py` | Google Gemini |
| `prompts.py` | All system prompts (personality, search, diagram, etc.) |
| `utils.py` | Shared: `construct_chat_history`, `send_message_to_model_wrapper`, `ResponseWithThought` |

### `src/pkos/processor/embeddings.py`
**Purpose:** Embedding + cross-encoder model wrappers.

**Classes:**
- `EmbeddingsModel` — Bi-encoder (sentence-transformers, HF Inference, OpenAI)
- `CrossEncoderModel` — Reranker (local or HF Inference)

## Utilities

### `src/pkos/utils/state.py`
**Purpose:** Global runtime state (singleton pattern).

**Contents:**
- `embeddings_model: Dict[str, EmbeddingsModel]`
- `cross_encoder_model: Dict[str, CrossEncoderModel]`
- `query_cache: Dict[UUID, LRU]` — Per-user search cache
- `telemetry: List[dict]` — Batched telemetry uploads
- `telemetry_disabled: bool`
- `schedule_leader_process_lock: ProcessLock`
- `scheduler: BackgroundScheduler`
- `pkos_version: str`
- `anonymous_mode: bool`
- `openai_client: OpenAI` — For default provider

### `src/pkos/utils/initialization.py`
**Purpose:** First-boot seeding — creates admin user, default user, seeds Ollama provider.

**Logic:**
1. Create admin user from `PKOS_ADMIN_EMAIL`/`PKOS_ADMIN_PASSWORD`
2. Create default user (`default@example.com`)
3. If no cloud API keys → create Ollama provider + model
4. If OpenAI-compatible endpoint → sync available models
5. Set default chat model from `PKOS_DEFAULT_CHAT_MODEL` or first available

### `src/pkos/utils/helpers.py`
**Purpose:** Common utilities.

**Key Functions:**
- `clean_text_for_db()` — Remove null bytes, truncate
- `clean_object_for_db()` — Recursive JSON cleaning
- `get_file_type()` — Magika + extension detection
- `ConversationCommand` enum — Tool definitions
- `timer()` — Context manager for timed logging
- `batcher()` — Chunk iterable for bulk operations
- `is_web_search_enabled()` — Check if any web scraper configured

### `src/pkos/utils/rawconfig.py`
**Purpose:** Pydantic models for API contracts and config.

**Models:** `ChatRequestBody`, `SearchResponse`, `FileData`, `GithubContentConfig`, `InstagramContentConfig`, `LocationData`, `Entry`, `Context`, `ChatMessageModel`, etc.

## Configuration

### `.env.example`
**Purpose:** Template for all environment variables.

### `pyproject.toml`
**Purpose:** Package metadata, dependencies, build config, tool config (ruff, mypy, hatch).

**Scripts:**
- `pkos = "pkos.main:run"` — Console entry point

**Optional dependencies:**
- `prod` — gunicorn
- `local` — pgserver (embedded Postgres)
- `dev` — pytest, ruff, mypy, pre-commit

### `pytest.ini`
**Purpose:** Pytest configuration for Django.

```ini
[pytest]
DJANGO_SETTINGS_MODULE = pkos.app.settings
asyncio_mode = auto
testpaths = tests
```

## Documentation

### `docs/setup.md`
**Purpose:** Installation and configuration guide.

### `docs/migration-report.md`
**Purpose:** Details of Khoj → PKOS extraction (what removed, added, verified).

### `docs/dependency-tree.md`
**Purpose:** Generated dependency graph.