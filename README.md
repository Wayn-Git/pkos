# PKOS — Personal Knowledge OS

Your private, self-hosted second brain. PKOS is a fully local personal knowledge
management system: it indexes your notes and documents, lets you chat with them
through any LLM (local via Ollama by default), and syncs with your daily tools.

PKOS is a focused, single-user fork of the Khoj open-source project. Auth,
billing, phone/WhatsApp, Notion, voice, image generation, operator/research and
API-token features were removed to keep the server simple, private and
self-contained. Run it on your own machine or a small VPS and keep all your
data under your control.

## Features

- **Chat with your knowledge base** — semantic + keyword search over markdown,
  org-mode, PDF, plaintext, DOCX and image files, with grounded LLM answers.
- **Local-first by default** — if no cloud API key is configured, PKOS
  auto-configures a local **Ollama** chat provider (`PKOS_OLLAMA_BASE_URL`,
  default `http://localhost:11434/v1`).
- **Telegram bot** — chat with your PKOS from Telegram
  (`PKOS_TELEGRAM_BOT_TOKEN`).
- **Instagram loader** — index Instagram posts and reels: caption, uploader,
  date and auto-generated transcripts (requires `pip install yt-dlp`).
- **Obsidian export** — export any conversation (or all of them) as Obsidian
  markdown files: `GET /api/chat/export/obsidian/{conversation_id}`.
- **Agents, automations, memories** — custom agents with personas, scheduled
  chat automations, and long-term memory extracted from conversations.
- **Online search** — grounded answers from the internet when you ask for them.
- **Single-user** — one user, one server, no accounts or plans.

## Quickstart

```bash
# 1. Dependencies (Postgres + pgvector required)
uv sync --all-extras

# 2. Set up Postgres (defaults: postgres/postgres@localhost:5432, db `pkos`)
createdb pkos

# 3. Run the server
uv run pkos --anonymous-mode --non-interactive --host=127.0.0.1 --port=42110
```

For a zero-config Postgres, set `USE_EMBEDDED_DB=true` (bundles an embedded
Postgres).

Point the web app at http://127.0.0.1:42110 and start chatting.

### Ollama (local LLM)

```bash
ollama pull qwen3:8b
# PKOS auto-detects Ollama at http://localhost:11434/v1 when no cloud key is set.
# Customize:
export PKOS_OLLAMA_BASE_URL=http://localhost:11434/v1
export PKOS_OLLAMA_CHAT_MODEL=qwen3:8b
```

### Telegram bot

```bash
export PKOS_TELEGRAM_BOT_TOKEN=123456:ABC...
export PKOS_TELEGRAM_ALLOWED_CHAT_IDS=123456789    # optional allowlist
```

### Instagram

```bash
pip install yt-dlp   # required once
# Add post/reel URLs via the web UI (Content → Instagram) or:
curl -X POST http://127.0.0.1:42110/api/content/instagram \
  -H "Content-Type: application/json" \
  -d '{"urls": ["https://www.instagram.com/reel/..."]}'
```

### Obsidian export

```bash
# Single conversation (markdown file download)
curl -OJ http://127.0.0.1:42110/api/chat/export/obsidian/<conversation_id>
# All conversations (zip)
curl -OJ http://127.0.0.1:42110/api/chat/export/obsidian
```

## Configuration

Full env var reference in [docs/setup.md](docs/setup.md). Essentials:

| Variable | Default | Purpose |
|---|---|---|
| `POSTGRES_*` | `postgres/postgres@localhost:5432` | Database connection |
| `USE_EMBEDDED_DB` | unset | Use embedded Postgres |
| `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` / `GEMINI_API_KEY` | unset | Cloud LLM providers (optional) |
| `PKOS_OLLAMA_BASE_URL` / `PKOS_OLLAMA_CHAT_MODEL` | `http://localhost:11434/v1` / `qwen3:8b` | Local LLM |
| `PKOS_TELEGRAM_BOT_TOKEN` | unset | Telegram bot |
| `PKOS_ADMIN_EMAIL` / `PKOS_ADMIN_PASSWORD` | unset | Admin user for `/server/admin` |
| `PKOS_NO_HTTPS` | unset | Disable HTTPS redirect on local setups |

## Development

- `uv run pytest` — test suite (needs Postgres + pgvector).
- `uv run ruff check src/pkos` / `uv run ruff format src/pkos` — lint/format.
- `uv run mypy` — type checks.
- Deep-dive docs in [docs/](docs/): architecture, database, dependency tree,
  and the migration report describing how this project was extracted from Khoj.

## License

AGPL-3.0-or-later. See [LICENSE](LICENSE).
