# PKOS — Development & Testing Guide

This document explains how to run, develop, test, and debug the project. It clearly distinguishes **production code** from **test/experimental code**.

---

## Environment Setup

### Prerequisites
- **Python** 3.10–3.12 (per `pyproject.toml`: `>=3.10, <3.13`)
- **uv** (recommended) or pip for package management
- **Node.js** 18+ (for frontend development)
- **Google Cloud Project** (for Gmail OAuth credentials)
- **GitHub Personal Access Token** (for GitHub API)
- **NVIDIA API Key** (for NIM LLM) or **Google AI Studio Key** (for Gemini)

### Initial Setup

```bash
# Clone and enter
cd pkos

# Create virtual environment and install Python deps (uv recommended)
uv sync
# or: python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt

# Install frontend deps
cd frontend && npm install && cd ..

# Configure credentials (see config/README.md)
# 1. Copy .env.example to .env (create .env.example first!)
# 2. Add your keys:
#    NVIDIA_API_KEY=...
#    GITHUB_TOKEN=ghp_...
#    GEMINI_API_KEY=...  # or GOOGLE_API_KEY
# 3. Place Gmail OAuth credentials:
#    config/client_secret.json  (from Google Cloud Console)
#    # config/gmail_token.json  (auto-generated on first auth)
```

### Credential Files (Not Committed)

| File | Source | Purpose |
|------|--------|---------|
| `.env` | Create manually | All API keys and tokens |
| `config/client_secret.json` | Google Cloud Console → APIs & Services → Credentials → OAuth 2.0 Client ID (Desktop app) | Gmail OAuth client |
| `config/gmail_token.json` | Auto-generated | Gmail OAuth refresh token (created on first run) |

---

## Running the Project

### Current State: No Server Yet

**`main.py` is empty** — there is no FastAPI server to run. The only runnable entrypoints are:

### 1. Interactive Agent Playground (Experiments)

```bash
# From project root
.venv/bin/python experiments/agent_playground.py

# Or with Gemini instead of NVIDIA:
LLM_PROVIDER=gemini .venv/bin/python experiments/agent_playground.py
```

**What it does**: Creates `ChatNVIDIA` (or `ChatGoogleGenerativeAI`), wires GitHub + Gmail tools via `langchain.agents.create_agent`, invokes a sample query.

### 2. NVIDIA NIM Direct Test

```bash
.venv/bin/python experiments/nvidia_test.py
```

**What it does**: Raw `OpenAI` client call to NVIDIA NIM endpoint.

### 3. Frontend Development Server

```bash
cd frontend && npm run dev
# Opens http://localhost:5173 — currently shows Vite/React template (counter demo)
```

### Future: FastAPI Server (Not Implemented)

```bash
# When main.py is implemented:
uv run uvicorn main:app --reload
# or
.venv/bin/uvicorn main:app --reload
```

---

## Testing

### Test Structure

```
tests/
├── __init__.py           # Makes tests a package
├── conftest.py           # Shared pytest fixtures (github_token, github_client, github_service)
├── test_github.py        # GitHub pipeline integration tests (13 tests)
├── LLM.py                # NOT a test — experimental agent invocation script
└── __pycache__/
```

### Running Tests

```bash
# Run all tests (currently only GitHub)
.venv/bin/python -m pytest tests/ -v

# Run specific test file
.venv/bin/python -m pytest tests/test_github.py -v

# Run with output capture disabled (see print statements)
.venv/bin/python -m pytest tests/test_github.py -v -s
```

### Test Requirements

- **`GITHUB_TOKEN`** must be set in `.env` (or environment)
- Tests hit **real GitHub API** — run sparingly to avoid rate limits
- Tests are **integration tests**, not unit tests — they test the full connector→service→tool chain

### Test Fixtures (`conftest.py`)

```python
@pytest.fixture(scope="module")
def github_token() -> str:
    t = get_settings().github_token
    if not t:
        pytest.skip("GITHUB_TOKEN not set — skipping integration tests")
    return t

@pytest.fixture(scope="module")
def github_client(github_token: str) -> GitHubClient:
    return GitHubClient(token=github_token)

@pytest.fixture(scope="module")
def github_service(github_client: GitHubClient) -> GitHubService:
    return GitHubService(client=github_client)
```

### Writing New Tests

1. **Add fixtures to `conftest.py`** for new connectors (e.g., `gmail_client`, `gmail_service`)
2. **Create `test_gmail.py`** mirroring `test_github.py` structure
3. **Use `@pytest.mark.integration`** for real API tests; consider `@pytest.mark.unit` for mocked tests
4. **Mock external APIs** for unit tests — use `unittest.mock.patch` on connector methods

---

## Development Workflow

### Code Organisation

```
backend/
├── config.py                 # Settings (source of truth for config)
├── connectors/               # LAYER 1 — API adapters (no business logic, no LLM)
│   ├── github/
│   └── gmail/
├── services/                 # LAYER 2 — Business logic (no LLM calls, parallelism here)
│   ├── github_service.py
│   └── gmail_service.py
└── tools/                    # LAYER 3 — LangChain @tool wrappers (verbose docstrings)
    ├── github_tools.py
    └── gmail_tools.py
```

### Adding a New Feature (Connector Pattern)

1. **Create connector** in `backend/connectors/<name>/`
   - `client.py` — thin SDK wrapper, plain dicts, custom exceptions, **optimisations** (caching, batch, partial responses)
   - `exceptions.py` — clean hierarchy
   - `__init__.py` — exports

