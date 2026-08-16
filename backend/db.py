"""Postgres + pgvector knowledge base."""
import os
import psycopg
from psycopg.rows import dict_row
from pgvector.psycopg import register_vector

DB_URL = os.getenv("DATABASE_URL", "postgresql://localhost/pkos")

def get_conn():
    conn = psycopg.connect(DB_URL, row_factory=dict_row)
    try:
        register_vector(conn)
    except Exception:
        pass
    return conn

def init_db():
    with psycopg.connect(DB_URL) as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector;")
        conn.commit()
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id SERIAL PRIMARY KEY,
                content TEXT NOT NULL,
                embedding vector(1536),
                metadata JSONB DEFAULT '{}'::jsonb
            );
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
        """)
        conn.commit()

def add_document(content: str, embedding: list[float], metadata: dict = None):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO documents (content, embedding, metadata) VALUES (%s, %s, %s)",
            (content, embedding, psycopg.types.json.Jsonb(metadata or {}))
        )
        conn.commit()

def search_similar(embedding: list[float], limit: int = 5) -> list[dict]:
    with get_conn() as conn:
        return conn.execute(
            "SELECT content, metadata, 1 - (embedding <=> %s::vector) AS similarity "
            "FROM documents ORDER BY embedding <=> %s::vector LIMIT %s",
            (embedding, embedding, limit)
        ).fetchall()

def set_setting(key: str, value: str):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (%s, %s) "
            "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value",
            (key, value)
        )
        conn.commit()

def get_setting(key: str) -> str | None:
    with get_conn() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = %s", (key,)).fetchone()
        return row["value"] if row else None
