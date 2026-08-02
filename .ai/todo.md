# TODO / Future Work

Prioritized by impact (High → Medium → Low). Items inferred from code analysis, TODO/FIXME comments, and migration report.

---

## High Impact

### 1. Port Test Suite from Upstream Khoj
**Source:** `docs/migration-report.md` §5, empty `tests/` directory
**Effort:** Large
**Details:**
- Upstream had extensive tests for adapters, processors, search, chat
- Need to adapt for PKOS (single-user, no billing, no multi-tenant)
- Priority: adapter tests → processor tests → API tests → integration tests

### 2. Remove Dead MCP Server Code
**Source:** Migration 0096 `mcpserver.py`, no router/implementation
**Effort:** Small
**Files to remove:**
- `database_mcpserver` model (migration 0096)
- Migration 0096 (or create reversal migration)
**Risk:** Low — no code references the model

### 3. Clean Up Voice Model Stubs
**Source:** Migrations 0048, 0080 (`VoiceModelOption`, `UserVoiceModelConfig`)
**Effort:** Small
**Files to remove:**
- Models from `database/models/__init__.py`
- Related migrations (create reversal)
**Risk:** Low — no code references

### 4. Implement Health Check for Load Balancers
**Source:** `api.py:/health` only returns user email
**Effort:** Small
**Requirements:**
- Check DB connectivity
- Check embedding models loaded
- Check scheduler running
- Return JSON with component status

### 5. Fix Query Cache Memory Leak
**Source:** `utils/state.py` — `query_cache: Dict[UUID, LRU]` never evicted
**Effort:** Medium
**Fix:** Add TTL eviction, max size per user, periodic cleanup job

### 6. Remove `DJANGO_ALLOW_ASYNC_UNSAFE=true`
**Source:** `main.py:123` — Set globally, security risk
**Effort:** Medium
**Fix:** Ensure all ORM calls in async contexts use `sync_to_async` or `database_sync_to_async`. Remove the env var.

---

## Medium Impact

### 7. Consolidate Search Layer
**Source:** Three overlapping implementations:
- `EntryAdapters.search_with_embeddings()`
- `text_search.query()`
- `helpers.py:execute_search()`
**Effort:** Large
**Target:** Single `SearchService` class with clear interface

### 8. Split `api_chat.py` and `helpers.py`
**Source:** 1300+ lines and 1500+ lines respectively
**Effort:** Large
**Proposed structure:**
```
routers/
├── chat/
│   ├── __init__.py
│   ├── streaming.py      # WebSocket handling
│   ├── tools.py          # Tool selection, context gathering
│   ├── memory.py         # Memory extraction
│   ├── handlers.py       # REST endpoints
│   └── diagram.py        # Diagram generation
├── helpers/
│   ├── __init__.py
│   ├── rate_limit.py
│   ├── search.py
│   ├── llm.py
│   └── utils.py
```

### 9. Replace Global State with Dependency Injection
**Source:** `utils/state.py` — Module-level mutable dicts
**Effort:** Medium
**Target:** `StateManager` class injected via FastAPI dependencies

### 10. Content Processor Refactor (Composition over Inheritance)
**Source:** Each processor extends `TextToEntries` and duplicates `update_embeddings`
**Effort:** Medium
**Target:** `ContentIndexer` service with pluggable parsers

### 11. Unified LLM Client Interface
**Source:** `helpers.py:send_message_to_model_wrapper` has provider-specific logic
**Effort:** Medium
**Target:**
```python
class LLMClient(ABC):
    @abstractmethod
    async def send(self, prompt: str, **kwargs) -> ResponseWithThought: ...

class OpenAIClient(LLMClient): ...
class AnthropicClient(LLMClient): ...
class GoogleClient(LLMClient): ...
class OllamaClient(LLMClient): ...
```

### 12. Cross-Encoder Reranking for Agent Searches
**Source:** `helpers.py:execute_search()` — Reranking skipped for agent-scoped searches
**Effort:** Small
**Fix:** Apply cross-encoder regardless of search scope

### 13. Add Custom Django Admin Actions
**Source:** No bulk operations in admin
**Effort:** Small
**Actions needed:**
- Reindex selected content
- Delete all user data
- Reset rate limits
- Export conversations

