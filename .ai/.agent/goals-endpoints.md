# PKOS — Goals, Features & Endpoints

This document captures the **intended goals** of the project (from README + architecture vision), the **features/endpoints** that should exist in the final system, and maps them to current implementation status.

## High-Level Goals

| Goal | Description | Priority |
|------|-------------|----------|
| **G1: Local-First PKM** | Single-user knowledge base running entirely on user's hardware; no cloud required | P0 |
| **G2: Semantic Search** | Vector search over all ingested content with local embeddings + reranking | P0 |
| **G3: Grounded AI Chat** | Ask questions → get cited answers from personal knowledge + optional web search | P0 |
| **G4: Multi-Source Ingestion** | Unified pipeline for files, email, Git, chat, calendar, social media | P1 |
| **G5: Automation & Memory** | Scheduled agent runs, long-term memory extraction, custom personas | P1 |
| **G6: Self-Hosted Simplicity** | Zero-config deploy (embedded DB), single binary/container, no accounts | P1 |

---

## Feature Breakdown & Endpoints

### 1. Knowledge Ingestion (G4)

| Feature | Endpoint / Interface | Current Status |
|---------|---------------------|----------------|
| **File Upload** | `POST /api/ingest/file` (multipart) — Markdown, Org, PDF, DOCX, txt, images | 📋 Planned |
| **GitHub Sync** | `POST /api/ingest/github` — repos, commits, issues, PRs, READMEs | ✅ **Connector/Service/Tools done**; no REST endpoint |
| **Gmail Sync** | `POST /api/ingest/gmail` — messages, threads, labels, attachments | ✅ **Connector/Service/Tools done**; no REST endpoint |
| **WhatsApp Sync** | `POST /api/ingest/whatsapp` — chats, media | 📋 Planned |
| **Calendar Sync** | `POST /api/ingest/calendar` — events, attendees | 📋 Planned |
| **Instagram Sync** | `POST /api/ingest/instagram` — posts, reels, captions | 📋 Planned |
| **Obsidian Vault** | `POST /api/ingest/obsidian` — bidirectional vault sync | 📋 Planned |
| **Incremental Sync** | `POST /api/ingest/{source}/delta` — only changes since last sync | ⚠️ Partial (Gmail `historyId` only) |

### 2. Semantic Search (G2)

| Feature | Endpoint / Interface | Current Status |
|---------|---------------------|----------------|
| **Vector Search** | `POST /api/search` — query + filters → ranked chunks with scores | 📋 Planned |
| **Hybrid Search** | BM25 + vector combined | 📋 Planned |
| **Cross-Encoder Rerank** | `POST /api/search/rerank` — re-score top-K with cross-encoder | 📋 Planned |
| **Search Filters** | By source, date range, labels, file type, author | 📋 Planned |
| **Saved Searches** | `GET/POST /api/search/saved` — named queries with alerts | 📋 Planned |

### 3. AI Chat (G3)

| Feature | Endpoint / Interface | Current Status |
|---------|---------------------|----------------|
| **Chat Completion** | `POST /api/chat` — streaming (WebSocket) or non-streaming | 📋 Planned |
| **Citations** | Every response includes `citations: [{source, chunk, score}]` | 📋 Planned |
| **Web Search Fallback** | Agent tool: `web_search(query)` when local knowledge insufficient | 📋 Planned |
| **Conversation History** | `GET /api/chat/history` — paginated, with memory context | 📋 Planned |
| **Persona Selection** | `POST /api/chat` with `persona_id` — different tool sets/models | 📋 Planned |
| **Streaming Tokens** | WebSocket `/ws/chat` — token-by-token SSE/WS | 📋 Planned |

### 4. Automation & Memory (G5)

| Feature | Endpoint / Interface | Current Status |
|---------|---------------------|----------------|
| **Scheduled Tasks** | `POST /api/automations` — cron expression + prompt + persona | 📋 Planned |
| **Task Management** | `GET/PUT/DELETE /api/automations/{id}` | 📋 Planned |
| **Long-Term Memory** | `GET /api/memory` — extracted facts/preferences from conversations | 📋 Planned |
| **Memory Injection** | Automatic context injection in chat based on relevance | 📋 Planned |
| **Agent Personas** | `POST /api/personas` — name, system prompt, tool subset, model | 📋 Planned |

### 5. System & Admin (G6)

| Feature | Endpoint / Interface | Current Status |
|---------|---------------------|----------------|
| **Health Check** | `GET /health` — DB, vector index, LLM connectivity | 📋 Planned |
| **Settings** | `GET/PUT /api/settings` — LLM keys, connector tokens, embedding model | 📋 Planned |
| **Connector Management** | `POST /api/connectors/{source}/auth` — OAuth flows, token refresh | ⚠️ Partial (Gmail OAuth in connector) |
| **Index Management** | `POST /api/index/rebuild` — full re-embed; `POST /api/index/incremental` | 📋 Planned |
| **Export/Backup** | `GET /api/export` — SQLite/JSON dump of all data | 📋 Planned |

