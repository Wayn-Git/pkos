# PKOS — Project Overview

## What is PKOS?

**PKOS (Personal Knowledge OS)** is a single-user, self-hosted personal knowledge management system that runs entirely on your hardware. It provides a "second brain" for individuals who want full control over their data without accounts, cloud dependencies, or subscription fees.

## Problem It Solves

Most personal knowledge management tools today either:
- Require cloud accounts and subscriptions (Notion, Obsidian Sync, etc.)
- Are multi-tenant SaaS platforms with complex user management
- Don't integrate with local LLMs for offline AI chat
- Lack semantic search over personal data sources

PKOS addresses all of these by being:
- **Single-user by design** — no multi-tenancy, no organizations, no billing
- **Local-first** — works fully offline with Ollama; cloud LLMs are optional
- **Self-contained** — optional embedded PostgreSQL for zero-config deployment
- **Extensible** — clean connector/service/tool architecture for adding new data sources

## Core Capabilities (Vision)

| Capability | Description |
|------------|-------------|
| **Knowledge Ingestion** | Upload Markdown, Org-mode, PDF, DOCX, plaintext, images; connect Gmail, Calendar, GitHub, WhatsApp, Instagram |
| **Semantic Search** | Vector search with pgvector + local embedding models; cross-encoder reranking |
| **AI Chat** | Grounded, cited answers from your documents; optional web search |
| **Local LLM** | Ollama primary; OpenAI, Anthropic, Gemini, NVIDIA NIM as optional backends |
| **Automation** | Scheduled chat tasks, long-term memory extraction, custom agent personas |

## Overall Architecture

PKOS follows a strict **three-layer backend pattern** (connectors → services → tools) derived from the Khoj project but stripped of multi-user/SaaS complexity:

```
┌─────────────────────────────────────────────────────────────────┐
│                    AGENT / LLM LAYER                            │
│  LangGraph create_agent(llm, tools) · ChatNVIDIA (NVIDIA NIM)  │
└───────────────────────────▲─────────────────────────────────────┘
                            │ tool bindings (LangChain @tool)
┌───────────────────────────┴─────────────────────────────────────┐
│                        TOOLS LAYER                              │
│  backend/tools/ — thin LangChain @tool wrappers                 │
│  @lru_cache singletons — services created once per process      │
└───────────────────────────▲─────────────────────────────────────┘
                            │
┌───────────────────────────┴─────────────────────────────────────┐
│                       SERVICE LAYER                             │
│  backend/services/ — PKOS business logic, NO LLM calls          │
│  ThreadPoolExecutor — independent API calls run in parallel     │
└───────────────────────────▲─────────────────────────────────────┘
                            │
┌───────────────────────────┴─────────────────────────────────────┐
│                      CONNECTOR LAYER                            │
│  backend/connectors/ — low-level API adapters                   │
│  GitHub: PyGithub wrapper with repo caching                     │
│  Gmail:  Batch API, metadata-first, TTL cache, delta sync       │
└───────────────────────────▲─────────────────────────────────────┘
                            │
┌───────────────────────────┴─────────────────────────────────────┐
│                     EXTERNAL SYSTEMS                            │
│  GitHub REST API · Gmail API · NVIDIA NIM · .env config         │
└─────────────────────────────────────────────────────────────────┘
```

**Dependency rule**: Tools → Services → Connectors (top-down only). No layer reaches upward. `backend/config.py` (pydantic-settings) is injected at the connector layer for credentials.

## Current Direction

The repository is **early-stage, actively developed**. The working implementations today are the **GitHub** and **Gmail** knowledge pipelines. The rest of the vision (Django/PostgreSQL/pgvector, Ollama, file indexing, chat pipeline, automations, memory, Telegram, Obsidian export) is **planned but not yet implemented**.

Key architectural decisions already established:
1. **Layered backend pattern** — enforced as the reference for all future integrations
2. **Performance-first connectors** — Gmail client demonstrates batch API, partial responses, TTL caching, delta sync
3. **Concurrent service layer** — ThreadPoolExecutor for fan-out parallelism
4. **Singleton tool binding** — @lru_cache ensures services/clients created once per process
5. **NVIDIA NIM as primary LLM** — via langchain-nvidia-ai-endpoints (OpenAI-compatible)