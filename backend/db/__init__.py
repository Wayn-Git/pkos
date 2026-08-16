"""Database package exports for PKOS."""
from backend.db.database import get_db, DatabaseManager, cosine_similarity
from backend.db.models import (
    DocumentModel, SkillModel, ConnectorModel, MemoryModel,
    GraphNode, GraphEdge, KnowledgeGraphData, ConversationMessage, ConversationSummary
)

def init_db():
    get_db().init_db()

def add_document(content: str, embedding: list[float] = None, metadata: dict = None, title: str = "Untitled", source: str = "manual"):
    db = get_db()
    return db.add_document(DocumentModel(
        title=title,
        content=content,
        embedding=embedding,
        source=source,
        metadata=metadata or {}
    ))

def search_similar(embedding: list[float], limit: int = 5):
    return get_db().search_similar(embedding, limit=limit)

def set_setting(key: str, value: str):
    # simple settings helper
    db = get_db()
    # store in settings table
    if db.engine == "postgres":
        with db._get_pg_conn() as conn:
            conn.execute("INSERT INTO settings (key, value) VALUES (%s, %s) ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value", (key, value))
            conn.commit()
    else:
        with db._get_sqlite_conn() as conn:
            conn.execute("INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value", (key, value))
            conn.commit()

def get_setting(key: str) -> str | None:
    db = get_db()
    if db.engine == "postgres":
        with db._get_pg_conn() as conn:
            row = conn.execute("SELECT value FROM settings WHERE key = %s", (key,)).fetchone()
            return row["value"] if row else None
    else:
        with db._get_sqlite_conn() as conn:
            row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
            return row["value"] if row else None
