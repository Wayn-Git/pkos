# PKOS Architecture

## High-Level Architecture

PKOS is a **single-user, self-hosted personal knowledge OS** built on Django + FastAPI. It indexes your files (markdown, org-mode, PDF, DOCX, images, GitHub repos, Instagram posts) into a PostgreSQL database with pgvector for semantic search, then lets you chat with your knowledge base using local (Ollama) or cloud LLMs (OpenAI, Anthropic, Gemini).

```
┌─────────────────────────────────────────────────────────────────┐
│                        PKOS Server                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │   FastAPI    │  │    Django    │  │   Background Tasks   │  │
│  │  (API/WebSock)│  │   (Admin/ORM)│  │  (APScheduler)       │  │
│  └──────┬───────┘  └──────┬───────┘  └──────────┬───────────┘  │
│         │                 │                      │              │
│         └─────────────────┼──────────────────────┘              │
│                           ▼                                     │
│              ┌────────────────────────┐                         │
│              │    PostgreSQL + pgvector│                        │
│              │  (Content, Embeddings,  │                         │
│              │   Conversations, Agents)│                         │
│              └────────────────────────┘                         │
└─────────────────────────────────────────────────────────────────┘
                           │
         ┌─────────────────┼─────────────────┐
         ▼                 ▼                 ▼
    ┌─────────┐      ┌────────────┐    ┌──────────┐
    │ Ollama  │      │  OpenAI /  │    │  Web     │
    │ (local) │      │ Anthropic /│    │  Search  │
    │         │      │   Gemini   │    │  (Exa,   │
    └─────────┘      └────────────┘    │ Firecrawl)│
                                       └──────────┘
```

## Folder Structure

```
src/pkos/
├── app/                      # Django project settings & ASGI
│   ├── settings.py           # Django config (DB, middleware, apps)
│   ├── urls.py               # Django admin routes only
│   └── asgi.py               # ASGI application entry
├── database/                 # Django app for all models & adapters
│   ├── models/__init__.py    # All Django models (User, Entry, Agent, etc.)
│   ├── adapters/__init__.py  # Data access layer (sync + async)
│   ├── migrations/           # 101 Django migrations
│   ├── management/commands/  # Custom Django management commands
│   └── admin.py              # Django admin registrations
├── routers/                  # FastAPI routers (API endpoints)
│   ├── api.py                # Core API (search, settings, health)
│   ├── api_chat.py           # Chat endpoints (WebSocket + REST)
│   ├── api_content.py        # Content indexing (files, GitHub, Instagram)
│   ├── api_agents.py         # Agent CRUD
│   ├── api_automation.py     # Scheduled automations
│   ├── api_memories.py       # Long-term memory management
│   ├── api_model.py          # Chat model management
│   ├── telegram_bot.py       # Telegram bot integration
│   ├── web_client.py         # Web UI routes (Jinja2 templates)
│   ├── helpers.py            # Shared utilities for routers
│   └── storage.py            # File upload handling
├── processor/                # Content & conversation processing
│   ├── content/              # File type parsers
│   │   ├── text_to_entries.py    # Base class for text splitters
│   │   ├── markdown/, pdf/, docx/, org_mode/, plaintext/, images/, github/, instagram/
│   ├── conversation/         # LLM providers + prompts
│   │   ├── openai/, anthropic/, google/
│   │   ├── prompts.py              # System prompts
│   │   └── utils.py                # Shared conversation utilities
│   └── embeddings.py         # Embedding + cross-encoder models
├── search_filter/            # Query filter parsers (date, file, word)
├── search_type/              # Search type definitions
├── utils/                    # Shared utilities
│   ├── helpers.py            # Common helpers
│   ├── config.py             # Configuration helpers
│   ├── constants.py          # Constants
│   ├── initialization.py     # First-boot seeding
│   ├── state.py              # Global state (models, cache)
│   └── cli.py                # CLI argument parsing
├── configure.py              # Server initialization, middleware, routes
├── main.py                   # Entry point (uvicorn + Django setup)
└── manage.py                 # Django management script
```

## Data Flow

### Content Indexing
```
User uploads file (PUT /api/content)
        │
        ▼
File type detected (magika + extension)
        │
        ▼
Content processor (MarkdownToEntries, PdfToEntries, etc.)
        │
        ▼
Text split into chunks (RecursiveCharacterTextSplitter)
        │
        ▼
Embeddings generated (sentence-transformers / HF / OpenAI)
        │
        ▼
Stored in PostgreSQL:
  - Entry (chunks + embeddings + metadata)
  - FileObject (full raw text)
  - EntryDates (extracted dates for temporal queries)
```

