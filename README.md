# PKOS — Personal Knowledge Operating System

> **Capture everything once. Find anything instantly.**

A self-hosted, local-first personal knowledge management system that continuously ingests information from your digital life, processes it with local AI, and makes it queryable through natural language — all while keeping your data on your hardware.

---

## The Problem

Your knowledge is scattered everywhere:
- **Instagram reels** with valuable insights you'll never find again
- **Gmail newsletters** buried in promotions
- **GitHub repos** you starred but never explored
- **WhatsApp PDFs** from study groups
- **Calendar events** that hold context about your projects
- **Browser tabs** pinned for "later" (which never comes)

You don't need another note-taking app. You need a **knowledge operating system** that captures, processes, connects, and surfaces this information automatically.

---

## The PKOS Solution

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                            PKOS ARCHITECTURE                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌─────────────────┐     ┌──────────────────┐     ┌────────────────────┐   │
│  │  INGESTION      │────▶│  KNOWLEDGE BASE  │◀───▶│  ACTION LAYER      │   │
│  │  (Pull)         │     │  (Khoj + pgvector)│     │  (Pipali + MCP)    │   │
│  └─────────────────┘     └──────────────────┘     └────────────────────┘   │
│         │                       │                       │                   │
│         ▼                       ▼                       ▼                   │
│  ┌─────────────────┐     ┌──────────────────┐     ┌────────────────────┐   │
│  • Instagram/     │     • Semantic search  │     • Send emails       │   │
│    Telegram       │     • Grounded chat    │     • Create events     │   │
│  • Gmail/Cal      │     • Long-term memory │     • Browse web        │   │
│  • GitHub/Notion  │     • Obsidian sync    │     • Run code          │   │
│  • Files/WhatsApp │     • Automations      │     • Post content      │   │
│  └─────────────────┘     └──────────────────┘     └────────────────────┘   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Core Capabilities

| Capability | Description |
|------------|-------------|
| **🔍 Semantic Search** | Natural language queries over all your content with citations |
| **💬 Chat with Knowledge** | Ask questions, get grounded answers with source references |
| **📥 Universal Ingestion** | Instagram, Gmail, Calendar, GitHub, Notion, WhatsApp, Files, Web |
| **🤖 Autonomous Actions** | Send emails, create calendar events, browse, run code via MCP |
| **📝 Markdown-First** | Every resource → editable `.md` in your Obsidian vault |
| **🧠 Long-term Memory** | Concepts persist across conversations and sources |
| **⚡ Local-First AI** | Ollama by default; cloud APIs optional |
| **🔄 Automations** | Daily digests, weekly summaries, scheduled KB maintenance |

---

## Supported Input Sources

| Source | Method | Status |
|--------|--------|--------|
| **Files** | Drag-drop / directory watch | ✅ Built (Khoj) |
| **GitHub** | PAT / OAuth → repos, code, issues, PRs | ✅ Built (Khoj) |
| **Notion** | OAuth → workspaces, pages | ✅ Built (Khoj) |
| **WhatsApp** | Share to bot → PDFs, links, images | ✅ Built (Khoj) |
| **Web Pages** | URL / extension → crawl → markdown | ✅ Built (Khoj) |
| **Gmail** | OAuth → newsletters, attachments | 🔄 Via MCP |
| **Google Calendar** | OAuth → events, deadlines | 🔄 Via MCP |
| **Instagram** | Telegram bot share → reels | 🔄 Custom MCP |
| **Browser** | Extension / CDP → history, bookmarks | 🔄 Via MCP |

---

## Processing Pipeline (Every Resource)

```
Input (URL, file, email, reel)
       │
       ▼
┌──────────────────┐
│ Content Detection │  (Instagram? PDF? Email? GitHub?)
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ Specialized Loader│  (yt-dlp, Gmail API, GitHub API, Docling, Crawl4AI)
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ Text Extraction  │  (OCR, transcript, raw text, markdown)
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ Cleaning + Chunk │  (LangChain splitters, deduplication)
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ Embedding Gen    │  (Local sentence-transformers → pgvector)
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ LLM Analysis     │  (Summary, tags, topics, difficulty, related, actions)
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ Storage          │  → pgvector (search) + Obsidian .md (source of truth)
└──────────────────┘
```

---

## AI Analysis Output (Per Resource)

Every ingested resource gets structured metadata:

