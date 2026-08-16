"""Chat and conversation API endpoints with full thinking and action trace serialization."""
import uuid
from typing import Optional, Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.agent import get_agent_engine
from backend.db import get_db

router = APIRouter()


class ChatMessagePayload(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[ChatMessagePayload]
    model: Optional[str] = None
    conversation_id: Optional[str] = None
    enable_rag: bool = True


class ChatResponse(BaseModel):
    reply: str
    tool_calls: list[Any] = Field(default_factory=list)
    actions: list[Any] = Field(default_factory=list)
    thinking: Optional[str] = None
    context_sources: list[str] = Field(default_factory=list)


@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(req: ChatRequest):
    """Chat with the PKOS Agent powered by NVIDIA Nemotron 550B."""
    try:
        engine = get_agent_engine()
        msg_dicts = [{"role": m.role, "content": m.content} for m in req.messages]
        res = await engine.execute_chat(
            messages=msg_dicts,
            model_name=req.model,
            conversation_id=req.conversation_id,
            enable_knowledge_rag=req.enable_rag
        )
        return ChatResponse(
            reply=res["reply"],
            tool_calls=res.get("tool_calls", []),
            actions=res.get("actions", []),
            thinking=res.get("thinking", ""),
            context_sources=res.get("context_sources", [])
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/chat/conversations")
def list_conversations():
    """List all saved chat conversations."""
    db = get_db()
    return db.list_conversations()


@router.get("/chat/conversations/{conv_id}/messages")
def get_conversation_messages(conv_id: str):
    """Get message history for a specific conversation."""
    db = get_db()
    return db.get_messages(conv_id)