2. **Add config** to `backend/config.py` → `Settings` class

3. **Create service** in `backend/services/<name>_service.py`
   - Compose connector calls
   - Use `ThreadPoolExecutor` for parallel independent calls
   - **No LLM calls** — return structured dicts

4. **Create tools** in `backend/tools/<name>_tools.py`
   - `@tool` wrappers with **verbose docstrings** (LLM reads these)
   - `@lru_cache` singleton for service
   - `get_<name>_tools()` returning list

5. **Wire in agent** (experiments or future FastAPI)

6. **Add tests** in `tests/test_<name>.py` + fixtures in `conftest.py`

### Code Style & Conventions

| Aspect | Convention |
|--------|------------|
| **Imports** | Absolute from `backend.*` (enabled by `tests/__init__.py` + proper package structure) |
| **Type Hints** | Full annotations on public methods; `from __future__ import annotations` |
| **Docstrings** | Google-style for classes/functions; **verbose on `@tool` functions** (LLM instructions) |
| **Error Handling** | Connector: raise custom exceptions; Service/Tools: return `{}` on error (current limitation) |
| **Async** | Gmail: `a`-prefixed async methods via `asyncio.to_thread()`; GitHub: sync only (PyGithub is sync) |
| **Caching** | Connector-level (Gmail `_TTLCache`, GitHub repo cache); Tool-level (`@lru_cache` singleton) |
| **Parallelism** | Service-level: `ThreadPoolExecutor(max_workers=5)` for fan-out |

---

## Debugging

### Common Issues

| Issue | Cause | Fix |
|-------|-------|-----|
| `ModuleNotFoundError: backend` | Running from wrong directory | Run from **project root**; `tests/__init__.py` enables `backend.*` imports |
| `GITHUB_TOKEN not set` | Missing `.env` or key | Check `.env` at project root; `config.py` loads from `_PROJECT_ROOT/.env` |
| Gmail OAuth "redirect_uri_mismatch" | OAuth client config | Google Cloud Console → Credentials → Authorized redirect URIs: add `http://localhost:XXXXX` (random port from `run_local_server(port=0)`) |
| Rate limited (GitHub/Gmail) | Too many test runs | Wait; check `X-RateLimit-Reset` header; use `GITHUB_TOKEN` with higher limits |
| `NVIDIA_API_KEY` invalid | Key expired/wrong | Regenerate at https://integrate.api.nvidia.com/ |

### Debugging Tools

```bash
# Enable HTTP debug logging (Gmail)
export OAUTHLIB_DEBUG=1

# Verbose pytest output
pytest tests/test_github.py -v -s --tb=long

# Inspect settings
.venv/bin/python -c "from backend.config import get_settings; print(get_settings().model_dump())"

# Test GitHub connector directly
.venv/bin/python -c "
from backend.config import get_settings
from backend.connectors.github import GitHubClient
c = GitHubClient(token=get_settings().github_token)
print(c.get_authenticated_user())
"

# Test Gmail connector directly
.venv/bin/python -c "
from backend.config import get_settings
from backend.connectors.gmail import GmailClient
c = GmailClient(credentials_file=get_settings().gmail_credentials_file)
print(c.get_profile())
"
```

### Logging

**No structured logging configured yet**. Current debugging uses:
- `print()` statements in tests
- Exception tracebacks
- Manual `python -c` snippets

**Planned**: Add `structlog` or `logging` config in `config.py`; use `LOG_LEVEL` env var.

---

## Production vs Test/Experimental Code

### Production Code (Committed, Reviewed)

| Path | Status |
|------|--------|
| `backend/config.py` | ✅ Production |
| `backend/connectors/**` | ✅ Production |
| `backend/services/**` | ✅ Production |
| `backend/tools/**` | ✅ Production |
| `pyproject.toml`, `uv.lock` | ✅ Production |
| `requirements.txt` | ✅ Production |
| `.gitignore` | ✅ Production |

### Test Code (Committed, Run in CI)

| Path | Status |
|------|--------|
| `tests/conftest.py` | ✅ Test infrastructure |
| `tests/test_github.py` | ✅ Integration tests |
| `tests/__init__.py` | ✅ Package marker |

### Experimental Code (NOT Production, Not Tested, May Break)

| Path | Purpose |
|------|---------|
| `experiments/agent_playground.py` | Interactive agent testing |
| `experiments/nvidia_test.py` | NVIDIA API scratch test |
| `tests/LLM.py` | **Misplaced** — should be in `experiments/`; agent invocation script |
| `main.py` | **Empty placeholder** — not functional |
| `frontend/src/App.jsx` | **Default Vite template** — not PKOS UI |

### Not Committed (Local Only)

| Path | Purpose |
|------|---------|
| `.env` | Secrets (currently committed — **should be gitignored!**) |
| `config/client_secret.json` | OAuth credentials |
| `config/gmail_token.json` | OAuth token |
| `.venv/` | Virtual environment |
| `__pycache__/`, `.pytest_cache/` | Cache |
| `frontend/node_modules/` | npm packages |
| `uv.lock` | Optional (commit for reproducibility) |

---

## Linting & Type Checking (Not Yet Configured)

```bash
# Future: add to pyproject.toml
# [tool.ruff]
# [tool.mypy]
# [tool.pyright]

# For now, manual checks:
.venv/bin/python -m py_compile backend/connectors/github/client.py  # syntax check
```