```yaml
# Generated frontmatter in Obsidian
---
title: "Understanding RAG Architecture"
source: "instagram"
source_url: "https://instagram.com/reel/..."
tags: [AI, RAG, Vector-Database, Tutorial]
topics: [Retrieval-Augmented Generation, Embeddings, pgvector]
difficulty: "intermediate"
summary: |
  Explains RAG architecture with three components: retrieval,
  augmentation, generation. Covers vector databases (pgvector,
  Pinecone), embedding models, and chunking strategies.
saved: 2026-08-15
related_resources:
  - "github.com/user/rag-tutorial"
  - "newsletter:ai-weekly-2026-08"
action_items:
  - "Try pgvector with Django"
  - "Compare embedding models"
---
```

---

## Knowledge Graph Vision

Instead of isolated notes, everything connects:

```
RAG Architecture
├── GitHub Repo: rag-tutorial
├── Instagram Reel: @ai_explained "RAG in 60s"
├── YouTube: "Building RAG with LlamaIndex"
├── Research Paper: "REALM: Retrieval-Augmented LM"
├── Newsletter: AI Weekly #247
├── Personal Notes: "RAG chunking strategies"
└── Calendar: "RAG workshop - Aug 20"
```

**Future:** Visual graph in Obsidian (Graph View) showing these relationships.

---

## Tech Stack

| Layer | Technology | Why |
|-------|------------|-----|
| **API** | FastAPI | Async, OpenAPI, WebSocket streaming |
| **Database** | PostgreSQL 16 + pgvector | Mature, ACID, native vector ops |
| **Embeddings** | sentence-transformers (local) | No API costs, multilingual, fast |
| **Reranking** | CrossEncoder (local) | Precision boost for search |
| **LLM** | Ollama (Qwen3/Gemma/Llama) | Local-first, private, no API keys |
| **Search** | SearXNG / Serper / Exa | Web fallback when KB insufficient |
| **Ingestion** | Khoj adapters + custom MCP | Proven pipeline + extensible protocol |
| **Actions** | Pipali agent + MCP servers | Universal tool protocol |
| **Automation** | APScheduler + n8n | Cron + visual workflow builder |
| **Frontend** | Next.js (React) + Obsidian | Chat UI + markdown vault |
| **Containerization** | Docker Compose | One-command deploy |
| **Reverse Proxy** | Caddy | Auto-HTTPS, simple config |

---

## Project Structure

```
pkos/
├── backend/                 # FastAPI + Khoj core + MCP client
│   ├── main.py             # App entry point
│   ├── api.py              # REST endpoints (/chat, /ingest, /search)
│   ├── mcp.py              # MCP client manager (from Pipali)
│   ├── db.py               # pgvector connection (Khoj schema)
│   ├── ingestion/          # Source-specific ingestors
│   │   ├── gmail.py
│   │   ├── calendar.py
│   │   ├── instagram.py
│   │   └── telegram_bot.py
│   ├── agents/             # Action agent (Pipali-style)
│   │   ├── action_agent.py
│   │   └── tools/
│   ├── sync/               # Obsidian vault sync
│   │   └── obsidian_sync.py
│   └── automations/        # Scheduled jobs
│       └── scheduler.py
├── frontend/               # Next.js chat UI
│   ├── src/
│   └── package.json
├── mcp-servers/            # Custom MCP servers
│   └── instagram/          # Instagram private API wrapper
├── docker-compose.yml      # Full stack
├── ANALYSIS.md             # Architecture analysis
└── README.md               # This file
```

---

## Quick Start

### Prerequisites
- Docker + Docker Compose
- Ollama running locally (`ollama serve`)
- (Optional) API keys for: Serper, Exa, GitHub, Google OAuth

### 1. Clone & Configure
```bash
git clone https://github.com/yourusername/pkos
cd pkos
cp .env.example .env
# Edit .env with your tokens
```

### 2. Start Stack
```bash
docker-compose up -d
# Starts: Postgres+pgvector, SearXNG, Terrarium, PKOS API, Frontend
```

### 3. Configure Ollama (Default LLM)
```bash
ollama pull qwen3:30b
ollama pull nomic-embed-text
```

### 4. Connect Your Accounts
1. Open `http://localhost:3000/settings`
2. Add GitHub PAT, Google OAuth (Gmail/Calendar), Instagram session
3. Configure Obsidian vault path

### 5. Start Ingesting
- **Files**: Drag-drop in web UI or drop in `~/PKOS/inbox/`
- **Instagram**: Share reel → Telegram `@pkos_bot`
- **WhatsApp**: Forward to PKOS contact
- **GitHub**: Click "Sync" in settings
- **Gmail/Calendar**: Auto-sync on schedule

### 6. Chat & Search
```
http://localhost:3000  → Chat interface
http://localhost:8000/api/search  → REST search
```

---

## Configuration

### Environment Variables (`.env`)

