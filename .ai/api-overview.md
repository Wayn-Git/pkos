# API Overview

## Authentication

PKOS is **single-user**. All API endpoints require authentication via Django session.

- **Web UI**: Session cookie (set via `/login` redirect flow)
- **API clients**: Same session cookie (CSRF exempt for API routes)
- **Telegram**: Bot token in env var, per-chat isolation
- **Default user**: Created on first boot (`default@example.com`)

```python
# In UserAuthenticationBackend (configure.py)
# Falls back to default user if no session
user = await KhojUser.objects.filter(username="default").afirst()
return AuthCredentials(["authenticated", "premium"]), AuthenticatedKhojUser(user)
```

**All endpoints use `@requires(["authenticated"])`** — returns 403 if unauthenticated.

## Base URL

```
http://localhost:42110/api/...
```

## Endpoints Reference

### Core API (`/api`)

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| GET | `/search` | Semantic + keyword search | ✓ |
| GET | `/update` | Trigger content reindex | ✓ |
| GET | `/settings` | Get user config | ✓ |
| PATCH | `/user/name` | Update display name | ✓ |
| PATCH | `/user/memory` | Toggle memory feature | ✓ |
| GET | `/health` | Health check (returns email) | ✓ |
| GET | `/v1/user` | User info + version | ✓ |
| DELETE | `/self` | Delete account | ✓ |

#### `GET /api/search`

**Query Parameters:**
- `q` (str, required) — Search query
- `n` (int, default=5) — Number of results
- `t` (SearchType, default=All) — Content type filter
- `r` (bool, default=false) — Rerank with cross-encoder
- `max_distance` (float, optional) — Max cosine distance
- `dedupe` (bool, default=true) — Deduplicate results

**Response:** `List[SearchResponse]`
```json
[
  {
    "entry": "chunk text...",
    "score": 0.85,
    "additional": {
      "file": "notes/project.md",
      "uri": "file://notes/project.md",
      "query": "original query"
    }
  }
]
```

#### `GET /api/update`

**Query Parameters:**
- `t` (SearchType, optional) — Specific content type to reindex
- `force` (bool, default=false) — Force full regeneration

**Response:** `{"status": "ok", "message": "pkos reloaded"}`

### Chat API (`/api/chat`)

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| WebSocket | `/` | Streaming chat (main) | ✓ |
| GET | `/stats` | Conversation count | ✓ |
| GET | `/export` | Export all conversations (JSON) | ✓ |
| GET | `/export/obsidian` | Export all as Obsidian zip | ✓ |
| GET | `/export/obsidian/{id}` | Export single as markdown | ✓ |
| GET | `/conversation/file-filters/{id}` | Get file filters for conversation | ✓ |
| POST | `/conversation/file-filters/bulk` | Add file filters | ✓ |
| DELETE | `/conversation/file-filters/bulk` | Remove file filters | ✓ |
| POST | `/conversation/file-filters` | Add single file filter | ✓ |
| DELETE | `/conversation/file-filters` | Remove single file filter | ✓ |
| POST | `/feedback` | Submit query feedback | ✓ |
| GET | `/starters` | Conversation starter questions | ✓ |
| GET | `/history` | Load conversation history | ✓ |
| GET | `/share/history` | Load public conversation | ✓ |
| DELETE | `/history` | Clear conversation | ✓ |
| POST | `/share/fork` | Fork public to private | ✓ |
| POST | `/share` | Create public share link | ✓ |
| DELETE | `/share` | Delete public conversation | ✓ |
| GET | `/sessions` | List conversation sessions | ✓ |
| POST | `/sessions` | Create new session | ✓ |
| GET | `/options` | Available conversation commands | ✓ |
| PATCH | `/title` | Set conversation title | ✓ |
| POST | `/title` | Auto-generate title | ✓ |
| DELETE | `/conversation/message` | Delete message by turn_id | ✓ |

#### WebSocket `/api/chat`

