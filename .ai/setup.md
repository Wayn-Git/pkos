# Setup Guide

## Requirements

| Component | Version | Notes |
|-----------|---------|-------|
| Python | 3.10 – 3.12 | 3.13 not supported |
| PostgreSQL | 14+ | With `pgvector` extension |
| Ollama | Latest | For local LLM (optional but recommended) |
| Internet | Required | First run downloads embedding models from HuggingFace |

## Quick Install

```bash
# 1. Clone & enter
git clone https://github.com/wayne/pkos
cd pkos

# 2. Install dependencies (includes dev tools)
uv sync --all-extras

# 3. Set up PostgreSQL (defaults: postgres/postgres@localhost:5432, db `pkos`)
createdb pkos
psql -d pkos -c "CREATE EXTENSION IF NOT EXISTS vector;"

# 4. Run server (non-interactive, anonymous mode)
uv run pkos --anonymous-mode --non-interactive --host=127.0.0.1 --port=42110
```

**Web app:** http://127.0.0.1:42110  
**Django admin:** http://127.0.0.1:42110/server/admin/

## Zero-Config Option (Embedded Postgres)

```bash
# No external Postgres needed
USE_EMBEDDED_DB=true uv run pkos --anonymous-mode --non-interactive --host=127.0.0.1 --port=42110
```

Uses `pgserver` (bundled PostgreSQL) — data stored in `pgserver_data/`.

## Environment Variables

Create `.env` from `.env.example` or export directly:

### Database (Required unless `USE_EMBEDDED_DB`)
| Variable | Default | Description |
|----------|---------|-------------|
| `POSTGRES_HOST` | `localhost` | Postgres host |
| `POSTGRES_PORT` | `5432` | Postgres port |
| `POSTGRES_DB` | `pkos` | Database name |
| `POSTGRES_USER` | `postgres` | Database user |
| `POSTGRES_PASSWORD` | `postgres` | Database password |
| `USE_EMBEDDED_DB` | unset | Set `true` for embedded PG |

### Server
| Variable | Default | Description |
|----------|---------|-------------|
| `PKOS_DJANGO_SECRET_KEY` | `!secret` | **Change in production!** |
| `PKOS_DOMAIN` | unset | Custom domain (e.g., `pkos.example.com`) |
| `PKOS_ALLOWED_DOMAIN` | unset | Internal host for reverse proxy |
| `PKOS_NO_HTTPS` | unset | Set `true` for HTTP on localhost |
| `PKOS_ADMIN_EMAIL` | unset | Admin user for `/server/admin` |
| `PKOS_ADMIN_PASSWORD` | unset | Admin password |
| `PKOS_DEBUG` | unset | Set `true` for debug logging |
| `PKOS_TELEMETRY_DISABLE` | unset | Set `true` to disable telemetry |

### Chat Providers (Optional — Ollama used by default)
| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | unset | OpenAI API key |
| `ANTHROPIC_API_KEY` | unset | Anthropic API key |
| `GEMINI_API_KEY` | unset | Google Gemini API key |
| `OPENAI_BASE_URL` | unset | OpenAI-compatible endpoint (vLLM, LM Studio) |
| `PKOS_OLLAMA_BASE_URL` | `http://localhost:11434/v1` | Ollama endpoint |
| `PKOS_OLLAMA_CHAT_MODEL` | `qwen3:8b` | Default Ollama model |
| `PKOS_OLLAMA_DISABLE` | unset | Set `true` to disable auto-Ollama |
| `PKOS_DEFAULT_CHAT_MODEL` | unset | Override server default model by name |

### Telegram Bot (Optional)
| Variable | Default | Description |
|----------|---------|-------------|
| `PKOS_TELEGRAM_BOT_TOKEN` | unset | Bot token from @BotFather |
| `PKOS_TELEGRAM_ALLOWED_CHAT_IDS` | unset | Comma-separated allowlist |

### Email (Optional)
| Variable | Default | Description |
|----------|---------|-------------|
| `RESEND_API_KEY` | unset | For automations & feedback emails |

## First Boot Behavior

On first run with `--anonymous-mode --non-interactive`:

1. **Django migrations** applied (101 migrations)
2. **Static files** collected
3. **Admin user** created from `PKOS_ADMIN_EMAIL`/`PKOS_ADMIN_PASSWORD`
4. **Default user** created (`default@example.com`)
5. **Chat provider seeded:**
   - If cloud API key set → creates provider + default models
   - Else → creates **Ollama** provider at `PKOS_OLLAMA_BASE_URL` with model `PKOS_OLLAMA_CHAT_MODEL`
   - If `OPENAI_BASE_URL` set → syncs models from that endpoint
