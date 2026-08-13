# PKOS — Integrations & Dependencies

This document catalogues all external services, APIs, libraries, and dependencies currently integrated or planned, with their exact role in the system.

---

## Currently Integrated (Working)

### 1. GitHub REST API (via PyGithub)

| Aspect | Details |
|--------|---------|
| **Package** | `PyGithub>=2.6.0` |
| **Auth** | Personal Access Token (classic or fine-grained) via `GITHUB_TOKEN` env var |
| **Wrapper** | `backend/connectors/github/client.py` → `GitHubClient` |
| **Capabilities** | User profile, repo list/get/readme/languages, commits, issues (list/create), PRs (list/get/files) |
| **Rate Limits** | 5000 req/hr (authenticated); client respects `per_page` pagination; no automatic retry/backoff |
| **Error Handling** | Translated to `GitHubConnectorError` hierarchy (auth, not-found, rate-limit, generic) |
| **Optimisations** | **Repo caching** — multiple methods on same repo share single `GET /repos/{owner}/{repo}` |
| **Config** | `backend/config.py` → `Settings.github_token` |

### 2. Gmail API (via google-api-python-client)

| Aspect | Details |
|--------|---------|
| **Packages** | `google-api-python-client>=2.198.0`, `google-auth>=2.56.3`, `google-auth-oauthlib>=1.4.0` |
| **Auth** | OAuth 2.0 (installed app flow) — `credentials.json` + persisted `token.json` |
| **Scopes** | `https://www.googleapis.com/auth/gmail.modify` (read, send, labels; no permanent delete) |
| **Wrapper** | `backend/connectors/gmail/client.py` → `GmailClient` |
| **Capabilities** | Profile, search, messages (metadata/full), threads, labels, send, drafts, attachments (metadata), history/delta sync |
| **Rate Limits** | Gmail API quota (default 250 quota units/sec/user); client uses batch API to minimise calls |
| **Error Handling** | Translated to `GmailConnectorError` hierarchy (auth, authz, not-found, rate-limit, generic) |
| **Optimisations** (see `client.py` docstring): |
| &nbsp;&nbsp;• Partial responses (`fields` parameter) — 40-80% payload reduction |
| &nbsp;&nbsp;• `metadataHeaders` filter — only 5 headers (Subject, From, To, Cc, Date) |
| &nbsp;&nbsp;• Batch API — `search_messages`, `list_drafts` in 1 HTTP request |
| &nbsp;&nbsp;• Two-tier retrieval — metadata for listings, full for `get_message` |
| &nbsp;&nbsp;• In-memory TTL cache (`_TTLCache`) — per-message 10min, search 1min, profile 5min, labels 5min, thread 10min |
| &nbsp;&nbsp;• `cache_discovery=False` — ~100ms cold-start saving |
| &nbsp;&nbsp;• Gzip — `httplib2` sends `Accept-Encoding: gzip, deflate` by default |
| &nbsp;&nbsp;• `historyId` delta sync — `get_history()` / `check_new_emails()` for fast polling |
| &nbsp;&nbsp;• Async wrappers — all public methods have `a`-prefixed async variants via `asyncio.to_thread()` |
| **Config** | `backend/config.py` → `Settings.gmail_credentials_file`, `Settings.gmail_token_file` (paths resolved to project root) |

### 3. NVIDIA NIM (LLM Provider)

| Aspect | Details |
|--------|---------|
| **Package** | `langchain-nvidia-ai-endpoints>=1.4.3` |
| **Model** | `nvidia/nemotron-3-ultra-550b-a55b` (OpenAI-compatible) |
| **Endpoint** | `https://integrate.api.nvidia.com/v1` |
| **Auth** | `NVIDIA_API_KEY` env var |
| **LangChain Class** | `ChatNVIDIA` (from `langchain_nvidia_ai_endpoints`) |
| **Used In** | `experiments/agent_playground.py`, `experiments/nvidia_test.py`, `tests/LLM.py` |
| **Parameters** | `temperature=1`, `top_p=0.95`, `max_tokens=16384`, `reasoning_budget=16384`, `enable_thinking=True` |
| **Alternative** | `ChatGoogleGenerativeAI` (Gemini) — also wired in `agent_playground.py` via `LLM_PROVIDER` env |

### 4. LangChain / LangGraph (Agent Framework)

| Package | Version | Purpose |
|---------|---------|---------|
| `langchain` | `>=1.3.14` | Core abstractions (tools, agents, chains) |
| `langchain-core` | `>=1.5.3` | Base interfaces |
| `langgraph` | `>=1.2.10` | Agent orchestration (`create_agent`) |
| `langgraph-prebuilt` | `>=1.1.0` | Prebuilt agent components |

**Agent Creation**: `langchain.agents.create_agent(llm, tools)` — binds LLM + tools into a runnable agent.

### 5. Configuration & HTTP

| Package | Version | Purpose |
|---------|---------|---------|
| `pydantic-settings` | `>=2.14.2` | Settings management with `.env` loading |
| `python-dotenv` | `>=1.2.2` | `.env` file parsing (used by pydantic-settings) |
| `httpx` | `>=0.28.1` | Async HTTP client (for future FastAPI/web search) |
| `fastapi` | `>=0.138.0` | REST/WebSocket framework (not yet used) |
| `uvicorn` | `>=0.41.0` | ASGI server (not yet used) |