**Request (ChatRequestBody):**
```json
{
  "q": "Your question",
  "n": 5,
  "d": 0.5,
  "stream": true,
  "title": "Optional title",
  "conversation_id": "uuid-or-null",
  "turn_id: "uuid",
  "city": "City",
  "region": "Region",
  "country": "Country",
  "country_code": "US",
  "timezone": "America/Los_Angeles",
  "images": ["data:image/webp;base64,..."],
  "files": [{"name": "file.txt", "content": "file content"}],
  "create_new": false
}
```

**Response Stream (Server-Sent Events style):**
```
{"type": "metadata", "data": {"conversationId": "uuid", "turnId": "uuid"}}
{"type": "status", "data": "**Selected Tools:** notes, online"}
{"type": "references", "data": {"context": [...], "onlineContext": {...}}}
{"type": "start_llm_response", "data": ""}
{"type": "message", "data": "Streaming response chunk..."}
{"type": "thought", "data": "Internal reasoning..."}
{"type": "end_llm_response", "data": ""}
{"type": "usage", "data": {"prompt_tokens": 100, "completion_tokens": 200, "cost": 0.001}}
{"type": "end_response", "data": ""}
```

**Conversation Commands (prefix with `/`):**
- `/notes` — Search local documents only
- `/general` — Chat without document search
- `/online` — Web search + answer
- `/webpage` — Read specific URLs
- `/diagram` — Generate Mermaid.js diagram
- `/automated_task` — Internal use for scheduled tasks

### Content API (`/api/content`)

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| PUT | `/` | Upload & index files (replace) | ✓ |
| PATCH | `/` | Upload & index files (merge) | ✓ |
| GET | `/github` | Get GitHub config | ✓ |
| POST | `/github` | Set GitHub config | ✓ |
| GET | `/instagram` | Get Instagram config | ✓ |
| POST | `/instagram` | Set Instagram config | ✓ |
| DELETE | `/file` | Delete file by name | ✓ |
| DELETE | `/files` | Bulk delete files | ✓ |
| GET | `/size` | Get indexed data size (MB) | ✓ |
| GET | `/types` | Get configured content types | ✓ |
| GET | `/files` | List files (paginated) | ✓ |
| GET | `/file` | Get file content | ✓ |
| DELETE | `/type/{type}` | Delete all of content type | ✓ |
| GET | `/{source}` | Get filenames by source | ✓ |
| DELETE | `/source/{source}` | Delete all from source | ✓ |
| POST | `/convert` | Convert uploaded files to text | ✓ |

#### `PUT/PATCH /api/content`

**Form Data:**
- `files` (List[UploadFile]) — Files to index
- `t` (SearchType, default=All) — Content type hint
- `client` (str, optional) — Client identifier for telemetry

**Rate Limits:**
- Trial: 50 entries/request, 50 total
- Subscribed: 100 entries/request, 500 total

**Response:** `200 OK` with comma-separated indexed filenames

### Agents API (`/api/agents`)

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| GET | `/` | List all accessible agents | ✓ |
| GET | `/{slug}` | Get agent details | ✓ |
| POST | `/` | Create agent | ✓ |
| PATCH | `/` | Update agent | ✓ |
| DELETE | `/{slug}` | Delete agent | ✓ |
| GET | `/conversation` | Get agent for conversation | ✓ |
| GET | `/options` | Get tool/output mode options | ✓ |
| POST | `/hidden` | Create hidden agent for conversation | ✓ |
| PATCH | `/hidden` | Update hidden agent | ✓ |

#### Agent Body (POST/PATCH)
```json
{
  "name": "Research Assistant",
  "persona": "You are a thorough researcher...",
  "privacy_level": "private",  // public, private, protected
  "icon": "GraduationCap",
  "color": "blue",
  "chat_model": "gpt-4o",
  "files": ["notes/research.md"],
  "input_tools": ["notes", "online"],
  "output_modes": ["diagram"],
  "slug": "research-assistant",
  "is_hidden": false
}
```

### Automations API (`/api/automation`)

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| GET | `/` | List automations | ✓ |
| POST | `/` | Create automation | ✓ |
| DELETE | `/{id}` | Delete automation | ✓ |
| GET | `/{id}/lastrun` | Get last run time | ✓ |