6. **Default agent** created ("PKOS" with default chat model)
7. **Background scheduler** started
8. **Telegram bot** polling started (if token set)
9. **Embedding model** downloaded from HuggingFace (`thenlper/gte-small` + cross-encoder) — **first run only**
10. Server ready on `:42110`

## Ollama Setup (Local LLM)

```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Pull a model
ollama pull qwen3:8b

# PKOS auto-detects at http://localhost:11434/v1
# Customize:
export PKOS_OLLAMA_BASE_URL=http://localhost:11434/v1
export PKOS_OLLAMA_CHAT_MODEL=qwen3:8b
```

**Recommended models:** `qwen3:8b`, `llama3.1:8b`, `gemma2:9b`, `phi3:14b`

## Production Deployment

### Gunicorn (Recommended)
```bash
# Install prod dependencies
uv sync --extra prod

# Run with 4 workers
gunicorn pkos.main:app \
  -w 4 \
  -k uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:42110 \
  --timeout 300 \
  --access-logfile - \
  --error-logfile -
```

### Reverse Proxy (Caddy — Automatic HTTPS)
```caddy
pkos.example.com {
    reverse_proxy localhost:42110
}
```

### Reverse Proxy (nginx)
```nginx
server {
    listen 443 ssl;
    server_name pkos.example.com;

    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    location / {
        proxy_pass http://localhost:42110;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 300s;
        proxy_send_timeout 300s;
    }
}
```

### Docker (Example)
```dockerfile
FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN pip install uv && uv sync --extra prod --frozen

COPY src/ ./src/
ENV PYTHONPATH=/app/src

EXPOSE 42110
CMD ["gunicorn", "pkos.main:app", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:42110"]
```

## Development

### Run Tests
```bash
# Requires PostgreSQL + pgvector
uv run pytest

# Parallel
uv run pytest -n auto
```

### Lint & Format
```bash
uv run ruff check src/pkos
uv run ruff format src/pkos
```

### Type Check
```bash
uv run mypy
```

### Django Management Commands
```bash
uv run pkos.manage migrate
uv run pkos.manage createsuperuser
uv run pkos.manage shell
```

### Custom Management Commands
```bash
# In src/pkos/database/management/commands/
uv run pkos.manage change_default_model
uv run pkos.manage delete_orphaned_fileobjects
uv run pkos.manage manage_memories
```

## Content Sources

### Computer (File Upload)
- Web UI: Settings → Content → Upload
- API: `PUT /api/content` with multipart files
- Supported: `.md`, `.org`, `.pdf`, `.docx`, `.txt`, images (`.png`, `.jpg`, etc.)

### GitHub
- Web UI: Settings → Content → GitHub
- API: `POST /api/content/github` with PAT token + repos
- Indexes: Markdown, code files from specified repos/branches

### Instagram
- Requires: `pip install yt-dlp`
- Web UI: Settings → Content → Instagram
- API: `POST /api/content/instagram` with URLs
- Indexes: Captions, transcripts (via yt-dlp)

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `pgvector` extension missing | `psql -d pkos -c "CREATE EXTENSION vector;"` |
| Port 42110 in use | Change `--port` or kill existing process |
| Ollama connection refused | Start Ollama: `ollama serve` |
| Embedding model download fails | Check internet, retry (resumes automatically) |
| `ModuleNotFoundError: pkos` | Run `uv sync --all-extras` |
| Migration errors | `uv run pkos.manage migrate --fake-initial` |
| Permission denied on static files | `chmod -R 755 src/pkos/static` |

## Logs

- **Console:** Rich-formatted logs (INFO default, DEBUG with `-v`)
- **File:** `~/.pkos/logs/pkos.log` (DEBUG level)
- **Django:** Standard Django logging via `logging` config

## Backup

```bash
# Database
pg_dump pkos > pkos_backup_$(date +%Y%m%d).sql

# Embedded PG data
tar -czf pgserver_data_backup_$(date +%Y%m%d).tar.gz pgserver_data/

# Uploaded files (if not in DB)
tar -czf uploads_backup_$(date +%Y%m%d).tar.gz ~/.pkos/uploads/
```

## Upgrading

```bash
git pull
uv sync --all-extras
uv run pkos --anonymous-mode --non-interactive
# Migrations apply automatically on startup
```