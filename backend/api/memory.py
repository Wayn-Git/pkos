"""Memory management API endpoints."""
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.db import get_db, MemoryModel

router = APIRouter()


class MemoryCreateRequest(BaseModel):
    content: str
    category: str = "general"
    importance: int = 1


@router.get("/memory")
def list_memories(limit: int = 50):
    """List all stored user memories and extracted facts."""
    db = get_db()
    return db.get_memories(limit=limit)


@router.post("/memory")
def create_memory(req: MemoryCreateRequest):
    """Manually add a memory."""
    db = get_db()
    mem = MemoryModel(content=req.content, category=req.category, importance=req.importance)
    mid = db.add_memory(mem)
    mem.id = mid
    return mem


@router.delete("/memory/{memory_id}")
def delete_memory(memory_id: int):
    """Delete a memory."""
    db = get_db()
    success = db.delete_memory(memory_id)
    if not success:
        raise HTTPException(status_code=404, detail="Memory not found")
    return {"status": "deleted", "id": memory_id}
