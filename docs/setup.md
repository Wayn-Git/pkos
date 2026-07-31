# Setup

PKOS is a single-user, self-hosted server. It needs Postgres + pgvector, and a
chat model (Ollama by default). This document is adapted from the upstream Khoj
setup guide.

## Requirements

- Python 3.10–3.12
- Postgres 14+ with the `vector` extension (or `USE_EMBEDDED_DB=true`)
- A chat provider: local Ollama (default) or OpenAI / Anthropic / Gemini API key
- Internet access on first run to download embedding models from HuggingFace

## Install

```bash
uv sync --all-extras
```

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `POSTGRES_HOST` | `localhost` | Postgres host |
| `POSTGRES_PORT` | `5432` | Postgres port |
| `POSTGRES_DB` | `khoj` | Database name |
| `POSTGRES_USER` | `postgres` | Database user |
| `POSTGRES_PASSWORD` | `postgres` | Database password |
| `USE_EMBEDDED_DB` | unset | Use embedded Postgres (`true` to enable) |
| `PKOS_DJANGO_SECRET_KEY` | `!secret` | Django secret key |
| `PKOS_DOMAIN` / `PKOS_ALLOWED_DOMAIN` | unset | Allowed host(s) for the web app |
| `PKOS_NO_HTTPS` | unset | Set `true` to serve plain HTTP on local setups |
| `OPENAI_API_KEY` | unset | OpenAI provider |
| `ANTHROPIC_API_KEY` | unset | Anthropic provider |
| `GEMINI_API_KEY` | unset | Gemini provider |
| `OPENAI_BASE_URL` | unset | OpenAI-compatible base URL (e.g. vLLM, LM Studio) |
| `PKOS_OLLAMA_BASE_URL` | `http://localhost:11434/v1` | Local Ollama endpoint |
| `PKOS_OLLAMA_CHAT_MODEL` | `qwen3:8b` | Default local model |
| `PKOS_OLLAMA_DISABLE` | unset | Set `true` to never auto-create the Ollama provider |
| `PKOS_DEFAULT_CHAT_MODEL` | unset | Name of model to make server default |
| `PKOS_TELEGRAM_BOT_TOKEN` | unset | Enable the Telegram bot |
| `PKOS_TELEGRAM_ALLOWED_CHAT_IDS` | unset | Comma-separated Telegram chat allowlist |
| `PKOS_ADMIN_EMAIL` / `PKOS_ADMIN_PASSWORD` | unset | Admin account for `/server/admin` |
| `RESEND_API_KEY` | unset | Email for automations & query feedback |
| `PKOS_DEBUG` | unset | Debug logging (`true`) |
| `PKOS_TELEMETRY_DISABLE` | unset | Disable usage telemetry (`true`) |

## Running

```bash
# Fresh setup (non-interactive): creates admin user, default user, and seeds
# the Ollama chat provider when no cloud key is set.
uv run pkos --anonymous-mode --non-interactive --host=127.0.0.1 --port=42110
```

The web app is served at `http://127.0.0.1:42110`. The Django admin lives at
`/server/admin/`. Migrations run automatically on boot.

## Chat model configuration

PKOS seeds chat models at first boot:

1. If `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` / `GEMINI_API_KEY` is set, the
   corresponding cloud provider's default models are created.
2. Otherwise, an `Ollama` provider + model (`PKOS_OLLAMA_CHAT_MODEL`) is created
   pointing at `PKOS_OLLAMA_BASE_URL`.
3. `PKOS_DEFAULT_CHAT_MODEL` overrides the server default model by name.
4. Models available on a custom OpenAI-compatible endpoint are synced on boot.

You can always change models at `/server/admin`.

## Content sources

- **Computer**: files uploaded via the web app or API (`PUT /api/content`).
- **GitHub**: `GET/POST/DELETE /api/content/github` — index public/private repos
  (PAT token optional).
- **Instagram**: `GET/POST/DELETE /api/content/instagram` — index post/reel
  captions and transcripts. Requires `pip install yt-dlp`.

## Telegram bot

Long-polls the Bot API every 3 s while `PKOS_TELEGRAM_BOT_TOKEN` is set.
`/start` greets; every other message is answered by the full chat pipeline
(documents, online search, memories). Each Telegram chat gets its own
conversation history. Restrict access with `PKOS_TELEGRAM_ALLOWED_CHAT_IDS`.

## Telemetry

Usage telemetry is off unless you opt in by configuring the telemetry endpoint.
Set `PKOS_TELEMETRY_DISABLE=true` to disable it explicitly.

## Security notes

- PKOS is designed for single-user, trusted-network use. There is no user
  registration flow; everyone who reaches the server is the default user.
- Use HTTPS in front of the server when exposing it beyond localhost
  (recommended: Caddy or nginx reverse proxy).
- The Django admin (`/server/admin/`) requires the admin credentials from
  `PKOS_ADMIN_EMAIL` / `PKOS_ADMIN_PASSWORD`.