#### Create Automation Body
```json
{
  "subject": "Daily summary",
  "query_to_run": "Summarize my notes from today",
  "scheduling_request": "Every day at 9 AM",
  "crontime": "0 9 * * *"
}
```

### Memories API (`/api/memories`)

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| GET | `/` | List memories | ✓ |
| DELETE | `/{id}` | Delete memory | ✓ |

### Models API (`/api/model`)

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| GET | `/` | List chat models | ✓ |
| POST | `/` | Create chat model | ✓ |
| PATCH | `/{id}` | Update chat model | ✓ |
| DELETE | `/{id}` | Delete chat model | ✓ |
| GET | `/default` | Get default model | ✓ |
| POST | `/sync` | Sync models from OpenAI-compatible endpoint | ✓ |

## Request/Response Formats

### Common Query Parameters (CommonQueryParams)
```python
class CommonQueryParams:
    client: Optional[str] = None  # Client identifier
```

### SearchResponse
```python
class SearchResponse(BaseModel):
    entry: str              # Matched text chunk
    score: float            # Similarity score (0-1)
    additional: Dict        # Metadata: file, uri, query, etc.
```

### ChatMessageModel
```python
class ChatMessageModel(BaseModel):
    by: str                    # "user" | "pkos" | "system"
    message: str | list[dict]  # Text or structured content
    trainOfThought: List[TrainOfThought]
    context: List[Context]     # Document references
    onlineContext: Dict[str, OnlineContext]
    codeContext: Dict[str, CodeContextData]
    created: Optional[str]     # ISO timestamp
    images: Optional[List[str]] # Base64 images
    queryFiles: Optional[List[Dict]]
    mermaidjsDiagram: Optional[str]
    turnId: Optional[str]
    intent: Optional[Intent]
    automationId: Optional[str]
```

### Context (Document Reference)
```python
class Context(BaseModel):
    compiled: str      # Text chunk
    file: str          # Source file path
    uri: Optional[str] # file:// or http:// URI
    query: Optional[str] # Search query that matched
```

## Error Responses

```json
// 400 Bad Request
{"detail": "Invalid agent slug"}

// 401 Unauthorized
{"detail": "Not authenticated"}

// 403 Forbidden
{"detail": "Not authorized"}

// 404 Not Found
{"detail": "Conversation not found"}

// 422 Unprocessable Entity
{"detail": [{"loc": ["body", "name"], "msg": "field required", "type": "value_error.missing"}]}

// 429 Too Many Requests
{"detail": "Rate limit exceeded. Try again later."}

// 500 Internal Server Error
{"detail": "Contact the server administrator to add a chat model."}
```

## Rate Limiting

| Endpoint | Trial Limit | Subscribed Limit |
|----------|-------------|------------------|
| `/api/chat` (commands) | 20/min | 75/min |
| `/api/content` (index) | 50 entries/req, 50 total | 100 entries/req, 500 total |
| `/api/search` | 30/min | 100/min |

Implemented via `ConversationCommandRateLimiter`, `ApiUserRateLimiter`, `ApiIndexedDataLimiter` in `routers/helpers.py`.

## WebSocket Events

| Event Type | Direction | Description |
|------------|-----------|-------------|
| `metadata` | Server→Client | Conversation ID, Turn ID |
| `status` | Server→Client | Progress messages (tool selection, searching) |
| `references` | Server→Client | Document/web search results |
| `generated_assets` | Server→Client | Diagrams, generated content |
| `start_llm_response` | Server→Client | LLM streaming starts |
| `message` | Server→Client | Response chunk |
| `thought` | Server→Client | Chain-of-thought reasoning |
| `end_llm_response` | Server→Client | LLM streaming ends |
| `usage` | Server→Client | Token usage + cost |
| `end_response` | Server→Client | Complete |
| `interrupt` | Client→Server | Cancel current generation |

## CORS Origins

Configured in `main.py`:
- `app://obsidian.md` (Obsidian desktop)
- `capacitor://localhost` (Obsidian iOS)
- `http://localhost:*`
- `http://127.0.0.1:*`
- `app://pkos.dev`
- Custom domain from `PKOS_DOMAIN`