```bash
# Database
DATABASE_URL=postgresql://pkos:password@db:5432/pkos
USE_EMBEDDED_DB=false

# Local AI (Ollama)
OLLAMA_BASE_URL=http://host.docker.internal:11434
OLLAMA_CHAT_MODEL=qwen3:30b
OLLAMA_EMBED_MODEL=nomic-embed-text

# Web Search (optional)
SERPER_DEV_API_KEY=
EXA_API_KEY=
SEARXNG_URL=http://searxng:8080

# GitHub
GITHUB_TOKEN=

# Google (Gmail + Calendar)
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GOOGLE_REFRESH_TOKEN=

# Instagram (custom MCP)
INSTAGRAM_SESSION_ID=

# Obsidian
OBSIDIAN_VAULT_PATH=/home/user/Obsidian/PKOS

# Code Sandbox
TERRARIUM_URL=http://terrarium:8000
# or
E2B_API_KEY=
```

---

## Architecture Decisions

### Why Khoj + Pipali Hybrid?

| Need | Solution | Rationale |
|------|----------|-----------|
| Mature RAG pipeline | **Khoj** | 3+ years of ingestion, search, chat, automations |
| Universal tool protocol | **Pipali MCP** | Connect any service via stdio/HTTP MCP servers |
| Markdown-first vault | **Custom sync** | PKOS differentiator — Obsidian as source of truth |
| Local-first AI | **Ollama + Khoj config** | Embeddings already local; chat models configurable |
| Extensible ingestion | **Khoj adapter pattern** | Add new sources without touching core |

### Why Not [Alternative]?

| Alternative | Reason |
|-------------|--------|
| **Raw LlamaIndex/LangChain** | Reinvents ingestion, search, chat, auth, scheduling |
| **Obsidian plugins only** | No server-side processing, no web search, no automations |
| **Commercial (Notion AI, Mem, etc.)** | Cloud, subscription, no local-first, data leaves your machine |
| **Khoj alone** | No Gmail/Calendar/Instagram, no actions, no Obsidian write |
| **Pipali alone** | No knowledge base, no semantic search, no document ingestion |

---

## Roadmap

### Phase 1: Foundation ✅ (In Progress)
- [x] Khoj core embedded in FastAPI
- [x] pgvector schema + search
- [x] MCP client manager (from Pipali)
- [ ] Ollama default configuration

### Phase 2: Missing Ingestion (Next)
- [ ] Instagram MCP server + Telegram bot
- [ ] Gmail MCP ingestion (newsletters → KB)
- [ ] Calendar MCP ingestion (events → KB)
- [ ] Browser extension (save to PKOS)

### Phase 3: PKOS Differentiators
- [ ] Obsidian vault sync (bidirectional)
- [ ] Knowledge graph (relationships table + viz)
- [ ] Structured metadata on Entry (tags, summary, topics)
- [ ] Processing queue (async video/OCR)

### Phase 4: Intelligence Layer
- [ ] Daily digest automation (KB query → email)
- [ ] Weekly summary (progress, topics, recommendations)
- [ ] Study assistant (flashcards, quiz, spaced repetition)
- [ ] Recommendation engine (based on saved resources)

### Phase 5: Polish
- [ ] Next.js frontend with streaming chat
- [ ] Mobile PWA
- [ ] One-click installer script
- [ ] Comprehensive docs

---

## Contributing

PKOS is **open source, single-user, local-first**. Contributions welcome for:

- New MCP server integrations
- Ingestion adapters for new sources
- Obsidian sync improvements
- Local model benchmarks
- UI/UX enhancements

See `CONTRIBUTING.md` for guidelines.

---

## License

MIT License — Use freely, modify, self-host.

---

## Acknowledgments

Built on the shoulders of giants:

- **[Khoj](https://github.com/khoj-ai/khoj)** — RAG engine, ingestion pipeline, search, chat, automations
- **[Pipali](https://github.com/pipali-ai/pipali)** — MCP client, agent framework, tool ecosystem
- **[Ollama](https://ollama.ai)** — Local LLM runtime
- **[pgvector](https://github.com/pgvector/pgvector)** — Vector search in Postgres
- **[Obsidian](https://obsidian.md)** — The best markdown knowledge base

---

## Links

- **Architecture Analysis**: [`ANALYSIS.md`](ANALYSIS.md)
- **Vision Doc**: [`PSOK/CoreIdea.md`](PSOK/CoreIdea.md)
- **Gap Analysis**: [`PSOK/PKOS-vs-Khoj.md`](PSOK/PKOS-vs-Khoj.md)
- **Upstream Khoj**: `https://github.com/khoj-ai/khoj`
- **Upstream Pipali**: `https://github.com/pipali-ai/pipali`

---

**PKOS** — *Your knowledge, your hardware, your rules.*