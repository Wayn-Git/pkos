# PKOS, Personal Knowledge OS

## Project Goal

Build a single-user, self-hosted personal knowledge management system that runs entirely on your hardware. There are no accounts, no cloud dependencies, and no subscription fees; it's just you and your data.

## What It Does

PKOS lets you:

1. **Ingest your knowledge** — Upload files like Markdown, Org-mode, PDF, DOCX, plaintext, and images. Connect Whatsapp,Gmail, Calender, GitHub repositories and import Instagram posts and reels.
2. **Search semantically** — Use vector search on your content with pgvector and local embedding models. Apply cross-encoder reranking for better precision.
3. **Chat with your knowledge** — Ask questions and receive grounded, cited answers from your documents. You can also do web searches for external information.
4. **Run locally by default** — It uses Ollama for local LLM inference. Cloud providers like OpenAI, Anthropic, and Gemini are optional enhancements.
5. **Automate and remember** — Schedule chat tasks, extract long-term memory from conversations, and create custom agent personas.

## Design Philosophy

- **Single-user simplicity** — No multi-tenancy, no organizations, no billing. One user equals one server.
- **Local-first** — Works fully offline with Ollama. Cloud APIs are optional.
- **Self-contained** — There is an embedded PostgreSQL option (`USE_EMBEDDED_DB=true`) for zero-config deployments.
- **Extensible agents** — Personas have configurable tools and models, not hardcoded behaviors.
- **Streaming-first** — Use WebSocket streaming for a responsive chat experience.
- **Grounded answers** — Every response cites its sources, whether documents, web pages, or memories.
- **Minimal dependencies** — All SaaS integrations, such as Notion, Slack, WhatsApp, and Stripe, have been removed from the upstream Khoj.

## Tech Stack (Core)

| Layer           | Technology               |
|-----------------|--------------------------|
| API/WebSocket   | FastAPI                  |
| Admin/ORM       | Django + Django ORM      |
| Database        | PostgreSQL 14+ with pgvector |
| Local LLM       | Ollama or (OpenAI-compatible) |
| Embeddings      | sentence-transformers  (local) |
| Reranking       | CrossEncoder (sentence-transformers) |
| Scheduler       | APScheduler + django-apscheduler |
| Package Manager | uv                       |

## Target Users

- Individuals who want a private, self-hosted "second brain."
- Privacy-conscious users who prefer their data to stay on their machine.
- Developers and researchers working with local LLMs like Ollama, vLLM, and LM Studio.
- Obsidian users looking for AI chat features for their vault.

## Current Status

Core functionality has been implemented, including content indexing, semantic search, chat pipeline, agents, automations, memory, Telegram bot, GitHub and Instagram indexing, and Obsidian export. The test suite has not yet been ported from upstream. See `current-state.md` for details.