### 14. Make Telemetry Server Configurable
**Source:** `constants.telemetry_server` hardcoded
**Effort:** Small
**Fix:** Add `PKOS_TELEMETRY_ENDPOINT` env var, default to disabled

### 15. Fix WebSocket Connection Cleanup
**Source:** `api_chat.py:event_generator()` — Disconnect monitor may leak
**Effort:** Medium
**Fix:** Ensure `cancellation_event` always set, tasks properly cancelled

---

## Low Impact

### 16. Instagram `yt-dlp` as Optional Dependency
**Source:** Required at runtime but not in `pyproject.toml`
**Effort:** Small
**Fix:** Add to `project.optional-dependencies.instagram = ["yt-dlp"]`

### 17. OCR Model Download at Runtime
**Source:** `rapidocr-onnxruntime` downloads model on first use
**Effort:** Small
**Fix:** Pre-download in Dockerfile or document requirement

### 18. Process Lock Duration Configurable
**Source:** Hardcoded 12h max in `ProcessLock.max_duration_in_seconds`
**Effort:** Small
**Fix:** Add env var `PKOS_PROCESS_LOCK_MAX_DURATION`

### 19. Add Structured Logging (JSON)
**Source:** Current logging is human-readable only
**Effort:** Medium
**Target:** JSON logs with correlation IDs for observability

### 20. Web Client Source Integration
**Source:** Built SPA in `src/pkos/interface/built/`, source in `src/interface/web/` (not in repo)
**Effort:** Large
**Options:**
- Add Bun build to CI
- Document rebuild process
- Consider simpler template-based UI

### 21. Agent/Conversation Soft Delete
**Source:** Hard deletes only
**Effort:** Small
**Fix:** Add `deleted_at` timestamp, filter in queries

### 22. Conversation Branching/Forking UI
**Source:** API supports fork (`POST /api/chat/share/fork`), no UI
**Effort:** Medium
**Target:** Web client feature

### 23. Conversation Search (Full-Text)
**Source:** Only semantic search, no full-text conversation search
**Effort:** Medium
**Target:** Add PostgreSQL `tsvector` index on `conversation_log`

### 24. Multi-Language Support
**Source:** All prompts/UI English only
**Effort:** Large
**Target:** i18n for prompts, UI, date parsing

### 25. Plugin System for Content Sources
**Source:** Hardcoded processors (GitHub, Instagram, Computer)
**Effort:** Large
**Target:** Entry point-based plugin registry

---

## From Code Comments (grep -r "TODO\|FIXME\|HACK")

| Location | Comment | Priority |
|----------|---------|----------|
| `adapters/__init__.py:427` | `TODO Update this to allow any public agent that's officially approved` | Low |
| `helpers.py:780` | `TODO Some additional validation here that it's a valid Excalidraw diagram` | Low |
| `helpers.py:1067` | `if online_results:` — unused variable | Low |
| `configure.py:64` | `Using this middleware to call close_old_connections() twice is a pretty yucky hack` | Medium |
| `main.py:123` | `Allow Django ORM calls from async request handlers` — `DJANGO_ALLOW_ASYNC_UNSAFE` | High |
| `api_chat.py:1040` | `Image generation is not supported. Fall back to text output.` | Low |

---

## Migration Report Deferred Work (docs/migration-report.md §5)

| Item | Status |
|------|--------|
| Port meta-tests → `tests/` | ❌ Not started |
| Restore adapter unit tests | ❌ Not started |
| Ollama cloud support | 🟡 Partial (direct only) |
| New docs (architecture, database, dependency tree) | ✅ This effort |
| Rebuild web client from source | ❌ Not in repo |
| E2E smoke test vs live Ollama | 🟡 Partial (verified to scheduler start) |

---

## Quick Wins (Can be done in < 1 hour each)

1. Add health check endpoint with DB/model/scheduler checks
2. Remove MCP server model + migration
3. Remove Voice model stubs + migrations
4. Make telemetry endpoint configurable
5. Add `yt-dlp` to optional dependencies
6. Fix unused variable in `helpers.py:1067`
7. Add Excalidraw validation in `generate_excalidraw_diagram_from_description`
8. Add process lock duration env var
9. Add soft delete to Agent/Conversation
10. Document web client rebuild process