### Chat Pipeline
```
User sends message (WebSocket /api/chat)
        │
        ▼
Authentication (session → default user)
        │
        ▼
Conversation loaded/created
        │
        ▼
Agent selected (default or custom)
        │
        ▼
Tools inferred by LLM (Notes, Online, Webpage, Diagram)
        │
        ▼
Context gathered:
  - Notes: semantic search (pgvector) + cross-encoder rerank
  - Online: web search (Exa/Firecrawl/Olostep) + page reading
  - Webpage: direct URL fetching
        │
        ▼
LLM call (streaming) with context + personality
        │
        ▼
Response streamed to client
        │
        ▼
Conversation persisted (async, after streaming)
        │
        ▼
Memories extracted/updated (background)
```

## Major Modules

| Module | Responsibility |
|--------|----------------|
| `database.models` | All Django ORM models (User, Entry, Agent, Conversation, ChatModel, SearchModelConfig, etc.) |
| `database.adapters` | Data access layer with sync/async methods, process locks, rate limiting |
| `processor.content` | File parsing + chunking for each supported format |
| `processor.conversation` | LLM provider implementations (OpenAI, Anthropic, Gemini, Ollama) |
| `processor.embeddings` | Embedding model (bi-encoder) + cross-encoder for reranking |
| `routers.api_chat` | Core chat logic: WebSocket streaming, tool selection, context gathering |
| `routers.api_content` | Content ingestion API (files, GitHub, Instagram) |
| `routers.api_agents` | Agent CRUD (personas, tools, chat models) |
| `routers.api_automation` | Scheduled chat automations (cron) |
| `routers.api_memories` | Long-term memory extraction from conversations |
| `routers.telegram_bot` | Telegram bot polling + message handling |
| `configure.py` | Server boot: routes, middleware, schedulers, model initialization |
| `main.py` | Entry point: Django setup, migrations, static files, uvicorn |
| `utils.state` | Global runtime state (embedding models, query cache, telemetry) |

## Dependency Relationships

```
main.py
  ├── configure.py
  │     ├── routers/* (all API routers)
  │     │     ├── database.adapters
  │     │     │     ├── database.models
  │     │     │     └── processor.* (content, conversation, embeddings)
  │     │     └── utils.* (helpers, state, rawconfig)
  │     └── utils.initialization (first-boot seeding)
  └── app.settings (Django config)
```

## Entry Points

1. **CLI**: `pkos` command → `src/pkos/main.py:run()` (uvicorn + Django)
2. **Gunicorn**: `gunicorn pkos.main:app` → `main.py` runs with `should_start_server=False`
3. **Django Management**: `python -m pkos.manage` → standard Django commands

## Initialization Flow

```
main.py:run()
    │
    ├─► django.setup()                     # Initialize Django ORM
    ├─► call_command("migrate")            # Apply 101 migrations
    ├─► call_command("collectstatic")      # Collect static files
    ├─► FastAPI app created
    ├─► CORS middleware added
    ├─► configure_routes(app)              # Include all API routers
    ├─► app.mount("/server", django_app)   # Mount Django admin
    ├─► configure_middleware()             # Auth, sessions, HTTPS redirect
    ├─► initialize_server()                # Load models, start schedulers
    │       ├─► Load embedding models (sentence-transformers)
    │       ├─► Load cross-encoder models
    │       ├─► Create default agent
    │       ├─► Setup Telegram bot (if token set)
    │       └─► Schedule recurring jobs (content index, telemetry, cleanup)
    ├─► initialization()                   # First-boot: create admin, default user, seed Ollama
    └─► uvicorn.run()                      # Start HTTP/WebSocket server
```

## Build/Runtime Process

### Development
```bash
uv sync --all-extras          # Install dependencies
uv run pkos --anonymous-mode --non-interactive --host=127.0.0.1 --port=42110
```

### Production (Gunicorn)
```bash
uv sync --extra prod
gunicorn pkos.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:42110
```

### Database
- **External Postgres**: Standard PostgreSQL 14+ with `pgvector` extension
- **Embedded**: `USE_EMBEDDED_DB=true` uses `pgserver` (bundled Postgres)

### Static Files
- Web client built with Bun (in `src/interface/built/`)
- Served via FastAPI `StaticFiles` at `/static/`
- Django admin uses `unfold` theme

### Background Scheduler (APScheduler + django-apscheduler)
- Runs in-process (BackgroundScheduler)
- Leader election via `ProcessLock` table (only one worker executes jobs)
- Jobs: content reindex (22-25h), telemetry upload (31min), rate limit cleanup (17min), scheduler wakeup (17min)