---

## Declared but Not Yet Used (In Dependencies)

| Package | Version | Intended Use |
|---------|---------|--------------|
| `mcp` | `>=1.26.0` | Model Context Protocol — future MCP server wrapper |
| `fastmcp` | (in requirements.txt) | FastMCP server implementation |
| `langchain-google-genai` | `>=4.3.2` | Gemini LLM integration (wired in experiments only) |

---

## Planned Integrations (Per Architecture Vision)

### Data Layer
| Integration | Package(s) | Purpose |
|-------------|------------|---------|
| **Django + Django ORM** | `django`, `django-orm` | Models, admin, migrations |
| **PostgreSQL 14+** | `psycopg2`, `asyncpg` | Primary database |
| **pgvector** | `pgvector` (Python) / SQL extension | Vector similarity search |
| **APScheduler** | `apscheduler`, `django-apscheduler` | Scheduled jobs (automations, recurring tasks) |

### Intelligence Layer
| Integration | Package(s) | Purpose |
|-------------|------------|---------|
| **sentence-transformers** | `sentence-transformers` | Local embedding models (e.g., `all-MiniLM-L6-v2`, `bge-base-en`) |
| **CrossEncoder** | (part of sentence-transformers) | Reranking for precision |
| **Ollama** | `ollama-python` or HTTP client | Local LLM inference (primary backend) |
| **OpenAI / Anthropic / Gemini** | `openai`, `anthropic`, `google-generativeai` | Optional cloud LLM fallbacks |

### File Ingestion
| Integration | Package(s) | Purpose |
|-------------|------------|---------|
| **Markdown/Org** | `markdown`, `orgparse` | Parsing |
| **PDF** | `pypdf`, `pdfplumber`, `pymupdf` | Text extraction |
| **DOCX** | `python-docx` | Text extraction |
| **Images** | `pillow`, `pytesseract` / `easyocr` | OCR |

### Additional Connectors
| Integration | Auth Method | Notes |
|-------------|-------------|-------|
| **WhatsApp** | WhatsApp Business API / local export | Message import |
| **Calendar** | Google Calendar API (OAuth) | Events import |
| **Instagram** | Instagram Graph API (OAuth) | Posts/reels import |

---

## Credential Management

### Current (`.env` at project root)

```bash
# LLM Providers
NVIDIA_API_KEY=nvapi-...
GEMINI_API_KEY=...        # Also reads GEMENI_API_KEY, GOOGLE_API_KEY

# GitHub
GITHUB_TOKEN=ghp_...

# Gmail
GMAIL_CREDENTIALS_FILE=config/client_secret.json
GMAIL_TOKEN_FILE=config/gmail_token.json
```

### How Credentials Flow

```
.env → backend/config.py (Settings, @lru_cache get_settings())
       → connectors/github/client.py (GitHubClient(token))
       → connectors/gmail/client.py (GmailClient(credentials_file, token_file))
```

**Path Resolution**: `config.py` resolves relative paths (`config/client_secret.json`) against **project root** (`_PROJECT_ROOT = Path(__file__).resolve().parent.parent`), so scripts work from any CWD.

### Security Issues (Current)
- `.env` **is committed** with real API keys (see git history)
- No `.env.example` template
- No secret scanning in CI
- Gmail OAuth tokens stored in `config/` (gitignored, but local only)

---

## Version Compatibility Matrix

| Component | Version Constraint | Notes |
|-----------|-------------------|-------|
| Python | `>=3.10, <3.13` | Per `pyproject.toml` |
| PyGithub | `>=2.6.0` | GitHub API v3 |
| google-api-python-client | `>=2.198.0` | Gmail API v1 |
| langchain | `>=1.3.14` | Breaking changes in 1.0+ |
| langgraph | `>=1.2.10` | Requires langchain-core >=1.5 |
| pydantic-settings | `>=2.14.2` | Pydantic v2 |

---

## Adding a New Connector (Reference Pattern)

To add a new integration (e.g., WhatsApp), follow the established 3-layer pattern:

1. **Create connector package**: `backend/connectors/whatsapp/`
   - `client.py` — `WhatsAppClient` wrapping SDK/API, returning plain dicts, custom exceptions
   - `exceptions.py` — `WhatsAppConnectorError` hierarchy
   - `__init__.py` — export `WhatsAppClient`, exceptions

2. **Add credentials to config**: `backend/config.py` → `Settings` class
   - Add `whatsapp_token: str = ""` (or OAuth fields)
   - Add path resolution if needed

3. **Create service**: `backend/services/whatsapp_service.py` — `WhatsAppService` composing client calls, business logic, parallelism

4. **Create tools**: `backend/tools/whatsapp_tools.py` — `@tool` wrappers, `@lru_cache` singleton, `get_whatsapp_tools()`

5. **Wire in agent**: Import in `experiments/agent_playground.py` / future FastAPI routes

6. **Add tests**: `tests/test_whatsapp.py` with fixtures in `conftest.py`