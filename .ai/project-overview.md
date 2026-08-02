# PKOS Project Overview

## What This Project Does

PKOS (Personal Knowledge OS) is a **single-user, self-hosted personal knowledge management system**. It allows you to:

1. **Index your content** — Upload files (markdown, org-mode, PDF, DOCX, plaintext, images), connect GitHub repositories, and import Instagram posts/reels
2. **Search semantically** — Vector search (pgvector) over your content with cross-encoder reranking
3. **Chat with your knowledge** — Ask questions and get grounded answers from your documents + optional web search
4. **Run locally by default** — Uses Ollama for local LLM inference; cloud providers (OpenAI, Anthropic, Gemini) are optional
5. **Access via multiple interfaces** — Web UI, Telegram bot, REST API, WebSocket streaming

## Main Features

| Feature | Description |
|---------|-------------|
| **Multi-format content indexing** | Markdown, Org-mode, PDF, DOCX, plaintext, images (OCR), GitHub repos, Instagram |
| **Semantic + keyword search** | pgvector for embeddings, cross-encoder reranking, date/file/word filters |
| **Chat with citations** | Streaming responses with document references, online search results, code context |
| **Agents** | Custom personas with configurable tools (Notes, Online, Webpage, Diagram) and chat models |
| **Automations** | Scheduled chat tasks (cron expressions) with email notifications |
| **Long-term memory** | Facts extracted from conversations, searchable across sessions |
| **Obsidian export** | Export conversations as Markdown files (single or zip) |
| **Telegram bot** | Full chat pipeline in Telegram with per-chat history |
| **Local-first LLM** | Auto-configures Ollama (`http://localhost:11434/v1`) when no cloud API key |
| **Single-user** | No accounts, no multi-tenancy, no billing — one user, one server |

## Tech Stack

| Layer | Technology |
|-------|------------|
| **Web Framework** | FastAPI (API/WebSocket) + Django (Admin/ORM) |
| **Database** | PostgreSQL 14+ with pgvector extension |
| **ORM** | Django ORM |
| **Async** | asyncio, asgiref.sync, uvicorn |
| **LLM Providers** | OpenAI, Anthropic, Google Gemini, Ollama (OpenAI-compatible) |
| **Embeddings** | sentence-transformers (local), HuggingFace Inference API, OpenAI embeddings |
| **Reranking** | CrossEncoder (sentence-transformers) |
| **Text Splitting** | langchain-text-splitters (RecursiveCharacterTextSplitter) |
| **File Detection** | magika, python-multipart |
| **PDF/DOCX** | pymupdf, python-docx |
| **Images/OCR** | pillow, rapidocr-onnxruntime |
| **Web Search** | Exa, Firecrawl, Olostep, Direct HTTP |
| **Scheduler** | APScheduler + django-apscheduler |
| **Telegram** | python-telegram-bot (polling) |
| **Instagram** | yt-dlp |
| **Auth** | Starlette sessions + custom Django user model |
| **Admin UI** | django-unfold |
| **Lint/Format** | ruff |
| **Type Checking** | mypy |
| **Package Manager** | uv (hatchling build) |

## Target Users

- **Individuals** who want a private, self-hosted "second brain"
- **Privacy-conscious users** who don't want data leaving their machine
- **Developers/researchers** who work with local LLMs (Ollama, vLLM, LM Studio)
- **Obsidian users** wanting AI chat over their vault

## External Services

| Service | Purpose | Required? |
|---------|---------|-----------|
| **PostgreSQL + pgvector** | Primary database + vector search | Yes (or embedded) |
| **Ollama** | Local LLM inference | No (default if no cloud key) |
| **OpenAI API** | Cloud chat/embeddings | No |
| **Anthropic API** | Cloud chat | No |
| **Google Gemini API** | Cloud chat/embeddings | No |
| **Exa / Firecrawl / Olostep** | Web search + page reading | No |
| **Telegram Bot API** | Telegram integration | No |
| **Resend** | Email for automations | No |
| **HuggingFace Hub** | Embedding model downloads | Yes (first run) |

## Key Libraries

| Library | Use Case |
|---------|----------|
| `sentence-transformers` | Local embedding models (gte-small, mxbai-rerank) |
| `pgvector` | PostgreSQL vector similarity search |
| `langchain-text-splitters` | Document chunking |
| `apscheduler` | Background job scheduling |
| `django-apscheduler` | Persistent job storage |
| `pymupdf` | PDF text extraction |
| `rapidocr-onnxruntime` | Image OCR |
| `yt-dlp` | Instagram video/download |
| `magika` | File type detection |

## Design Philosophy

1. **Single-user simplicity** — No multi-tenancy, no organizations, no billing. One user = one server.
2. **Local-first** — Works fully offline with Ollama. Cloud APIs are optional enhancements.
3. **Self-contained** — Embedded Postgres option (`USE_EMBEDDED_DB=true`) for zero-config deployments.
4. **Extensible agents** — Personas with configurable tools and models, not hardcoded behaviors.
5. **Streaming-first** — WebSocket streaming for responsive chat UX.
6. **Grounded answers** — Every response cites sources (documents, web pages, memories).
7. **Minimal dependencies** — Removed all SaaS integrations (Notion, Slack, WhatsApp, Stripe, etc.) from upstream Khoj.