---

## Current Tool-Level "Endpoints" (LangChain Tools)

These are the **actual callable interfaces today** — exposed to the LLM agent, not HTTP:

### GitHub Tools (`backend/tools/github_tools.py` → `get_github_tools()`)

| Tool | Description | Service Method |
|------|-------------|----------------|
| `get_github_profile()` | Authenticated user profile | `GitHubService.get_profile()` |
| `get_recent_repositories(days, limit)` | Repos pushed to recently | `GitHubService.get_recent_repositories()` |
| `get_repository_info(owner, repo)` | Detailed repo summary (readme, langs, commits, issues, PRs) | `GitHubService.get_repository_summary()` |
| `get_repository_activity(owner, repo, days)` | Commits, issues, PRs in window | `GitHubService.get_repository_activity()` |
| `get_recent_github_activity(days, limit)` | Cross-repo recent commits | `GitHubService.get_recent_activity()` |
| `get_most_active_repositories(days, limit)` | Ranked by commit count | `GitHubService.get_most_active_repositories()` |
| `get_abandoned_repositories(inactive_days, limit)` | No pushes in N days | `GitHubService.get_abandoned_repositories()` |
| `get_repository_health(owner, repo)` | Open issues, stale PRs, commit freq | `GitHubService.get_repository_health()` |
| `get_stale_pull_requests(days, limit)` | Stale PRs across all repos | `GitHubService.get_stale_pull_requests()` |
| `create_github_issue(owner, repo, title, description, steps)` | Create bug-report issue | `GitHubService.create_bug_report()` |

### Gmail Tools (`backend/tools/gmail_tools.py` → `get_gmail_tools()` / `get_gmail_tools_async()`)

| Tool | Description | Service Method |
|------|-------------|----------------|
| `get_gmail_profile()` | Email, message/thread counts, historyId | `GmailService.get_profile()` |
| `search_gmail(query, limit)` | Native Gmail search syntax | `GmailService.search_emails()` |
| `get_gmail_message(message_id)` | Full email with body + attachments | `GmailService.get_email()` |
| `get_gmail_conversation(thread_id)` | All messages in thread | `GmailService.get_conversation()` |
| `get_recent_emails(days, limit)` | Emails after date | `GmailService.get_recent_emails()` |
| `check_new_emails()` | **Delta sync** — only new since last check | `GmailService.check_new_emails()` |
| `get_emails_from_person(sender, days, limit)` | From specific sender | `GmailService.get_emails_from_sender()` |
| `get_gmail_labels()` | All labels with counts | `GmailService.list_labels()` |
| `modify_gmail_labels(message_id, add, remove)` | Add/remove labels (archive, star, read) | `GmailService.modify_labels()` |
| `send_gmail(to, subject, body, cc, bcc)` | Send email (confirm first!) | `GmailService.send_email()` |
| `create_gmail_draft(to, subject, body, cc, bcc)` | Create draft (safer) | `GmailService.create_draft()` |

---

## Final System Vision (What "Done" Looks Like)

A developer or user should be able to:

1. **Deploy** with `docker compose up` or `uv run pkos` → runs FastAPI + embedded PostgreSQL + Ollama
2. **Configure** via web UI: add GitHub token, run Gmail OAuth, select Ollama model
3. **Ingest** one-click: "Sync GitHub", "Sync Gmail", "Upload Obsidian vault"
4. **Search** semantically: "Find emails about project X from last month" → vector results
5. **Chat**: "What did we decide about the API design in the GitHub PRs?" → grounded answer with citations to PR comments
6. **Automate**: "Every morning, summarize new GitHub activity and email me" → scheduled agent task
7. **Extend**: Add WhatsApp connector by implementing 3-layer pattern (connector/service/tools)

---

## Gap Analysis: Current Tools → Future REST Endpoints

| Current Tool | Future REST Equivalent | Notes |
|--------------|------------------------|-------|
| `get_recent_repositories` | `GET /api/github/repos?since=7d` | Pagination, filtering |
| `get_repository_info` | `GET /api/github/repos/{owner}/{name}` | Include readme, languages, stats |
| `search_gmail` | `POST /api/search?source=gmail&q=...` | Unified search across sources |
| `check_new_emails` | `GET /api/gmail/delta?since=historyId` | Webhook-friendly |
| `send_gmail` | `POST /api/gmail/messages` | With confirmation flow |
| (none) | `POST /api/chat` + WebSocket | Main user-facing endpoint |
| (none) | `POST /api/ingest/*` | Background jobs with progress |

The **tool layer is the MVP contract** — REST endpoints will wrap these same service methods.