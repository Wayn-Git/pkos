# Migration report: Khoj → PKOS

Date: July 2026
Source: [khoj](https://github.com/khoj-ai/khoj) (upstream monorepo)
Destination: `pkos` (standalone personal knowledge OS)

## 1. What this project is

PKOS is a single-user, self-hosted personal knowledge OS extracted from the
Khoj codebase. It keeps the core loop — capture content (files, GitHub,
Instagram), index it into a searchable database, and chat with it through
local or cloud LLMs — and drops every feature that requires a hosted
multi-tenant service or third-party SaaS.

## 2. What was removed

| Feature | Upstream locations | Why removed |
|---|---|---|
| Operator / Terrarium / E2B sandbox | `operator/`, `tools`, Terrarium client | Requires hosted sandbox SaaS |
| Image generation (DALL-E) | `processor/conversation` image-gen, `image_send` tool | External paid API, needs Slack |
| Speech (input/output, OpenAI TTS) | `processor/speech/` | External paid API |
| Notion integration | `processor/content/notion/` | External SaaS OAuth |
| GitHub automation (GHA) | `processor/content/github/` automation | Hosted CI infra |
| WhatsApp / Twilio | `twilio` client, WhatsApp router, `client_android` | External SaaS |
| OAuth / Google auth | `google_oauth`, auth manager | Multi-tenant identity infra |
| Stripe billing | `billing`, Stripe clients | Hosted SaaS only |
| Webhooks / share links | `share`, webhook routers | Cloud-only features |
| Scheduler / user automations | `automation` scheduler | Postgres job infrastructure |
| Multi-user & orgs | `multi_tenant`, `Organization`, org-scoped models | Single-user by design |
| External content adapters | Gmail, Google Calendar, WhatsApp chat exports, Slack | SaaS connectors |
| Web upload of audio/video transcripts | `upload` speech extras | Depends on speech stack |
| Agent flow (DAG tool), voice, email channels | `processor/agent`, email agents | Split-brain AI + messaging infra |
| CLI app (`khoj/__main__`) | `src/khoj/__main__.py` | Non-server entry, replaced by the installed `pkos` console script |

All routing, models, migrations, and docs referencing the removed features were
excised or rewritten (`pkos` imports, `PKOS_` env vars, package rename).

## 3. What was added (PSOK features)

1. **Telegram bot** — `src/pkos/routers/telegram_bot.py`. Long-polls the Bot API
   every 3 s when `PKOS_TELEGRAM_BOT_TOKEN` is set; `/start` greeting, all other
   messages answered by the full chat pipeline (documents, online search,
   memories). Per-chat conversation history; optional allowlist via
   `PKOS_TELEGRAM_ALLOWED_CHAT_IDS`.
2. **Instagram loader** — `src/pkos/processor/content/instagram/`. `GET/POST/DELETE
   /api/content/instagram` indexes post/reel captions and transcripts
   (optional `yt-dlp`), stored alongside other content entries.
3. **Obsidian export** — `GET /api/chat/export/obsidian` (zip of all
   conversations rendered as Obsidian-flavored Markdown, `pkos-obsidian-export.zip`)
   and `GET /api/chat/export/obsidian/{conversation_id}` (single conversation).
   Implemented in `src/pkos/routers/api_chat.py`; no Obsidian-specific content
   processor is needed. The Obsidian desktop app is also allow-listed as a CORS
   origin (`app://obsidian.md`).
4. **Ollama default provider** — `src/pkos/processor/conversation/openai/utils.py`
   + `initialization` seeding. On first boot with no cloud key, an `Ollama`
   provider (OpenAI-compatible) pointing at `PKOS_OLLAMA_BASE_URL`
   (`http://localhost:11434/v1`) with model `PKOS_OLLAMA_CHAT_MODEL`
   (`qwen3:8b`) is created automatically. Custom OpenAI-compatible endpoints
   (vLLM, LM Studio) sync their models on boot.

## 4. Verification performed

- `python3 -m compileall src/pkos` — all modules compile.
- `pyproject.toml` parses as valid TOML; `uv sync` resolves the dependency set.
- Meta-test harness (absence- & presence-checks) was run during the extraction
  against the renamed tree: no `khoj` imports or packaging references remain in
  runtime code (`src/pkos`), all `KHOJ_` env vars were renamed to `PKOS_`, and
  no imports of removed packages survive. Deliberately kept: the `KhojUser`
  Django model (table name is a migration-level concern) and the lantern icon
  asset filenames in the built web client.
- **Full boot verified with embedded Postgres** (`USE_EMBEDDED_DB=true`): all
  101 Django migrations apply cleanly, admin user is created from env vars, the
  Ollama provider seeds automatically (`qwen3:8b` set as default chat model),
  and the schedule leader/background scheduler start. First boot pauses after
  that to download the embedding model from HuggingFace, then serves on
  `:42110`.
- **Fixed during verification**: `ToolCall` (dataclass used by the
  anthropic/google/openai chat providers) was dropped during extraction and is
  restored in `processor/conversation/utils.py`. Leftover runtime branding
  (`state.khoj_version` → `state.pkos_version`, `khoj-obsidian-export.zip` →
  `pkos-obsidian-export.zip`) renamed.
- `tests/` and `documentation/` from upstream are not copied over (deferred to
  a later migration step); the server itself ships with the web client build
  at `src/pkos/interface/built/`.

## 5. Known gaps / deferred work

- **No test suite in repo yet** — upstream `tests/` was not carried over.
  Priority: port the meta-tests into `tests/`, then restore unit tests for the
  adapters layer.
- **Ollama cloud support** — upstream routes Ollama through `opencode`-style
  cloud management; here it is direct. `PKOS_OLLAMA_DISABLE=true` turns the
  auto-provisioning off.
- **New docs** — `docs/setup.md` (adapted from upstream setup guide) and
  `docs/dependency-tree.md` (generated) are in place; `docs/` from upstream was
  not ported.
- **Static web client** — built client is included; rebuilding from
  `src/interface/web` (Bun) is a dev-machine task, not a server task.
- **E2E smoke test against Postgres** — partially done: verified with embedded
  Postgres up through scheduler start (see §4); the remaining step is letting
  the HuggingFace embedding model download finish and sending a test chat
  against a live Ollama instance.

## 6. File inventory (July 2026)

- 200 Python files, ~25,900 lines under `src/pkos/`.
- Repo layout: `src/pkos/` (server, incl. `routers/telegram_bot.py`,
  `processor/content/instagram/`), `src/interface/` (web client sources),
  `scripts/` (dev helpers), `docs/`, `pyproject.toml` (`[project.scripts]
  pkos = "pkos.main:run"`), `pytest.ini`, `.env.example`, `LICENSE`, `README.md`.
