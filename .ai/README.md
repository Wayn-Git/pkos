# .ai/ — PKOS Internal Documentation Index

This folder contains the complete internal documentation for the PKOS codebase. Each file serves a specific purpose for developers and AI agents working on the project.

---

## Documentation Files

| File | Purpose | Start Here If... |
|------|---------|------------------|
| **[project-overview.md](project-overview.md)** | High-level project summary: what PKOS does, the problem it solves, overall architecture, and current direction. | You're new to the project and need the 5-minute orientation. |
| **[important-files.md](important-files.md)** | Complete map of every key file/directory with its actual responsibility (not just filename) and how it relates to the system. | You need to find where something lives or understand a file's role. |
| **[current-state.md](current-state.md)** | Honest accounting of implementation status: ✅ done, ⚠️ partial, 📋 planned, ❌ missing. Exposes gaps between README claims and reality. | You need to know what actually works vs. what's aspirational. |
| **[goals-endpoints.md](goals-endpoints.md)** | Feature breakdown with intended REST endpoints + mapping to current LangChain tools. Shows the contract between today's tools and tomorrow's API. | You're designing APIs or need to understand the feature scope. |
| **[integrations.md](integrations.md)** | All external dependencies: working (GitHub, Gmail, NVIDIA NIM), declared-but-unused, and planned (Django, pgvector, Ollama, WhatsApp, etc.) with config flow. | You're adding a connector or debugging auth/config issues. |
| **[development-testing.md](development-testing.md)** | How to run, develop, test, debug. Clearly distinguishes production code from experimental/test code. | You're setting up the dev environment or writing tests. |
| **[roadmap.md](roadmap.md)** | Phased plan with dependency graph, critical path, and recommended first 3 sprints. Based strictly on current implementation. | You're planning work or prioritising next steps. |
| **[technical-debt.md](technical-debt.md)** | 27 identified issues categorised P0–P3: secrets committed, error swallowing, no logging, sync-only GitHub, no retry, duplicate async boilerplate, no CI/tests, etc. | You're refactoring, estimating effort, or fixing bugs. |
| **[architecture.md](architecture.md)** | Detailed architecture reference: layering, directory structure, GitHub/Gmail pipelines, config, LLM provider, performance design, data flows, planned architecture. | You need deep technical context on how the pieces fit together. |

---

## Quick Navigation by Task

| Task | Read First | Then |
|------|------------|------|
| **Onboard to project** | `project-overview.md` | `important-files.md`, `current-state.md` |
| **Add a new connector** | `integrations.md` (Adding a New Connector section) | `important-files.md` (connector pattern), `architecture.md` |
| **Fix a bug** | `current-state.md` (what's broken) | `technical-debt.md` (known issues), `development-testing.md` (debugging) |
| **Design an API endpoint** | `goals-endpoints.md` | `integrations.md` (auth flow), `roadmap.md` (phasing) |
| **Write tests** | `development-testing.md` (test structure) | `current-state.md` (coverage gaps) |
| **Plan sprint** | `roadmap.md` (phases, critical path) | `technical-debt.md` (P0/P1 items) |
| **Understand data flow** | `architecture.md` (Data Flow Examples) | `goals-endpoints.md` (tool→REST mapping) |

---

## Conventions

- **Source of truth**: Code > `architecture.md` > `current-state.md` > README.md (README has aspirational claims)
- **Status icons**: ✅ Implemented | ⚠️ Partial | 📋 Planned | ❌ Missing/Broken
- **Layer terminology**: Connectors (API adapters) → Services (business logic) → Tools (LLM bindings)
- **Priority labels**: P0 (do now) | P1 (this sprint) | P2 (next sprint) | P3 (ongoing)

---

## Maintenance

Update these docs when:
- Adding a new connector/service/tool → update `important-files.md`, `integrations.md`, `goals-endpoints.md`
- Completing a milestone → update `current-state.md`, `roadmap.md`
- Discovering new debt → add to `technical-debt.md`
- Changing architecture → update `architecture.md`

Last updated: 2026-08-10 (initial creation)