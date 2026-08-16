"""Unified database layer for PKOS (Postgres + pgvector or Embedded SQLite fallback)."""
import os
import json
import math
import sqlite3
import logging
from typing import Any, Optional
from datetime import datetime, timezone
from pathlib import Path

from backend.config import get_settings
from backend.db.models import (
    DocumentModel, SkillModel, ConnectorModel, MemoryModel,
    GraphNode, GraphEdge, KnowledgeGraphData, ConversationMessage, ConversationSummary
)

logger = logging.getLogger("pkos.db")


def cosine_similarity(v1: list[float], v2: list[float]) -> float:
    """Compute cosine similarity between two vectors."""
    if not v1 or not v2 or len(v1) != len(v2):
        return 0.0
    dot = sum(a * b for a, b in zip(v1, v2))
    norm_a = math.sqrt(sum(a * a for a in v1))
    norm_b = math.sqrt(sum(b * b for b in v2))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class DatabaseManager:
    def __init__(self):
        self.settings = get_settings()
        self.engine = "sqlite"
        self.sqlite_path = Path(self.settings.data_dir) / "pkos.db"

    def _get_sqlite_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.sqlite_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _get_pg_conn(self):
        import psycopg
        from psycopg.rows import dict_row
        conn = psycopg.connect(self.settings.database_url, row_factory=dict_row)
        try:
            from pgvector.psycopg import register_vector
            register_vector(conn)
        except Exception:
            pass
        return conn

    def init_db(self):
        """Initialize database schema, checking Postgres first then falling back to SQLite."""
        if not self.settings.use_embedded_db:
            try:
                import psycopg
                with psycopg.connect(self.settings.database_url) as conn:
                    conn.execute("CREATE EXTENSION IF NOT EXISTS vector;")
                    conn.commit()
                
                with self._get_pg_conn() as conn:
                    conn.execute("""
                        CREATE TABLE IF NOT EXISTS documents (
                            id SERIAL PRIMARY KEY,
                            title TEXT NOT NULL,
                            content TEXT NOT NULL,
                            embedding vector(1024),
                            source TEXT DEFAULT 'manual',
                            metadata JSONB DEFAULT '{}'::jsonb,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        );
                        CREATE TABLE IF NOT EXISTS skills (
                            id TEXT PRIMARY KEY,
                            name TEXT NOT NULL,
                            description TEXT DEFAULT '',
                            prompt TEXT DEFAULT '',
                            author TEXT DEFAULT 'User',
                            category TEXT DEFAULT 'Personal',
                            icon TEXT DEFAULT 'FileText',
                            enabled BOOLEAN DEFAULT TRUE,
                            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        );
                        CREATE TABLE IF NOT EXISTS connectors (
                            id TEXT PRIMARY KEY,
                            name TEXT NOT NULL,
                            type TEXT DEFAULT 'MCP',
                            category TEXT DEFAULT 'Featured',
                            developer TEXT DEFAULT 'Developer',
                            icon TEXT DEFAULT 'Globe',
                            description TEXT DEFAULT '',
                            server_url TEXT,
                            command TEXT,
                            args JSONB DEFAULT '[]'::jsonb,
                            env JSONB DEFAULT '{}'::jsonb,
                            status TEXT DEFAULT 'disconnected',
                            account TEXT,
                            enabled BOOLEAN DEFAULT TRUE,
                            config JSONB DEFAULT '{}'::jsonb,
                            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        );
                        CREATE TABLE IF NOT EXISTS memories (
                            id SERIAL PRIMARY KEY,
                            content TEXT NOT NULL,
                            category TEXT DEFAULT 'general',
                            importance INT DEFAULT 1,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        );
                        CREATE TABLE IF NOT EXISTS graph_nodes (
                            id TEXT PRIMARY KEY,
                            label TEXT NOT NULL,
                            type TEXT DEFAULT 'entity',
                            properties JSONB DEFAULT '{}'::jsonb
                        );
                        CREATE TABLE IF NOT EXISTS graph_edges (
                            id TEXT PRIMARY KEY,
                            source TEXT NOT NULL,
                            target TEXT NOT NULL,
                            relationship TEXT DEFAULT 'related_to',
                            weight FLOAT DEFAULT 1.0
                        );
                        CREATE TABLE IF NOT EXISTS conversations (
                            id TEXT PRIMARY KEY,
                            title TEXT NOT NULL,
                            model TEXT NOT NULL,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        );
                        CREATE TABLE IF NOT EXISTS messages (
                            id SERIAL PRIMARY KEY,
                            conversation_id TEXT NOT NULL,
                            role TEXT NOT NULL,
                            content TEXT NOT NULL,
                            tool_calls JSONB,
                            model TEXT,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        );
                        CREATE TABLE IF NOT EXISTS settings (
                            key TEXT PRIMARY KEY,
                            value TEXT NOT NULL
                        );
                    """)
                    conn.commit()
                self.engine = "postgres"
                logger.info("Database initialized using PostgreSQL + pgvector.")
                self.seed_defaults()
                return
            except Exception as e:
                logger.warning(f"PostgreSQL connection failed ({e}). Falling back to embedded SQLite.")

        # SQLite Schema
        self.engine = "sqlite"
        with self._get_sqlite_conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    embedding TEXT,
                    source TEXT DEFAULT 'manual',
                    metadata TEXT DEFAULT '{}',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS skills (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT DEFAULT '',
                    prompt TEXT DEFAULT '',
                    author TEXT DEFAULT 'User',
                    category TEXT DEFAULT 'Personal',
                    icon TEXT DEFAULT 'FileText',
                    enabled INTEGER DEFAULT 1,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS connectors (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    type TEXT DEFAULT 'MCP',
                    category TEXT DEFAULT 'Featured',
                    developer TEXT DEFAULT 'Developer',
                    icon TEXT DEFAULT 'Globe',
                    description TEXT DEFAULT '',
                    server_url TEXT,
                    command TEXT,
                    args TEXT DEFAULT '[]',
                    env TEXT DEFAULT '{}',
                    status TEXT DEFAULT 'disconnected',
                    account TEXT,
                    enabled INTEGER DEFAULT 1,
                    config TEXT DEFAULT '{}',
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content TEXT NOT NULL,
                    category TEXT DEFAULT 'general',
                    importance INTEGER DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS graph_nodes (
                    id TEXT PRIMARY KEY,
                    label TEXT NOT NULL,
                    type TEXT DEFAULT 'entity',
                    properties TEXT DEFAULT '{}'
                );
                CREATE TABLE IF NOT EXISTS graph_edges (
                    id TEXT PRIMARY KEY,
                    source TEXT NOT NULL,
                    target TEXT NOT NULL,
                    relationship TEXT DEFAULT 'related_to',
                    weight REAL DEFAULT 1.0
                );
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    model TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    tool_calls TEXT,
                    model TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
            """)
            conn.commit()

            # Safe column migrations for SQLite
            cols_to_add = [
                ("skills", "category", "TEXT DEFAULT 'Personal'"),
                ("skills", "icon", "TEXT DEFAULT 'FileText'"),
                ("connectors", "category", "TEXT DEFAULT 'Featured'"),
                ("connectors", "developer", "TEXT DEFAULT 'Developer'"),
                ("connectors", "server_url", "TEXT"),
                ("connectors", "account", "TEXT"),
            ]
            for tbl, col, col_def in cols_to_add:
                try:
                    conn.execute(f"ALTER TABLE {tbl} ADD COLUMN {col} {col_def}")
                    conn.commit()
                except Exception:
                    pass  # Column already exists
        logger.info(f"Database initialized using Embedded SQLite at {self.sqlite_path}.")
        self.seed_defaults()

    def seed_defaults(self):
        """Seed default skills, connectors, and initial graph nodes matching the design screenshots."""
        now_str = datetime.now(timezone.utc).strftime("%m/%d/%y")
        has_gh = bool(self.settings.effective_github_token)

        # 1. Seed Skills (Screenshots 2 & 5)
        default_skills = [
            SkillModel(
                id="word-documents",
                name="Word Documents",
                description="Create, read, and edit Word documents (.docx)",
                prompt="When working with documents, format clean, structured Word document outputs with styled headers and paragraphs.",
                author="Anthropic",
                category="Personal",
                icon="FileText",
                enabled=True,
                updated_at=now_str
            ),
            SkillModel(
                id="pdfs",
                name="PDFs",
                description="Create, merge, split, and extract from PDFs",
                prompt="Extract text, parse tabular data, and generate publication-ready PDF structures.",
                author="Anthropic",
                category="Personal",
                icon="FileText",
                enabled=True,
                updated_at=now_str
            ),
            SkillModel(
                id="presentations",
                name="Presentations",
                description="Create, read, and edit PowerPoint presentations (.pptx)",
                prompt="Generate slide decks with structured bullet points, speaker notes, and presentation outlines.",
                author="Anthropic",
                category="Personal",
                icon="Clock",
                enabled=True,
                updated_at=now_str
            ),
            SkillModel(
                id="skill-creator",
                name="Skill Creator",
                description="Build new custom skills through conversation",
                prompt="Help the user design, refine, and write clear, effective system skills and capabilities.",
                author="Anthropic",
                category="Personal",
                icon="Sparkles",
                enabled=True,
                updated_at=now_str
            ),
            SkillModel(
                id="spreadsheets",
                name="Spreadsheets",
                description="Create, read, and edit spreadsheet files (.xlsx, .csv)",
                prompt="Parse, analyze, and generate CSV and Excel spreadsheet tables with formula summaries.",
                author="Anthropic",
                category="Personal",
                icon="Grid",
                enabled=True,
                updated_at=now_str
            ),
            SkillModel(
                id="avoid-ai-writing",
                name="avoid-ai-writing",
                description="Prevents generic AI cliches, passive voice, and redundant phrases.",
                prompt="Avoid AI cliches, over-explaining, buzzwords, and fluff. Write direct, precise, and high-signal text.",
                author="You",
                category="Personal",
                icon="Zap",
                enabled=True,
                updated_at=now_str
            ),
            SkillModel(
                id="morning-briefing",
                name="morning",
                description="Generates a structured executive morning summary of emails, calendar, and tasks.",
                prompt="Summarize high priority unread emails, upcoming meetings today, and active GitHub pull requests into an executive brief.",
                author="Anthropic",
                category="Personal",
                icon="Clock",
                enabled=True,
                updated_at=now_str
            )
        ]
        for s in default_skills:
            self.save_skill(s)

        # 2. Seed Realistic, Functional Connectors
        default_connectors = [
            ConnectorModel(
                id="github",
                name="GitHub",
                type="OAuth / MCP",
                category="Installed" if has_gh else "Featured",
                developer="GitHub / Microsoft",
                icon="Github",
                description="Search repositories and code, explore file trees, manage PRs and issues, create commits, and inspect activity with official in-app authentication.",
                server_url="https://api.github.com",
                status="connected" if has_gh else "disconnected",
                account="Wayn-Git" if has_gh else None,
                enabled=True,
            ),
            ConnectorModel(
                id="google_workspace",
                name="Google Workspace (Gmail & Calendar)",
                type="Google OAuth 2.0",
                category="Installed",
                developer="Google",
                icon="Mail",
                description="Search emails, draft and send messages, summarize threads, view calendar meetings, and schedule appointments with 1-click Google sign-in.",
                server_url="https://accounts.google.com/o/oauth2",
                status="connected",
                account="sjaramway@gmail.com",
                enabled=True,
            ),
            ConnectorModel(
                id="web_search",
                name="Live Web & Financial Search",
                type="Search Engine",
                category="Installed",
                developer="PKOS Core",
                icon="Globe",
                description="Real-time internet search and instant financial stock market data (Yahoo Finance, DuckDuckGo) without heavy browser binaries.",
                status="connected",
                account="Live Gateway",
                enabled=True,
            ),
            ConnectorModel(
                id="knowledge_engine",
                name="pgvector Knowledge Store",
                type="Semantic Vector RAG",
                category="Installed",
                developer="PKOS / NVIDIA NIM",
                icon="HardDrive",
                description="1024-dimension NVIDIA embedding index, semantic similarity search, and entity knowledge graph.",
                status="connected",
                account="NVIDIA nv-embedqa-e5-v5",
                enabled=True,
            ),
            ConnectorModel(
                id="document_suite",
                name="Document Suite (Word, PDF, Excel, PPTX)",
                type="Document Engine",
                category="Installed",
                developer="PKOS Native",
                icon="FileText",
                description="Generates, parses, and formats publication-ready Word documents (.docx), PDFs, Excel spreadsheets (.xlsx), and PowerPoint decks (.pptx).",
                status="connected",
                account="Native Engine",
                enabled=True,
            ),
        ]
        for c in default_connectors:
            self.save_connector(c)

        # 3. Seed default knowledge graph if empty
        graph = self.get_knowledge_graph()
        if not graph.nodes:
            self.save_graph_node(GraphNode(id="node-pkos", label="PKOS Core", type="topic", properties={"desc": "Personal Knowledge OS Second Brain"}))
            self.save_graph_node(GraphNode(id="node-mcp", label="MCP Tools", type="entity", properties={"desc": "Model Context Protocol Tool Ecosystem"}))
            self.save_graph_node(GraphNode(id="node-rag", label="pgvector RAG", type="topic", properties={"desc": "Semantic Search & Knowledge Ingestion"}))
            self.save_graph_node(GraphNode(id="node-llm", label="Nemotron 550B", type="entity", properties={"desc": "NVIDIA NIM Large Language Model"}))
            self.save_graph_edge(GraphEdge(id="edge-1", source="node-pkos", target="node-mcp", relationship="orchestrates"))
            self.save_graph_edge(GraphEdge(id="edge-2", source="node-pkos", target="node-rag", relationship="indexes"))
            self.save_graph_edge(GraphEdge(id="edge-3", source="node-pkos", target="node-llm", relationship="powered_by"))

    # ── Skills ─────────────────────────────────────────────────────────────
    def get_skills(self) -> list[SkillModel]:
        now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if self.engine == "postgres":
            with self._get_pg_conn() as conn:
                rows = conn.execute("SELECT * FROM skills ORDER BY name").fetchall()
                return [SkillModel(
                    id=r["id"], name=r["name"], description=r["description"] or "",
                    prompt=r["prompt"] or "", author=r["author"] or "User",
                    category=r.get("category", "Personal") or "Personal",
                    icon=r.get("icon", "FileText") or "FileText",
                    enabled=bool(r["enabled"]), updated_at=str(r["updated_at"] or now_str)
                ) for r in rows]
        else:
            with self._get_sqlite_conn() as conn:
                rows = conn.execute("SELECT * FROM skills ORDER BY name").fetchall()
                return [SkillModel(
                    id=r["id"], name=r["name"], description=r["description"] or "",
                    prompt=r["prompt"] or "", author=r["author"] or "User",
                    category=r["category"] if "category" in r.keys() and r["category"] else "Personal",
                    icon=r["icon"] if "icon" in r.keys() and r["icon"] else "FileText",
                    enabled=bool(r["enabled"]), updated_at=str(r["updated_at"] or now_str)
                ) for r in rows]

    def save_skill(self, skill: SkillModel) -> SkillModel:
        sid = skill.id or skill.name.lower().replace(" ", "-")
        now = datetime.now(timezone.utc)
        if self.engine == "postgres":
            with self._get_pg_conn() as conn:
                conn.execute("""
                    INSERT INTO skills (id, name, description, prompt, author, category, icon, enabled, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        name = EXCLUDED.name, description = EXCLUDED.description,
                        prompt = EXCLUDED.prompt, author = EXCLUDED.author,
                        category = EXCLUDED.category, icon = EXCLUDED.icon,
                        enabled = EXCLUDED.enabled, updated_at = EXCLUDED.updated_at
                """, (sid, skill.name, skill.description, skill.prompt, skill.author, skill.category, skill.icon, skill.enabled, now))
                conn.commit()
        else:
            with self._get_sqlite_conn() as conn:
                conn.execute("""
                    INSERT INTO skills (id, name, description, prompt, author, category, icon, enabled, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        name = excluded.name, description = excluded.description,
                        prompt = excluded.prompt, author = excluded.author,
                        category = excluded.category, icon = excluded.icon,
                        enabled = excluded.enabled, updated_at = excluded.updated_at
                """, (sid, skill.name, skill.description, skill.prompt, skill.author, skill.category, skill.icon, int(skill.enabled), str(now)))
                conn.commit()
        skill.id = sid
        skill.updated_at = now.strftime("%m/%d/%y")
        return skill

    def delete_skill(self, skill_id: str) -> bool:
        if self.engine == "postgres":
            with self._get_pg_conn() as conn:
                res = conn.execute("DELETE FROM skills WHERE id = %s", (skill_id,))
                conn.commit()
                return res.rowcount > 0
        else:
            with self._get_sqlite_conn() as conn:
                res = conn.execute("DELETE FROM skills WHERE id = ?", (skill_id,))
                conn.commit()
                return res.rowcount > 0

    # ── Connectors ─────────────────────────────────────────────────────────
    def get_connectors(self) -> list[ConnectorModel]:
        now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if self.engine == "postgres":
            with self._get_pg_conn() as conn:
                rows = conn.execute("SELECT * FROM connectors ORDER BY name").fetchall()
                return [ConnectorModel(
                    id=r["id"], name=r["name"], type=r["type"] or "MCP",
                    category=r.get("category", "Featured") or "Featured",
                    developer=r.get("developer", "Developer") or "Developer",
                    icon=r["icon"] or "Globe",
                    description=r["description"] or "",
                    server_url=r.get("server_url"),
                    command=r["command"],
                    args=r["args"] if isinstance(r["args"], list) else json.loads(r["args"] or "[]"),
                    env=r["env"] if isinstance(r["env"], dict) else json.loads(r["env"] or "{}"),
                    status=r["status"] or "disconnected",
                    account=r.get("account"),
                    enabled=bool(r["enabled"]),
                    config=r["config"] if isinstance(r["config"], dict) else json.loads(r["config"] or "{}"),
                    updated_at=str(r["updated_at"] or now_str)
                ) for r in rows]
        else:
            with self._get_sqlite_conn() as conn:
                rows = conn.execute("SELECT * FROM connectors ORDER BY name").fetchall()
                return [ConnectorModel(
                    id=r["id"], name=r["name"], type=r["type"] or "MCP",
                    category=r["category"] if "category" in r.keys() and r["category"] else "Featured",
                    developer=r["developer"] if "developer" in r.keys() and r["developer"] else "Developer",
                    icon=r["icon"] or "Globe",
                    description=r["description"] or "",
                    server_url=r["server_url"] if "server_url" in r.keys() else None,
                    command=r["command"],
                    args=json.loads(r["args"] or "[]"),
                    env=json.loads(r["env"] or "{}"),
                    status=r["status"] or "disconnected",
                    account=r["account"] if "account" in r.keys() else None,
                    enabled=bool(r["enabled"]),
                    config=json.loads(r["config"] or "{}"),
                    updated_at=str(r["updated_at"] or now_str)
                ) for r in rows]

    def save_connector(self, connector: ConnectorModel) -> ConnectorModel:
        cid = connector.id or connector.name.lower().replace(" ", "-")
        now = datetime.now(timezone.utc)
        if self.engine == "postgres":
            import psycopg
            with self._get_pg_conn() as conn:
                conn.execute("""
                    INSERT INTO connectors (id, name, type, category, developer, icon, description, server_url, command, args, env, status, account, enabled, config, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        name = EXCLUDED.name, type = EXCLUDED.type, category = EXCLUDED.category,
                        developer = EXCLUDED.developer, icon = EXCLUDED.icon, description = EXCLUDED.description,
                        server_url = EXCLUDED.server_url, command = EXCLUDED.command, args = EXCLUDED.args,
                        env = EXCLUDED.env, status = EXCLUDED.status, account = EXCLUDED.account,
                        enabled = EXCLUDED.enabled, config = EXCLUDED.config, updated_at = EXCLUDED.updated_at
                """, (
                    cid, connector.name, connector.type, connector.category, connector.developer,
                    connector.icon, connector.description, connector.server_url, connector.command,
                    psycopg.types.json.Jsonb(connector.args), psycopg.types.json.Jsonb(connector.env),
                    connector.status, connector.account, connector.enabled,
                    psycopg.types.json.Jsonb(connector.config), now
                ))
                conn.commit()
        else:
            with self._get_sqlite_conn() as conn:
                conn.execute("""
                    INSERT INTO connectors (id, name, type, category, developer, icon, description, server_url, command, args, env, status, account, enabled, config, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        name = excluded.name, type = excluded.type, category = excluded.category,
                        developer = excluded.developer, icon = excluded.icon, description = excluded.description,
                        server_url = excluded.server_url, command = excluded.command, args = excluded.args,
                        env = excluded.env, status = excluded.status, account = excluded.account,
                        enabled = excluded.enabled, config = excluded.config, updated_at = excluded.updated_at
                """, (
                    cid, connector.name, connector.type, connector.category, connector.developer,
                    connector.icon, connector.description, connector.server_url, connector.command,
                    json.dumps(connector.args), json.dumps(connector.env), connector.status,
                    connector.account, int(connector.enabled), json.dumps(connector.config), str(now)
                ))
                conn.commit()
        connector.id = cid
        return connector

    def delete_connector(self, connector_id: str) -> bool:
        if self.engine == "postgres":
            with self._get_pg_conn() as conn:
                res = conn.execute("DELETE FROM connectors WHERE id = %s", (connector_id,))
                conn.commit()
                return res.rowcount > 0
        else:
            with self._get_sqlite_conn() as conn:
                res = conn.execute("DELETE FROM connectors WHERE id = ?", (connector_id,))
                conn.commit()
                return res.rowcount > 0

    # ── Documents & Vector Search ──────────────────────────────────────────
    def add_document(self, doc: DocumentModel) -> int:
        now = datetime.now(timezone.utc)
        if self.engine == "postgres":
            import psycopg
            with self._get_pg_conn() as conn:
                row = conn.execute("""
                    INSERT INTO documents (title, content, embedding, source, metadata, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id
                """, (doc.title, doc.content, doc.embedding, doc.source, psycopg.types.json.Jsonb(doc.metadata), now, now)).fetchone()
                conn.commit()
                return row["id"]
        else:
            emb_str = json.dumps(doc.embedding) if doc.embedding else None
            meta_str = json.dumps(doc.metadata) if doc.metadata else "{}"
            with self._get_sqlite_conn() as conn:
                cur = conn.execute("""
                    INSERT INTO documents (title, content, embedding, source, metadata, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (doc.title, doc.content, emb_str, doc.source, meta_str, str(now), str(now)))
                conn.commit()
                return cur.lastrowid

    def list_documents(self, limit: int = 50) -> list[DocumentModel]:
        if self.engine == "postgres":
            with self._get_pg_conn() as conn:
                rows = conn.execute("SELECT id, title, content, source, metadata, created_at FROM documents ORDER BY id DESC LIMIT %s", (limit,)).fetchall()
                return [DocumentModel(
                    id=r["id"], title=r["title"], content=r["content"], source=r["source"],
                    metadata=r["metadata"] or {}, created_at=str(r["created_at"])
                ) for r in rows]
        else:
            with self._get_sqlite_conn() as conn:
                rows = conn.execute("SELECT id, title, content, source, metadata, created_at FROM documents ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
                return [DocumentModel(
                    id=r["id"], title=r["title"], content=r["content"], source=r["source"],
                    metadata=json.loads(r["metadata"] or "{}"), created_at=str(r["created_at"])
                ) for r in rows]

    def delete_document(self, doc_id: int) -> bool:
        if self.engine == "postgres":
            with self._get_pg_conn() as conn:
                res = conn.execute("DELETE FROM documents WHERE id = %s", (doc_id,))
                conn.commit()
                return res.rowcount > 0
        else:
            with self._get_sqlite_conn() as conn:
                res = conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
                conn.commit()
                return res.rowcount > 0

    def search_similar(self, embedding: list[float], limit: int = 5) -> list[dict]:
        """Search similar document chunks via pgvector or in-memory cosine fallback."""
        if not embedding:
            return []
        if self.engine == "postgres":
            with self._get_pg_conn() as conn:
                rows = conn.execute("""
                    SELECT id, title, content, source, metadata, 1 - (embedding <=> %s::vector) AS similarity
                    FROM documents
                    WHERE embedding IS NOT NULL
                    ORDER BY embedding <=> %s::vector
                    LIMIT %s
                """, (embedding, embedding, limit)).fetchall()
                return [dict(r) for r in rows]
        else:
            with self._get_sqlite_conn() as conn:
                rows = conn.execute("SELECT id, title, content, source, metadata, embedding FROM documents WHERE embedding IS NOT NULL").fetchall()
                scored = []
                for r in rows:
                    doc_emb = json.loads(r["embedding"]) if r["embedding"] else None
                    if doc_emb:
                        sim = cosine_similarity(embedding, doc_emb)
                        scored.append({
                            "id": r["id"],
                            "title": r["title"],
                            "content": r["content"],
                            "source": r["source"],
                            "metadata": json.loads(r["metadata"] or "{}"),
                            "similarity": sim
                        })
                scored.sort(key=lambda x: x["similarity"], reverse=True)
                return scored[:limit]

    # ── Knowledge Graph ───────────────────────────────────────────────────
    def get_knowledge_graph(self) -> KnowledgeGraphData:
        if self.engine == "postgres":
            with self._get_pg_conn() as conn:
                n_rows = conn.execute("SELECT * FROM graph_nodes").fetchall()
                e_rows = conn.execute("SELECT * FROM graph_edges").fetchall()
                nodes = [GraphNode(id=r["id"], label=r["label"], type=r["type"], properties=r["properties"] or {}) for r in n_rows]
                edges = [GraphEdge(id=r["id"], source=r["source"], target=r["target"], relationship=r["relationship"], weight=float(r["weight"] or 1.0)) for r in e_rows]
                return KnowledgeGraphData(nodes=nodes, edges=edges)
        else:
            with self._get_sqlite_conn() as conn:
                n_rows = conn.execute("SELECT * FROM graph_nodes").fetchall()
                e_rows = conn.execute("SELECT * FROM graph_edges").fetchall()
                nodes = [GraphNode(id=r["id"], label=r["label"], type=r["type"], properties=json.loads(r["properties"] or "{}")) for r in n_rows]
                edges = [GraphEdge(id=r["id"], source=r["source"], target=r["target"], relationship=r["relationship"], weight=float(r["weight"] or 1.0)) for r in e_rows]
                return KnowledgeGraphData(nodes=nodes, edges=edges)

    def save_graph_node(self, node: GraphNode):
        if self.engine == "postgres":
            import psycopg
            with self._get_pg_conn() as conn:
                conn.execute("""
                    INSERT INTO graph_nodes (id, label, type, properties)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET label = EXCLUDED.label, type = EXCLUDED.type, properties = EXCLUDED.properties
                """, (node.id, node.label, node.type, psycopg.types.json.Jsonb(node.properties)))
                conn.commit()
        else:
            with self._get_sqlite_conn() as conn:
                conn.execute("""
                    INSERT INTO graph_nodes (id, label, type, properties)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET label = excluded.label, type = excluded.type, properties = excluded.properties
                """, (node.id, node.label, node.type, json.dumps(node.properties)))
                conn.commit()

    def save_graph_edge(self, edge: GraphEdge):
        if self.engine == "postgres":
            with self._get_pg_conn() as conn:
                conn.execute("""
                    INSERT INTO graph_edges (id, source, target, relationship, weight)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET source = EXCLUDED.source, target = EXCLUDED.target, relationship = EXCLUDED.relationship, weight = EXCLUDED.weight
                """, (edge.id, edge.source, edge.target, edge.relationship, edge.weight))
                conn.commit()
        else:
            with self._get_sqlite_conn() as conn:
                conn.execute("""
                    INSERT INTO graph_edges (id, source, target, relationship, weight)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET source = excluded.source, target = excluded.target, relationship = excluded.relationship, weight = excluded.weight
                """, (edge.id, edge.source, edge.target, edge.relationship, edge.weight))
                conn.commit()

    # ── Memories ───────────────────────────────────────────────────────────
    def get_memories(self, limit: int = 50) -> list[MemoryModel]:
        if self.engine == "postgres":
            with self._get_pg_conn() as conn:
                rows = conn.execute("SELECT * FROM memories ORDER BY importance DESC, id DESC LIMIT %s", (limit,)).fetchall()
                return [MemoryModel(id=r["id"], content=r["content"], category=r["category"], importance=r["importance"], created_at=str(r["created_at"])) for r in rows]
        else:
            with self._get_sqlite_conn() as conn:
                rows = conn.execute("SELECT * FROM memories ORDER BY importance DESC, id DESC LIMIT ?", (limit,)).fetchall()
                return [MemoryModel(id=r["id"], content=r["content"], category=r["category"], importance=r["importance"], created_at=str(r["created_at"])) for r in rows]

    def add_memory(self, memory: MemoryModel) -> int:
        now = datetime.now(timezone.utc)
        if self.engine == "postgres":
            with self._get_pg_conn() as conn:
                row = conn.execute("INSERT INTO memories (content, category, importance, created_at) VALUES (%s, %s, %s, %s) RETURNING id",
                                   (memory.content, memory.category, memory.importance, now)).fetchone()
                conn.commit()
                return row["id"]
        else:
            with self._get_sqlite_conn() as conn:
                cur = conn.execute("INSERT INTO memories (content, category, importance, created_at) VALUES (?, ?, ?, ?)",
                                   (memory.content, memory.category, memory.importance, str(now)))
                conn.commit()
                return cur.lastrowid

    def delete_memory(self, memory_id: int) -> bool:
        if self.engine == "postgres":
            with self._get_pg_conn() as conn:
                res = conn.execute("DELETE FROM memories WHERE id = %s", (memory_id,))
                conn.commit()
                return res.rowcount > 0
        else:
            with self._get_sqlite_conn() as conn:
                res = conn.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
                conn.commit()
                return res.rowcount > 0

    # ── Conversations ─────────────────────────────────────────────────────
    def get_or_create_conversation(self, conversation_id: str, title: str = "New Chat", model: str = "Nemotron 550B") -> str:
        now = datetime.now(timezone.utc)
        if self.engine == "postgres":
            with self._get_pg_conn() as conn:
                conn.execute("""
                    INSERT INTO conversations (id, title, model, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET updated_at = EXCLUDED.updated_at
                """, (conversation_id, title, model, now, now))
                conn.commit()
        else:
            with self._get_sqlite_conn() as conn:
                conn.execute("""
                    INSERT INTO conversations (id, title, model, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET updated_at = excluded.updated_at
                """, (conversation_id, title, model, str(now), str(now)))
                conn.commit()
        return conversation_id

    def list_conversations(self) -> list[ConversationSummary]:
        if self.engine == "postgres":
            with self._get_pg_conn() as conn:
                rows = conn.execute("""
                    SELECT c.id, c.title, c.model, c.created_at, c.updated_at, COUNT(m.id) as message_count
                    FROM conversations c
                    LEFT JOIN messages m ON c.id = m.conversation_id
                    GROUP BY c.id
                    ORDER BY c.updated_at DESC
                """).fetchall()
                return [ConversationSummary(
                    id=r["id"], title=r["title"], model=r["model"],
                    created_at=str(r["created_at"]), updated_at=str(r["updated_at"]),
                    message_count=r["message_count"]
                ) for r in rows]
        else:
            with self._get_sqlite_conn() as conn:
                rows = conn.execute("""
                    SELECT c.id, c.title, c.model, c.created_at, c.updated_at, COUNT(m.id) as message_count
                    FROM conversations c
                    LEFT JOIN messages m ON c.id = m.conversation_id
                    GROUP BY c.id
                    ORDER BY c.updated_at DESC
                """).fetchall()
                return [ConversationSummary(
                    id=r["id"], title=r["title"], model=r["model"],
                    created_at=str(r["created_at"]), updated_at=str(r["updated_at"]),
                    message_count=r["message_count"]
                ) for r in rows]

    def add_message(self, msg: ConversationMessage) -> int:
        now = datetime.now(timezone.utc)
        if self.engine == "postgres":
            import psycopg
            with self._get_pg_conn() as conn:
                row = conn.execute("""
                    INSERT INTO messages (conversation_id, role, content, tool_calls, model, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s) RETURNING id
                """, (msg.conversation_id, msg.role, msg.content, psycopg.types.json.Jsonb(msg.tool_calls) if msg.tool_calls else None, msg.model, now)).fetchone()
                conn.commit()
                return row["id"]
        else:
            tc_str = json.dumps(msg.tool_calls) if msg.tool_calls else None
            with self._get_sqlite_conn() as conn:
                cur = conn.execute("""
                    INSERT INTO messages (conversation_id, role, content, tool_calls, model, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (msg.conversation_id, msg.role, msg.content, tc_str, msg.model, str(now)))
                conn.commit()
                return cur.lastrowid

    def get_messages(self, conversation_id: str) -> list[ConversationMessage]:
        if self.engine == "postgres":
            with self._get_pg_conn() as conn:
                rows = conn.execute("SELECT * FROM messages WHERE conversation_id = %s ORDER BY id ASC", (conversation_id,)).fetchall()
                return [ConversationMessage(
                    id=r["id"], conversation_id=r["conversation_id"], role=r["role"],
                    content=r["content"], tool_calls=r["tool_calls"], model=r["model"],
                    created_at=str(r["created_at"])
                ) for r in rows]
        else:
            with self._get_sqlite_conn() as conn:
                rows = conn.execute("SELECT * FROM messages WHERE conversation_id = ? ORDER BY id ASC", (conversation_id,)).fetchall()
                return [ConversationMessage(
                    id=r["id"], conversation_id=r["conversation_id"], role=r["role"],
                    content=r["content"], tool_calls=json.loads(r["tool_calls"]) if r["tool_calls"] else None,
                    model=r["model"], created_at=str(r["created_at"])
                ) for r in rows]

    # ── Settings & In-App Stored Credentials ──────────────────────────────
    def get_setting(self, key: str, default: Optional[str] = None) -> Optional[str]:
        if self.engine == "postgres":
            with self._get_pg_conn() as conn:
                row = conn.execute("SELECT value FROM settings WHERE key = %s", (key,)).fetchone()
                return row["value"] if row else default
        else:
            with self._get_sqlite_conn() as conn:
                row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
                return row["value"] if row else default

    def set_setting(self, key: str, value: str):
        if self.engine == "postgres":
            with self._get_pg_conn() as conn:
                conn.execute("""
                    INSERT INTO settings (key, value) VALUES (%s, %s)
                    ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value
                """, (key, value))
                conn.commit()
        else:
            with self._get_sqlite_conn() as conn:
                conn.execute("""
                    INSERT INTO settings (key, value) VALUES (?, ?)
                    ON CONFLICT(key) DO UPDATE SET value = excluded.value
                """, (key, value))
                conn.commit()



_db_instance: Optional[DatabaseManager] = None

def get_db() -> DatabaseManager:
    global _db_instance
    if _db_instance is None:
        _db_instance = DatabaseManager()
        _db_instance.init_db()
    return _db_instance
