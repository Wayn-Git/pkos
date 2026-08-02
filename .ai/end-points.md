# API Endpoints Quick Reference

## Authentication
All endpoints require authentication via Django session cookie.
Single-user system — falls back to `default` user if no session.

---

## Core API (`/api`)

| Method | Path | Description | Rate Limit |
|--------|------|-------------|------------|
| GET | `/search` | Semantic + keyword search | 30/min (trial), 100/min (sub) |
| GET | `/update` | Trigger content reindex | — |
| GET | `/settings` | Get user configuration | — |
| PATCH | `/user/name` | Update display name | — |
| PATCH | `/user/memory` | Toggle memory feature | — |
| GET | `/health` | Health check (returns email) | — |
| GET | `/v1/user` | User info + PKOS version | — |
| DELETE | `/self` | Delete account | — |

---

## Chat API (`/api/chat`)

### WebSocket
| Method | Path | Description |
|--------|------|-------------|
| WS | `/` | **Main streaming chat endpoint** |

### REST Endpoints
| Method | Path | Description | Auth |
|--------|------|-------------|------|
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
| GET | `/share/history` | Load public conversation | — |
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

### WebSocket Message Format

**Request (JSON):**
```json
{
  "q": "Your question",
  "n": 5,
  "d": 0.5,
  "stream": true,
  "title": "Optional title",
  "conversation_id": "uuid-or-null",
  "turn_id": "uuid",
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

**Response Events (JSON lines):**
```json
{"type": "metadata", "data": {"conversationId": "uuid", "turnId": "uuid"}}
{"type": "status", "data": "**Selected Tools:** notes, online"}
{"type": "references", "data": {"context": [...], "onlineContext": {...}}}
{"type": "generated_assets", "data": {"mermaidjsDiagram": "..."}}
{"type": "start_llm_response", "data": ""}
{"type": "message", "data": "Streaming chunk..."}
{"type": "thought", "data": "Internal reasoning..."}
{"type": "end_llm_response", "data": ""}
{"type": "usage", "data": {"prompt_tokens": 100, "completion_tokens": 200, "cost": 0.001}}
{"type": "end_response", "data": ""}
```

### Conversation Commands (prefix in `q`)
| Command | Tool | Description |
|---------|------|-------------|
| `/notes` | Notes | Search local documents only |
| `/general` | General | Chat without document search |
| `/online` | Online | Web search + answer |
| `/webpage` | Webpage | Read specific URLs |
| `/diagram` | Diagram | Generate Mermaid.js diagram |
| `/automated_task` | Internal | Scheduled automation trigger |

---

## Content API (`/api/content`)

| Method | Path | Description | Rate Limit |
|--------|------|-------------|------------|
| PUT | `/` | Upload & index files (replace) | 50 entries/req, 50 total (trial) |
| PATCH | `/` | Upload & index files (merge) | 100 entries/req, 500 total (sub) |
| GET | `/github` | Get GitHub config | — |
| POST | `/github` | Set GitHub config | — |
| GET | `/instagram` | Get Instagram config | — |
| POST | `/instagram` | Set Instagram config | — |
| DELETE | `/file` | Delete file by name | — |
| DELETE | `/files` | Bulk delete files | — |
| GET | `/size` | Get indexed data size (MB) | — |
| GET | `/types` | Get configured content types | — |
| GET | `/files` | List files (paginated) | — |
| GET | `/file` | Get file content | — |
| DELETE | `/type/{type}` | Delete all of content type | — |
| GET | `/{source}` | Get filenames by source | — |
| DELETE | `/source/{source}` | Delete all from source | — |
| POST | `/convert` | Convert uploaded files to text | — |

### Content Types (SearchType enum)
`All`, `Markdown`, `Org`, `Pdf`, `Plaintext`, `Image`, `Github`, `Instagram`, `Docx`, `Conversation`

---

## Agents API (`/api/agents`)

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

### Agent Input Tools
`general`, `online`, `notes`, `webpage`

### Agent Output Modes
`diagram`

### Agent Privacy Levels
`public`, `private`, `protected`

### Agent Style Colors
`blue`, `green`, `red`, `yellow`, `orange`, `purple`, `pink`, `teal`, `cyan`, `lime`, `indigo`, `fuchsia`, `rose`, `sky`, `amber`, `emerald`

### Agent Style Icons
`Lightbulb`, `Health`, `Robot`, `Aperture`, `GraduationCap`, `Jeep`, `Island`, `MathOperations`, `Asclepius`, `Couch`, `Code`, `Atom`, `ClockCounterClockwise`, `PencilLine`, `Chalkboard`, `Cigarette`, `CraneTower`, `Heart`, `Leaf`, `NewspaperClipping`, `OrangeSlice`, `SmileyMelting`, `YinYang`, `SneakerMove`, `Student`, `Oven`, `Gavel`, `Broadcast`

---

## Automations API (`/api/automation`)

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| GET | `/` | List automations | ✓ |
| POST | `/` | Create automation | ✓ |
| DELETE | `/{id}` | Delete automation | ✓ |
| GET | `/{id}/lastrun` | Get last run time | ✓ |

### Automation Body
```json
{
  "subject": "Daily summary",
  "query_to_run": "Summarize my notes from today",
  "scheduling_request": "Every day at 9 AM",
  "crontime": "0 9 * * *"
}
```

---

## Memories API (`/api/memories`)

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| GET | `/` | List memories | ✓ |
| DELETE | `/{id}` | Delete memory | ✓ |

---

## Models API (`/api/model`)

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| GET | `/` | List chat models | ✓ |
| POST | `/` | Create chat model | ✓ |
| PATCH | `/{id}` | Update chat model | ✓ |
| DELETE | `/{id}` | Delete chat model | ✓ |
| GET | `/default` | Get default model | ✓ |
| POST | `/sync` | Sync models from OpenAI-compatible endpoint | ✓ |

### Model Types
`openai`, `anthropic`, `google`

### Price Tiers
`free`, `standard`

---

## Web Client Routes (`/`) — Jinja2 Templates

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| GET | `/` | Main app (redirects to /home if unauthenticated) | — |
| GET | `/home` | Landing page | — |
| GET | `/chat` | Chat interface | ✓ |
| GET | `/search` | Search interface | ✓ |
| GET | `/settings` | Settings page | ✓ |
| GET | `/agents` | Agent management | ✓ |
| GET | `/automations` | Automation config | ✓ |
| GET | `/login` | Login redirect | — |
| GET | `/settings/content/github` | GitHub config page | ✓ |
| GET | `/share/chat/{slug}` | Public conversation view | — |
| GET | `/.well-known/assetlinks.json` | Android app links | — |
| GET | `/server/error` | Error page | — |

---

## Django Admin (`/server/`)

| Path | Description |
|------|-------------|
| `/server/admin/` | Django admin (unfold theme) |
| `/server/admin/database/` | All models manageable |

---

## CORS Origins (Configured in `main.py`)

- `app://obsidian.md` — Obsidian desktop
- `capacitor://localhost` — Obsidian iOS (Capacitor)
- `http://localhost:*`
- `http://127.0.0.1:*`
- `app://pkos.dev`
- Custom domain from `PKOS_DOMAIN` (HTTPS if not `PKOS_NO_HTTPS`)

---

## Rate Limit Headers

Responses include:
- `X-RateLimit-Limit` — Max requests
- `X-RateLimit-Remaining` — Remaining in window
- `X-RateLimit-Reset` — Unix timestamp of reset

429 response:
```json
{"detail": "Rate limit exceeded. Try again later."}
```

---

## Error Codes

| Code | Meaning |
|------|---------|
| 400 | Bad Request (validation error) |
| 401 | Unauthorized (no session) |
| 403 | Forbidden (not authenticated) |
| 404 | Not Found |
| 409 | Conflict (duplicate) |
| 422 | Unprocessable Entity (Pydantic validation) |
| 429 | Too Many Requests |
| 500 | Internal Server Error |
| 503 | Service Unavailable (DB error) |