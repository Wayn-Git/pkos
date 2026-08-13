# PKOS — Technical Debt & Problems

This document identifies architectural issues, unnecessary complexity, duplicated code, poor organisation, slow components, and other areas needing improvement. Based on actual code inspection.

---

## Critical Issues (Fix Immediately)

### 1. **Secrets Committed to Git** 🔴
**Location**: `.env` (tracked in git)
**Problem**: Real API keys for NVIDIA, GitHub, Gemini are committed.
**Impact**: Anyone with repo access has production credentials.
**Fix**: 
```bash
git rm --cached .env
echo ".env" >> .gitignore
# Create .env.example with placeholder values
# ROTATE ALL EXPOSED KEYS IMMEDIATELY
```

### 2. **Error Handling Returns Empty Dicts** 🔴
**Location**: All connector methods (`client.py`), service methods, tools
**Pattern**:
```python
except GithubException as exc:
    self._handle_exception(exc)
    return {}  # Caller cannot distinguish error from empty result
```
**Impact**: 
- Tools return JSON of `{}` → LLM sees "success" with no data
- No retry logic, no error propagation to UI
- Debugging requires reading logs (which don't exist)
**Fix**: 
- Services should raise domain exceptions or return `Result` types
- Tools should return structured error objects the LLM can reason about
- Add structured logging

### 3. **No Structured Logging** 🔴
**Location**: Entire codebase
**Problem**: Only `print()` in tests; no `logging` module usage.
**Impact**: Impossible to debug production issues; no audit trail.
**Fix**: Add `structlog` or stdlib `logging` in `config.py`; use `LOG_LEVEL` env var.

---

## Architectural Issues

### 4. **Service Layer Swallows Exceptions** 🟠
**Location**: `backend/services/github_service.py`, `gmail_service.py`
**Problem**: Services catch connector exceptions and return empty dicts/lists, losing error context.
```python
# github_service.py:127-129
try:
    repos = self._github.get_user().get_repos(...)
except GithubException as exc:
    self._handle_exception(exc)
    return []  # Lost: was it auth? rate limit? network?
```
**Impact**: Upstream (tools, agent) can't react appropriately (retry, ask for re-auth, back off).
**Fix**: Define service-level exceptions; propagate or wrap with context.

### 5. **Sync-Only GitHub Connector Blocks Event Loop** 🟠
**Location**: `backend/connectors/github/client.py` (uses PyGithub, synchronous)
**Problem**: All GitHub calls are blocking. In async context (FastAPI, LangGraph `ainvoke`), they block the event loop.
**Impact**: Poor concurrency under load; can't use with async agent properly.
**Fix**: 
- Option A: Wrap all calls in `asyncio.to_thread()` (like Gmail does)
- Option B: Migrate to `httpx` + GitHub REST API directly (async native)
- Option C: Use `github.Github` with custom async transport (complex)

### 6. **No Retry/Backoff for External APIs** 🟠
**Location**: Both connectors
**Problem**: No automatic retry on 429 (rate limit), 5xx, or network errors.
**Impact**: Transient failures become hard errors; user sees broken tool.
**Fix**: Add `tenacity` or custom retry decorator with exponential backoff + jitter; respect `Retry-After` headers.

### 7. **Gmail `_TTLCache` Not Thread-Safe for Async** 🟠
**Location**: `backend/connectors/gmail/client.py:122-180`
**Problem**: `_TTLCache` uses `threading.Lock` but async methods use `asyncio.to_thread()`. Concurrent sync + async access could race.
**Impact**: Rare cache corruption under mixed sync/async load.
**Fix**: Use `asyncio.Lock` for async methods; or separate cache instances; or use `aiocache`.

---

## Code Quality & Duplication

### 8. **Duplicate Async Wrapper Pattern** 🟡
**Location**: `backend/connectors/gmail/client.py:1078-1167` + `backend/services/gmail_service.py:70-408` + `backend/tools/gmail_tools.py:368-533`
**Problem**: Every public method manually duplicated as `async def a*(...) → await asyncio.to_thread(self.method, ...)`.
**Count**: ~30 methods × 3 layers = ~90 boilerplate functions.
**Fix**: 
- Metaclass or class decorator to auto-generate async wrappers
- Or: make connector fully async native (see #5)

### 9. **Duplicate Tool Docstring Content** 🟡
**Location**: `backend/tools/github_tools.py` + `gmail_tools.py`
**Problem**: Each `@tool` repeats parameter descriptions that exist in service method signatures.
**Fix**: Auto-generate tool docstrings from service method signatures + a description map.

### 10. **Hardcoded Model Names in Experiments** 🟡
**Location**: `experiments/agent_playground.py:49`, `tests/LLM.py:21`
**Problem**: `"gemini-3.6-flash"`, `"nvidia/nemotron-3-ultra-550b-a55b"` hardcoded.
**Fix**: Read from settings/config; allow env var override.

### 11. **`tests/LLM.py` Misplaced** 🟡
**Location**: `tests/LLM.py`
**Problem**: It's an experimental script, not a test. Pollutes test discovery.
**Fix**: Move to `experiments/llm_agent_test.py`.

---

## Performance Issues

### 12. **GitHub Repo Cache Never Evicted** 🟡
**Location**: `backend/connectors/github/client.py:44-58`
**Problem**: `_repo_cache` dict grows unbounded; no TTL, no size limit.
**Impact**: Memory leak in long-running processes (e.g., FastAPI server).
**Fix**: Add TTL + max size; use `cachetools.LRUCache` or similar.

### 13. **Gmail `search_messages` Fetches Metadata for All Results Even If Cached** 🟡
**Location**: `backend/connectors/gmail/client.py:593-632`
**Problem**: Even if individual messages are cached, `search_messages` re-fetches metadata batch for all IDs.
**Fix**: Check cache per message ID before adding to batch; only batch-fetch uncached.

### 14. **ThreadPoolExecutor Never Shutdown** 🟡
**Location**: `backend/services/github_service.py:23`
**Problem**: `_POOL = ThreadPoolExecutor(max_workers=5)` module-level; never shutdown.
**Impact**: Threads linger on process exit; resource leak in tests.
**Fix**: Add `atexit.register(_POOL.shutdown)` or use context manager in service lifecycle.

---

## Missing Infrastructure

### 15. **No CI/CD Pipeline** 🟡
**Impact**: No automated testing, linting, typechecking on PRs.
**Fix**: GitHub Actions workflow: `uv sync`, `ruff check`, `pyright`, `pytest`.

### 16. **No Type Checking Configured** 🟡
**Location**: `pyproject.toml` missing `[tool.pyright]` or `[tool.mypy]`
**Impact**: Type errors only caught at runtime.
**Fix**: Add `pyright` config; run in CI.

### 17. **No Database Migration Strategy** 🟡
**Problem**: Django models not created yet; but when they are, no migration plan documented.
**Fix**: Document `makemigrations`/`migrate` workflow; include in CI.

### 18. **Frontend Completely Disconnected** 🟡
**Location**: `frontend/` — default Vite template
**Problem**: No API integration, no PKOS components, no build output served by backend.
**Fix**: Define frontend-backend contract; add Vite proxy config; serve static files from FastAPI.

---

## Design Debt (Architectural Decisions to Revisit)

### 19. **Settings Class Has Duplicate Keys** 🟢
**Location**: `backend/config.py:42-45`
```python
gemini_api_key: str = ""
gemeni_api_key: str = ""  # Support alternative spelling from .env
google_api_key: str = ""
```
**Problem**: Three fields for essentially the same thing (Google AI). Confusing.
**Fix**: Single field `google_api_key` with validator that checks all three env vars.

### 20. **Tool Singletons Use `@lru_cache` on Functions** 🟢
**Location**: `backend/tools/github_tools.py:26-30`, `gmail_tools.py:44-48`
```python
@lru_cache(maxsize=1)
def _service() -> GitHubService:
    return GitHubService()
```
**Problem**: Works but unconventional; module-level `service = GitHubService()` is clearer. `@lru_cache` on zero-arg function is a singleton pattern but less readable.
**Fix**: Use module-level singleton or `functools.cached_property` on a class.

### 21. **Gmail `modify_labels` Returns Partial Data** 🟢
**Location**: `backend/connectors/gmail/client.py:752-791`
**Problem**: Returns `{id, thread_id, labels, snippet, status}` but not full normalized message. Inconsistent with `get_message()`.
**Fix**: Return full normalized message or document the difference clearly.

### 22. **No Health Check / Readiness Endpoints** 🟢
**Problem**: No `/health`, `/ready` for container orchestration.
**Fix**: Add in Phase 1 (see roadmap).

---

## Test Debt

### 23. **Zero Unit Tests** 🟡
**Problem**: All tests are integration tests hitting real APIs. No mocked unit tests for service logic.
**Impact**: Slow test suite; flaky; can't test error paths.
**Fix**: Add `pytest-mock`; unit test services with mocked connectors.

### 24. **No Gmail Tests At All** 🟡
**Location**: `tests/` — only `test_github.py`
**Impact**: Gmail pipeline untested; regressions likely.
**Fix**: Create `test_gmail.py` with fixtures.

### 25. **Test Fixtures Not Parametrised** 🟢
**Location**: `tests/conftest.py`
**Problem**: Fixtures are module-scoped; can't test with different tokens/configs.
**Fix**: Use function-scoped fixtures with parametrisation where needed.

---

## Dependency Debt

### 26. **Unused Declared Dependencies** 🟢
**Location**: `pyproject.toml` + `requirements.txt`
| Package | Status |
|---------|--------|
| `mcp` | Declared, not used |
| `fastmcp` | In requirements.txt only, not used |
| `langchain-google-genai` | Declared, only used in experiments |
| `langgraph-prebuilt` | Declared, not directly imported |

**Fix**: Remove unused; move experiment-only deps to `[project.optional-dependencies]`.

### 27. **Version Constraints Too Loose** 🟢
**Location**: `pyproject.toml` — all `>=X.Y.Z` with no upper bounds
**Risk**: Breaking updates from transitive deps.
**Fix**: Add upper bounds (`<next-major`) or rely on `uv.lock` pinning (current approach).

---

## Summary: Priority Order

| Priority | Issues | Est. Effort |
|----------|--------|-------------|
| **P0 (Do Now)** | 1 (secrets), 2 (error handling), 3 (logging) | 2–4 hrs |
| **P1 (This Sprint)** | 4 (service exceptions), 5 (async GitHub), 6 (retry), 7 (cache thread-safety), 11 (misplaced test), 14 (executor shutdown) | 1–2 weeks |
| **P2 (Next Sprint)** | 8 (async boilerplate), 9 (docstring dup), 10 (hardcoded models), 12 (cache eviction), 13 (search optimisation), 15 (CI), 16 (typecheck), 23 (unit tests), 24 (Gmail tests) | 2–3 weeks |
| **P3 (Ongoing)** | 17 (migrations), 18 (frontend), 19–22 (design cleanup), 25–27 (dep hygiene) | Parallel |

---

## Quick Wins (Under 1 Hour Each)

1. **Rotate secrets & gitignore `.env`** — 15 min
2. **Move `tests/LLM.py` → `experiments/`** — 5 min
3. **Add `atexit.register(_POOL.shutdown)`** — 10 min
4. **Fix `gemini_api_key`/`gemeni_api_key`/`google_api_key` duplication** — 20 min
5. **Add `.env.example` template** — 10 min
6. **Remove unused deps from `pyproject.toml`** — 15 min
7. **Add `ruff` + `pyright` to `pyproject.toml`** — 30 min