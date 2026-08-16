# PKOS Architecture Analysis: Khoj + Pipali Hybrid Strategy

**Date:** 2026-08-16  
**Author:** Jcode Analysis  
**Project:** PKOS (Personal Knowledge OS) - `/home/wayne/Documents/GitHub/pkos`

---

## Executive Summary

This analysis examines three codebases to architect PKOS as a **hybrid system** combining:
- **Khoj** → Mature RAG knowledge base (storage, search, chat, ingestion pipelines)
- **Pipali** → MCP-enabled autonomous agent (actions, browser automation, extensible tools)
- **Your PKOS Vision** → Local-first, markdown/Obsidian-native, multi-source ingestion

**Core Insight:** Khoj and Pipali are complementary, not competitive. Khoj excels at **knowledge accumulation** (RAG), Pipali excels at **knowledge actuation** (MCP tools). PKOS needs both.

---

## Table of Contents

1. [Khoj Deep Dive](#1-khoj-deep-dive)
2. [Pipali Deep Dive](#2-pipali-deep-dive)
3. [PKOS Vision Analysis](#3-pkos-vision-analysis)
4. [Gap Analysis: Khoj vs PKOS Requirements](#4-gap-analysis-khoj-vs-pkos-requirements)
5. [Unified Architecture](#5-unified-architecture)
6. [Component Mapping: What to Use From Where](#6-component-mapping-what-to-use-from-where)
7. [MCP Server Strategy for Missing Integrations](#7-mcp-server-strategy-for-missing-integrations)
8. [Implementation Phases](#8-implementation-phases)
9. [Current PKOS Backend: Keep vs Replace](#9-current-pkos-backend-keep-vs-replace)
10. [MCP Server Deployment](#10-mcp-server-deployment)
11. [Final Hybrid Architecture Summary](#11-final-hybrid-architecture-summary)

---

## 1. Khoj Deep Dive

### 1.1 What Khoj IS

| Capability | Status | Details |
|------------|--------|---------|
| **RAG Knowledge Base** | ✅ Core | pgvector + PostgreSQL, bi-encoder + cross-encoder reranking |
| **Semantic Search** | ✅ Built | Hybrid search (semantic + keyword), file/date/type filters |
| **Chat over KB** | ✅ Built | Grounded answers with citations, streaming WebSocket |
| **Data Ingestion** | ✅ Pipeline | `processor/content/*_to_entries.py` adapter pattern |
| **Supported Sources** | ✅ Multiple | Files (PDF, MD, Org, DOCX), GitHub, Notion, WhatsApp, Web |
| **Automations** | ✅ Built | Cron-scheduled queries → email delivery |
| **Memories** | ✅ Built | Long-term `UserMemory` extracted from conversations |
| **Agents** | ✅ Built | Custom personas with tool access (online, notes, code, webpage) |
| **Local AI** | 🟡 Configurable | OpenAI-compatible endpoints (Ollama works via config) |
| **Obsidian Plugin** | ✅ Exists | **Read-only** (queries Khoj from Obsidian) |
| **Self-hosted Stack** | ✅ Docker | Postgres+pgvector, SearXNG, Terrarium sandbox |

### 1.2 What Khoj is NOT

| Missing | Impact for PKOS |
|---------|-----------------|
| **Gmail/Calendar/Instagram** | ❌ No email, calendar, or social media ingestion |
| **Bidirectional Obsidian Sync** | ❌ Plugin only reads from Khoj; doesn't write `.md` to vault |
| **MCP / Tool Extensibility** | ❌ Fixed tool set, no protocol for external tools |
| **Browser Automation** | ⚠️ Experimental "Operator" only (containerized, Anthropic-only) |
| **Action Execution** | ❌ Can search/read, cannot send email, create events, post |

### 1.3 Khoj Architecture Highlights

```
src/khoj/
├── database/
│   ├── models/__init__.py      # Single file: all Django + Pydantic models
│   │   ├── Entry               # Chunk with embedding, source, metadata
│   │   ├── Conversation        # Chat log (JSON validated vs ChatMessageModel)
│   │   ├── UserMemory          # Long-term memory with embeddings
│   │   ├── NotionConfig        # Notion OAuth token
│   │   ├── GithubConfig        # GitHub PAT + repo configs
│   │   └── SearchModelConfig   # Bi-encoder/cross-encoder config
│   └── adapters/__init__.py    # ALL DB access here (sync + async)
├── processor/
│   ├── content/                # Ingestion adapters (extensible pattern)
│   │   ├── github_to_entries.py
│   │   ├── notion_to_entries.py
│   │   ├── pdf_to_entries.py
│   │   └── ...
│   ├── conversation/           # LLM providers (OpenAI, Anthropic, Google)
│   ├── operator/               # Experimental browser automation
│   └── tools/                  # Online search, code execution, MCP client
└── routers/
    ├── api_chat.py             # Chat director
    ├── api_content.py          # Ingestion endpoints
    └── api_automation.py       # Scheduled automations
```

**Key Design Principle:** All database access through `database/adapters/` — extend adapters, not models.

---

## 2. Pipali Deep Dive

### 2.1 What Pipali IS

| Capability | Status | Details |
|------------|--------|---------|
| **MCP Client** | ✅ Core | Connects to stdio/HTTP MCP servers, exposes tools to agent |
| **Autonomous Agent** | ✅ Core | LangChain-style agent with tool calling, confirmation system |
| **Tool Ecosystem** | ✅ Extensible | Shell, file ops, web search, code exec, browser (via MCP) |
| **Browser Automation** | ✅ MCP | `chrome-browser` MCP server (CDP) — navigate, click, screenshot |
| **Code Execution** | ✅ Built | Terrarium/E2B sandboxes + local shell (sandboxed) |
| **Automations** | ✅ Built | Cron + file-watch triggers → agent runs → email results |
| **Skills System** | ✅ Built | Prompt/tool bundles (`introspect`, `document-creator`, `skill-creator`) |
| **Confirmation UI** | ✅ Built | Per-server confirmation modes (always/unsafe_only/never) |
| **Email (Outbound)** | ✅ Built | Send via Pipali Platform API |
| **Delegation** | ✅ Built | Agent can spawn sub-tasks with separate context |

### 2.2 What Pipali is NOT

| Missing | Impact for PKOS |
|---------|-----------------|
| **Knowledge Base / RAG** | ❌ No pgvector, no semantic search, no document ingestion |
| **Data Ingestion Pipelines** | ❌ Only local files, no Notion/GitHub/WhatsApp sync |
| **Gmail/Calendar/Instagram** | ❌ No built-in — **only via MCP servers** |
| **Obsidian Integration** | ❌ None |
| **Memories / Long-term KB** | ❌ Only conversation-scoped context |

### 2.3 Pipali Architecture Highlights

```
src/server/
├── processor/
│   ├── actor/                    # Individual tools (16 built-in)
│   │   ├── search_web.ts         # Serper, Exa, Platform
│   │   ├── read_webpage.ts       # Direct, Firecrawl, Olostep, Exa
│   │   ├── shell_command.ts      # Sandboxed bash
│   │   ├── read_file.ts / write_file.ts / edit_file.ts
│   │   ├── grep_files.ts / list_files.ts
│   │   ├── generate_image.ts
│   │   ├── email_user.ts         # Outbound only via Platform
│   │   └── delegate_task.ts      # Spawn sub-agents
│   ├── mcp/                      # MCP client + manager
│   │   ├── client.ts             # Stdio + SSE transport
│   │   ├── manager.ts            # Load/connect/reconnect servers
│   │   ├── oauth-provider.ts     # OAuth for HTTP MCP servers
│   │   └── types.ts
│   ├── conversation/             # LLM providers (ATIF format)
│   ├── director/                 # Agent orchestration + prompts
│   └── confirmation/             # User confirmation for unsafe ops
├── db/schema.ts                  # Drizzle ORM (Postgres)
│   ├── McpServer                 # Server config (stdio/HTTP, OAuth)
│   ├── WebSearchProvider         # Serper/Exa/Platform configs
│   ├── Automation                # Cron + file-watch triggers
│   └── SandboxSettings           # Seatbelt/bubblewrap config
└── routes/
    ├── api.ts                    # REST endpoints (/skills, /mcp/tools)
    └── ws/                       # WebSocket chat streaming
```

**Key Design Principle:** MCP = universal tool protocol. Any MCP server = instant agent capability.

---

## 3. PKOS Vision Analysis

### 3.1 From `/home/wayne/Documents/GitHub/pkos/README.md`

**Project Goal:** Single-user, self-hosted personal knowledge management system. No accounts, no cloud, no subscriptions.

**Core Capabilities Required:**
1. **Ingest knowledge** — Files (MD, Org, PDF, DOCX), WhatsApp, Gmail, Calendar, GitHub, Instagram
2. **Semantic search** — pgvector + local embeddings, cross-encoder reranking
3. **Chat with knowledge** — Grounded, cited answers + web search fallback
4. **Run locally by default** — Ollama for LLM, optional cloud APIs
5. **Automate & remember** — Scheduled tasks, long-term memory, custom agents

**Design Philosophy:**
- Single-user simplicity
- Local-first (Ollama default)
- Self-contained (embedded PostgreSQL option)
- Extensible agents (configurable tools/models)
- Streaming-first (WebSocket)
- Grounded answers (citations)
- Minimal dependencies (removed Notion, Slack, WhatsApp, Stripe from upstream Khoj)

### 3.2 From `PSOK/CoreIdea.md` — Detailed Requirements

#### Input Sources (Priority Order)
| Source | Method | Processing |
|--------|--------|------------|
| **Instagram Reels** | Share → Telegram Bot → Backend | yt-dlp download → transcript → summary → tags → embeddings → Obsidian |
| **WhatsApp Academic** | WhatsApp Web automation | Monitor chats → extract PDFs/images/links → same pipeline |
| **Gmail** | OAuth + Gmail API | Read emails → detect newsletters → download attachments → summarize |
| **GitHub** | PAT / OAuth | Repos, README, code, issues, PRs, releases |
| **Google Calendar** | OAuth | Events, deadlines, study schedule |
| **Browser** | Extension / automation | Download history, bookmarks, pinned tabs → crawl → markdown |

#### AI Processing Pipeline (Uniform for All Sources)
```
Input → Content Detection → Specialized Loader → Text Extraction → Cleaning
                                                    ↓
                                              Chunking → Embedding Generation
                                                    ↓
                                              LLM Analysis → Storage
```

**LLM Analysis Output per Resource:**
- Summary, Tags, Keywords, Difficulty, Topics
- Related Resources, Suggested Folder, Action Items

#### Knowledge Graph Vision
```
RAG
├── GitHub Repo
├── YouTube Video
├── Instagram Reel
├── Research Paper
├── Blog
└── Personal Notes
```

#### Obsidian Integration (PKOS Differentiator)
- **Markdown-first**: Every resource → editable `.md` with YAML frontmatter
- Obsidian = Source of Truth frontend
- Postgres = Search index only

#### Target API Endpoints
```
POST /ingest          POST /search
POST /summarize       POST /chat
POST /github          POST /gmail
POST /calendar        POST /instagram
POST /whatsapp        GET /resource/{id}
GET /related/{id}
```

#### Tech Stack (Planned)
| Layer | Technology |
|-------|------------|
| API | FastAPI |
| Database | PostgreSQL + pgvector |
| AI | Ollama (Qwen 3 / Gemma / Llama) |
| Automation | n8n |
| Knowledge Framework | LlamaIndex |
| OCR | Tesseract / PaddleOCR |
| PDF Parsing | Docling |
| Web Crawling | Crawl4AI |
| Frontend | Next.js |
| Vault | Obsidian |
| Containerization | Docker |

---

## 4. Gap Analysis: Khoj vs PKOS Requirements

*Source: `PSOK/PKOS-vs-Khoj.md`*

| # | PKOS Requirement | Khoj Status | Gap |
|---|------------------|-------------|-----|
| 1 | Semantic/keyword/hybrid search | ✅ Built | — |
| 2 | Content ingestion pipeline + router | ✅ Built | — |
| 3 | Chunking + embeddings | ✅ Built | — |
| 4 | LLM analysis (summary, tags, topics) | 🟡 Partial | No structured metadata fields on Entry |
| 5 | GitHub (repos, code, issues, PRs, releases) | 🟡 Partial | Only repos+code; no issues/PRs/releases |
| 6 | PDFs, office docs, markdown, images | ✅ Built | — |
| 7 | Web pages / articles | ✅ Built | — |
| 8 | WhatsApp academic capture | 🟡 Partial | Chat channel only, not ingestion pipeline |
| 9 | **Instagram reel capture** | ❌ Missing | **Must build** |
| 10 | **Telegram bot (share-to-save)** | ❌ Missing | **Must build** |
| 11 | **Gmail / newsletter ingestion** | ❌ Missing | **Must build** |
| 12 | **Google Calendar** | ❌ Missing | **Must build** |
| 13 | Browser extension / right-click save | ❌ Missing | Future |
| 14 | **Obsidian vault export (editable .md)** | ❌ Missing | **Biggest gap / PKOS differentiator** |
| 15 | Knowledge graph / relationships | 🟡 Partial | UserMemory only, no relationship table |
| 16 | AI chat over entire KB | ✅ Built | — |
| 17 | Automations / daily digest / weekly summary | 🟡 Partial | Scheduler exists; content logic needed |
| 18 | Study assistant (flashcards, quiz) | ❌ Missing | Future |
| 19 | Recommendation engine | ❌ Missing | Future |
| 20 | Duplicate detection | ✅ Built | Hashing on FileObject/Entry |
| 21 | Processing queue | 🟡 Partial | Sync on upload; needs async queue |
| 22 | Local AI only (Ollama default) | 🟡 Partial | Configurable but not default |
| 23 | n8n automation | ➖ Different | APScheduler + leader election instead |
| 24 | LlamaIndex framework | ➖ Different | Custom indexing — equivalent |
| 25 | Postgres + pgvector, FastAPI, Docker | ✅ Built | Identical stack |
| 26 | Obsidian as frontend | 🟡 Partial | Plugin reads from Khoj, not writes to vault |

### High-Impact Must-Build (Ordered)
1. **Instagram + Telegram capture** — New content source + bot channel
2. **Obsidian vault export sync** — Markdown-first output (PKOS differentiator)
3. **Local-AI default (Ollama)** — Low code, high impact
4. **Gmail + Calendar ingestion** — Same adapter pattern
5. **Knowledge graph + resource metadata** — Relationships + structured tags
6. **Explicit processing queue** — Async video download, OCR
7. **OCR for images** — Tesseract/PaddleOCR processor

---

## 5. Unified Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           PKOS (Your Project)                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌──────────────────┐      ┌──────────────────┐      ┌──────────────────┐  │
│  │   INGESTION      │      │   KNOWLEDGE      │      │   ACTION         │  │
│  │   LAYER          │─────▶│   BASE (Khoj)    │◀─────│   LAYER (Pipali) │  │
│  └──────────────────┘      └──────────────────┘      └──────────────────┘  │
│           │                        │                        │               │
│           ▼                        ▼                        ▼               │
│  ┌──────────────────┐      ┌──────────────────┐      ┌──────────────────┐  │
│  • Instagram/Telegram        • pgvector + pg        • Gmail MCP          │
│  • Gmail/Newsletters         • Semantic search      • Calendar MCP       │
│  • GitHub/Notion             • Chat over KB         • Instagram MCP      │
│  • Calendar/Files            • Memories             • Browser MCP        │
│  • Browser extension         • Obsidian export      • GitHub MCP         │
│  • WhatsApp                  • Automations          • Shell/Code MCP     │
│  └──────────────────┘      └──────────────────┘      └──────────────────┘  │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Data Flow

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐     ┌──────────────┐
│  EXTERNAL   │────▶│  INGESTION   │────▶│  KHOJ KB    │────▶│  OBSIDIAN    │
│  SOURCES    │     │  (MCP +      │     │  (pgvector) │     │  VAULT       │
│             │     │   Adapters)  │     │             │     │  (.md files) │
└─────────────┘     └──────────────┘     └─────────────┘     └──────────────┘
                           │                    │                    │
                           │                    ▼                    │
                           │           ┌─────────────┐              │
                           └──────────▶│  PIPALI     │◀─────────────┘
                                       │  AGENT      │   (Actions:
                                       │  (MCP tools)│    send email,
                                       └─────────────┘    create event,
                                                           browse, etc.)
```

---

## 6. Component Mapping: What to Use From Where

| PKOS Need | Source | How to Connect |
|-----------|--------|----------------|
| **Knowledge base storage + search** | **Khoj** | Use Khoj as-is: `Entry` chunks + pgvector + hybrid search + chat API |
| **Data ingestion (files, GitHub, Notion, WhatsApp)** | **Khoj** | Use Khoj's `processor/content/*_to_entries.py` adapters |
| **Instagram/Telegram capture** | **Build new** | Add Khoj content processor + Telegram bot webhook |
| **Gmail/Calendar ingestion** | **Pipali MCP** | Run Gmail/Calendar MCP servers → connect to Khoj via custom adapter |
| **Browser automation** | **Pipali MCP** | Use `chrome-browser` MCP server (CDP) |
| **Agent that can ACT (send email, create event, post)** | **Pipali** | Pipali agent + MCP tools = actions |
| **Automations (daily digest, weekly summary)** | **Both** | Khoj scheduler for KB queries; Pipali for action-based automations |
| **Obsidian vault export** | **Build on Khoj** | Sync job: `Entry` → markdown files with frontmatter |
| **Local-first AI (Ollama)** | **Khoj** | Configure Khoj's `ChatModel` → point to Ollama |

---

## 7. MCP Server Strategy for Missing Integrations

You need **these MCP servers** (run as stdio processes, managed by Pipali or your own MCP manager):

| Service | MCP Server Options | What It Gives You |
|---------|-------------------|-------------------|
| **Gmail** | `@gongrzhe/server-gmail-mcp`, `mcp-gmail` | `list_messages`, `get_message`, `send_email`, `search_messages`, `list_labels` |
| **Google Calendar** | `@cocal/mcp-google-calendar`, `mcp-calendar` | `list_events`, `create_event`, `update_event`, `delete_event`, `find_free_time` |
| **Instagram** | ❌ None public | **Build custom** (use `instagram-private-api` or `instagrapi` Python lib) |
| **GitHub** | `@modelcontextprotocol/server-github` | `search_repos`, `get_file_contents`, `create_issue`, `list_commits` |
| **Browser** | `@modelcontextprotocol/server-puppeteer` or `chrome-browser` | `navigate`, `click`, `screenshot`, `evaluate_script` |
| **Slack** | `@modelcontextprotocol/server-slack` | `post_message`, `list_channels`, `get_history` |
| **Notion** | `@modelcontextprotocol/server-notion` | `search_pages`, `get_page`, `create_page` |

**Your PKOS backend** can either:
1. **Use Pipali's MCP manager** — Connect to these servers, expose tools to Pipali agent for actions
2. **Build your own lightweight MCP client in Khoj** — Pull data into the knowledge base (ingestion)

---

## 8. Implementation Phases

### Phase 1: Knowledge Base Foundation (Week 1-2)
```python
# Embed Khoj's core in your FastAPI app
from khoj.database.adapters import EntryAdapters, ConversationAdapters
from khoj.database.models import Entry, SearchModelConfig
from khoj.processor.embeddings import generate_embeddings

# Your DB = Khoj's DB schema (pgvector + Entry table)
# Your search = Khoj's hybrid search
# Your chat = Khoj's /api/chat endpoint
```

**Deliverable**: Local RAG over files/GitHub/Notion with chat + search.

### Phase 2: MCP Ingestion Layer (Week 2-3)
```python
# mcp_ingestion.py - Pull data FROM external services INTO Khoj KB
class MCPIngestionManager:
    def __init__(self):
        self.clients = {}  # name -> MCP client session
    
    async def connect_server(self, name: str, command: str, args: list, env: dict):
        # StdIO MCP connection (like Pipali's mcp.py)
        ...
    
    async def ingest_gmail(self, query: str = "newer_than:7d"):
        tools = await self.call_tool("gmail", "search_messages", {"query": query})
        for msg in tools:
            content = await self.call_tool("gmail", "get_message", {"id": msg.id})
            # → Khoj EntryAdapters.aadd_entry(content, metadata={source: "gmail"})
    
    async def ingest_calendar(self, days_ahead: int = 30):
        events = await self.call_tool("calendar", "list_events", {
            "time_min": "now", "time_max": f"+{days_ahead}d"
        })
        for event in events:
            # → Khoj EntryAdapters.aadd_entry(...)
    
    async def ingest_instagram(self, reel_urls: list[str]):
        # Custom MCP server you build
        for url in reel_urls:
            data = await self.call_tool("instagram", "get_reel", {"url": url})
            # → Khoj EntryAdapters.aadd_entry(...)
```

**Deliverable**: Automated ingestion from Gmail, Calendar, Instagram → Khoj KB.

### Phase 3: Action Layer (Pipali Agent) (Week 3-4)
```python
# action_agent.py - Pipali-style agent that CAN DO THINGS
class PKOSActionAgent:
    def __init__(self):
        self.mcp_manager = MCPIngestionManager()  # Reuse connections
        self.agent = create_pipali_style_agent()  # LLM + MCP tools
    
    async def send_email(self, to: str, subject: str, body: str):
        return await self.mcp_manager.call_tool("gmail", "send_email", {...})
    
    async def create_calendar_event(self, title: str, start: str, end: str):
        return await self.mcp_manager.call_tool("calendar", "create_event", {...})
    
    async def post_instagram(self, caption: str, media_path: str):
        return await self.mcp_manager.call_tool("instagram", "post_reel", {...})
```

**Deliverable**: Agent that can act on your behalf (send emails, create events, etc.)

### Phase 4: Obsidian Sync + Automations (Week 4-5)
```python
# obsidian_sync.py - Khoj Entry → Markdown files
async def sync_to_obsidian(vault_path: str):
    entries = await EntryAdapters.aget_all_entries(user)
    for entry in entries:
        md = f"""---
title: {entry.heading}
source: {entry.file_source}
tags: {entry.metadata.get('tags', [])}
saved: {entry.created_at.date()}
---
# Summary
{entry.metadata.get('summary', '')}

# Original Link
{entry.url or entry.file_path}

# Content
{entry.compiled}

# Related Resources
{format_related(entry)}
"""
        write_file(f"{vault_path}/{entry.file_source}/{slugify(entry.heading)}.md", md)
```

**Deliverable**: Bidirectional Obsidian ↔ PKOS sync.

---

## 9. Current PKOS Backend: What to Keep vs Replace

| Current PKOS File | Verdict | Action |
|-------------------|---------|--------|
| `backend/main.py` | ✅ Keep | Thin FastAPI wrapper |
| `backend/api.py` | 🔄 Refactor | Replace LangChain agent with **Khoj chat + Pipali action agent** |
| `backend/mcp.py` | ✅ Keep | Core MCP client — extend with connection pooling |
| `backend/db.py` | 🔄 Replace | **Use Khoj's pgvector schema** (Entry table + embeddings) |
| `docker-compose.yml` | 🔄 Extend | Add Khoj services (SearXNG, Terrarium, embedded PG option) |

### Current PKOS `backend/db.py` → Replace with Khoj Schema
```python
# Khoj's Entry model (simplified) - use this instead of simple documents table
class Entry:
    id: UUID
    user: FK
    embeddings: Vector(1536)  # pgvector
    raw: Text                 # Original chunk
    compiled: Text            # Processed text for search
    heading: CharField
    file_source: Enum(computer, notion, github, gmail, calendar, instagram, whatsapp)
    file_type: Enum(pdf, markdown, org, plaintext, notion, github, instagram_reel, email, calendar_event)
    file_path: CharField
    file_name: CharField
    url: URLField
    hashed_value: CharField   # Deduplication
    corpus_id: UUID           # Groups chunks from same source
    search_model: FK          # Which embedding model
    metadata: JSONB           # tags, summary, topics, difficulty, related_ids
```

---

## 10. MCP Server Deployment

```yaml
# docker-compose.yml additions for MCP servers
services:
  # ... your existing db ...
  
  mcp-gmail:
    image: ghcr.io/gongrzhe/server-gmail-mcp:latest
    environment:
      - GMAIL_CLIENT_ID=${GMAIL_CLIENT_ID}
      - GMAIL_CLIENT_SECRET=${GMAIL_CLIENT_SECRET}
      - GMAIL_REFRESH_TOKEN=${GMAIL_REFRESH_TOKEN}
    # Runs as stdio - connect via your MCP manager

  mcp-calendar:
    image: ghcr.io/cocal/mcp-google-calendar:latest
    environment:
      - GOOGLE_CLIENT_ID=${GOOGLE_CLIENT_ID}
      - GOOGLE_CLIENT_SECRET=${GOOGLE_CLIENT_SECRET}
      - GOOGLE_REFRESH_TOKEN=${GOOGLE_REFRESH_TOKEN}

  mcp-github:
    image: ghcr.io/modelcontextprotocol/server-github:latest
    environment:
      - GITHUB_PERSONAL_ACCESS_TOKEN=${GITHUB_TOKEN}

  mcp-browser:
    image: ghcr.io/modelcontextprotocol/server-puppeteer:latest
    # Or use chrome-browser MCP with CDP

  # Custom Instagram MCP (you build this)
  mcp-instagram:
    build: ./mcp-servers/instagram
    environment:
      - INSTAGRAM_SESSION_ID=${INSTAGRAM_SESSION_ID}

  # Khoj services (optional but recommended)
  searxng:
    image: searxng/searxng:latest
    ports: ["8888:8080"]
    volumes: ["./searxng:/etc/searxng"]

  terrarium:
    image: ghcr.io/cohere-ai/terrarium:latest
    ports: ["8000:8000"]
```

---

## 11. Final Hybrid Architecture Summary

| Layer | Technology | Responsibility |
|-------|------------|----------------|
| **Storage/Search/Chat** | **Khoj (embedded)** | pgvector KB, semantic search, grounded chat, memories |
| **Ingestion (Pull)** | **Khoj adapters + Custom MCP** | Files, GitHub, Notion, WhatsApp + Gmail, Calendar, Instagram via MCP |
| **Action (Push)** | **Pipali agent + MCP** | Send email, create event, post Instagram, browse, run code |
| **Automation** | **Khoj scheduler + Pipali** | Daily digest (Khoj KB query → Pipali email), Obsidian sync |
| **Frontend** | **Your React app + Obsidian** | Chat UI, settings, vault as source of truth |

### Why This Works

1. **Khoj gives you 80% of PKOS free** — Mature RAG, search, chat, ingestion patterns, Docker stack
2. **Pipali gives you the missing 20%** — MCP protocol = universal connector for Gmail, Calendar, Instagram, Browser
3. **You add the PKOS differentiators** — Markdown-first Obsidian sync, local-AI defaults, Instagram/Telegram capture
4. **No rewrite required** — Embed Khoj, adopt Pipali's MCP client, build glue code

### Next Steps

1. **Set up Khoj as library** in your FastAPI app (not separate service)
2. **Adopt Pipali's `mcp.py`** as your MCP client base
3. **Build Instagram MCP server** (highest unique value)
4. **Implement Obsidian sync job** (PKOS's moat)
5. **Configure Ollama as default** in Khoj's ChatModel table

---

## Appendix: Key File References

### Khoj (Upstream)
- `/home/wayne/Documents/GitHub/khoj/src/khoj/database/models/__init__.py` — All models
- `/home/wayne/Documents/GitHub/khoj/src/khoj/database/adapters/__init__.py` — DB access layer
- `/home/wayne/Documents/GitHub/khoj/src/khoj/processor/content/` — Ingestion adapters
- `/home/wayne/Documents/GitHub/khoj/PSOK/PKOS-vs-Khoj.md` — Gap analysis
- `/home/wayne/Documents/GitHub/khoj/PSOK/CoreIdea.md` — PKOS vision

### Pipali (Reference)
- `/home/wayne/Documents/GitHub/pipali/src/server/processor/mcp/` — MCP client + manager
- `/home/wayne/Documents/GitHub/pipali/src/server/processor/actor/` — Built-in tools
- `/home/wayne/Documents/GitHub/pipali/src/server/db/schema.ts` — Drizzle schema

### Your PKOS
- `/home/wayne/Documents/GitHub/pkos/backend/` — Current implementation
- `/home/wayne/Documents/GitHub/pkos/README.md` — Project spec
- `/home/wayne/Documents/GitHub/pkos/PSOK/` — Vision docs