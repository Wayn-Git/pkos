# PKOS Documentation Index

This directory contains comprehensive documentation for the PKOS (Personal Knowledge OS) codebase, generated for AI-assisted development.

---

## Quick Navigation

| Document | Purpose | Start Here If... |
|----------|---------|------------------|
| [project-overview.md](project-overview.md) | What PKOS does, features, tech stack | You're new to the project |
| [architecture.md](architecture.md) | High-level architecture, data flow, modules | You need to understand system design |
| [setup.md](setup.md) | Installation, configuration, deployment | You're setting up the project |
| [database.md](database.md) | Schema, tables, relationships, vector search | You're working with data models |
| [api-overview.md](api-overview.md) | All endpoints, auth, request/response formats | You're building API clients |
| [end-points.md](end-points.md) | Quick reference table of all endpoints | You need a fast endpoint lookup |
| [important-files.md](important-files.md) | Key source files with explanations | You're navigating the codebase |
| [coding-style.md](coding-style.md) | Conventions, patterns, anti-patterns | You're writing new code |
| [current-state.md](current-state.md) | Implemented features, gaps, tech debt | You're planning work |
| [testing.md](testing.md) | Test framework, structure, patterns | You're writing tests |
| [todo.md](todo.md) | Prioritized future work items | You're looking for tasks |

---

## Document Details

### [project-overview.md](project-overview.md)
**High-level summary** of the project:
- What PKOS is (single-user, self-hosted personal knowledge OS)
- Main features (content indexing, semantic search, chat, agents, automations, memory)
- Complete tech stack table
- Target users and external services
- Key libraries used
- Design philosophy (local-first, single-user, self-contained)

### [architecture.md](architecture.md)
**System architecture** with diagrams:
- High-level architecture diagram (FastAPI + Django + PostgreSQL + pgvector)
- Complete folder structure tree
- Data flow diagrams (content indexing, chat pipeline)
- Major modules and responsibilities table
- Dependency relationships
- Entry points (CLI, Gunicorn, Django management)
- Initialization flow (startup sequence)
- Build/runtime process (dev, production, Docker)

### [setup.md](setup.md)
**Installation and operations guide**:
- Requirements (Python, PostgreSQL, Ollama)
- Quick install commands
- Zero-config embedded Postgres option
- Complete environment variable reference (tables by category)
- First boot behavior explanation
- Ollama setup for local LLMs
- Production deployment (Gunicorn, Caddy, nginx, Docker)
- Development commands (tests, lint, type check, Django management)
- Content sources configuration (Computer, GitHub, Instagram)
- Troubleshooting table
- Backup and upgrade procedures

### [database.md](database.md)
**Complete database reference**:
- Entity-relationship diagram (Mermaid)
- All 20+ tables with full column schemas
- Vector search configuration (pgvector, HNSW, cross-encoder reranking)
- Migration history (101 migrations with key milestones)
- Data flow summary (upload → chunk → embed → index → search)
- Common query patterns (conversations, search, model resolution, memory)

### [api-overview.md](api-overview.md)
**Complete API documentation**:
- Authentication model (single-user, session-based)
- All endpoints grouped by router (Core, Chat, Content, Agents, Automations, Memories, Models)
- WebSocket chat protocol (request/response event format)
- Conversation commands (`/notes`, `/online`, `/webpage`, `/diagram`)
- Request/response Pydantic models
- Error response formats
- Rate limiting tiers
- CORS origins

### [end-points.md](end-points.md)
**Quick reference card**:
- Compact tables for all endpoints (method, path, description, auth, rate limit)
- WebSocket message format examples
- Agent configuration enums (tools, output modes, privacy, colors, icons)
- Web client routes
- Django admin paths
- Rate limit headers

### [important-files.md](important-files.md)
**Source code navigation guide**:
- Entry points (`main.py`, `configure.py`, `settings.py`)
- Database layer (models, adapters, migrations)
- All API routers with endpoint summaries
- Processor layer (content parsers, conversation providers, embeddings)
- Utilities (state, initialization, helpers, rawconfig)
- Configuration files (`.env.example`, `pyproject.toml`, `pytest.ini`)
- Documentation files

### [coding-style.md](coding-style.md)
**Developer conventions**:
- Naming conventions table (packages, classes, functions, async, variables, constants, enums, models, env vars)
- Folder organization principles
- Error handling patterns (HTTP, DB, validation, streaming)
- Logging conventions with emoji prefixes
- Environment variable patterns
- Type hints requirements
- Formatting rules (ruff config)
- Component structure templates (router, adapter, processor)
- Patterns to follow (sync/async pairs, process locks, connection cleanup, rate limiting, global state, streaming)
- Patterns to avoid (with alternatives)
- Django-specific conventions
- Testing conventions

### [current-state.md](current-state.md)
**Project status assessment**:
- Implemented features (checklist)
- Partially implemented (MCP, voice, image generation, web client build)
- Missing features from upstream Khoj (table)
- Technical debt (high/medium/low priority)
- Known issues table
- Areas needing refactoring (5 major areas)
- Migration status from Khoj

### [testing.md](testing.md)
**Testing guide**:
- Test framework and versions
- Current state (no tests yet — needs porting from upstream)
- Planned test directory structure
- Key fixtures for conftest.py
- Running tests commands
- Test patterns for adapters (sync/async), processors, API, WebSocket, search
- Mocking external services (LLM, web search, embeddings)
- Coverage goals by module
- CI integration example
- Known testing challenges
- Recommended first tests to port

### [todo.md](todo.md)
**Prioritized future work**:
- High impact (6 items): test suite, dead code removal, health checks, cache leak, async unsafe fix
- Medium impact (11 items): search consolidation, file splitting, DI, processor refactor, LLM interface, reranking, admin actions, telemetry config, WebSocket cleanup
- Low impact (10 items): optional deps, OCR download, lock duration, structured logging, web client source, soft delete, branching UI, conversation search, i18n, plugin system
- Quick wins (10 items doable in <1 hour)
- Code comment TODOs/FIXMEs
- Migration report deferred work

---

## For AI Assistants

This documentation is designed to be **long-term memory** for AI coding assistants. When working on PKOS:

1. **Start with** `project-overview.md` + `architecture.md` for context
2. **Reference** `coding-style.md` before writing code
3. **Use** `important-files.md` to locate relevant source files
4. **Check** `current-state.md` + `todo.md` for known issues and priorities
5. **Consult** `database.md` + `api-overview.md` for data/API contracts

---

## Generation Info

Generated: August 2025  
Source: PKOS codebase (commit `main`)  
Method: Recursive codebase analysis by AI assistant  
Files: 11 markdown documents, ~3,100 lines total