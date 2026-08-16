"""Pydantic schemas and database models for PKOS."""
from typing import Any, Optional
from pydantic import BaseModel, Field


class DocumentModel(BaseModel):
    id: Optional[int] = None
    title: str = "Untitled"
    content: str
    embedding: Optional[list[float]] = None
    source: str = "manual"
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class SkillModel(BaseModel):
    id: Optional[str] = None
    name: str
    description: str = ""
    prompt: str = ""
    author: str = "User"
    category: str = "Personal"  # Personal | Productivity | System
    icon: str = "FileText"
    enabled: bool = True
    updated_at: Optional[str] = None


class ConnectorModel(BaseModel):
    id: str
    name: str
    type: str = "MCP"
    category: str = "Featured"  # Featured | Installed | Custom
    developer: str = "Developer"
    icon: str = "Globe"
    description: str = ""
    server_url: Optional[str] = None
    command: Optional[str] = None
    args: list[str] = Field(default_factory=list)
    env: dict[str, str] = Field(default_factory=dict)
    status: str = "disconnected"  # connected | disconnected | error
    account: Optional[str] = None  # e.g. Wayn-Git, sjaramway@...
    enabled: bool = True
    config: dict[str, Any] = Field(default_factory=dict)
    updated_at: Optional[str] = None


class MemoryModel(BaseModel):
    id: Optional[int] = None
    content: str
    category: str = "general"
    importance: int = 1
    created_at: Optional[str] = None


class GraphNode(BaseModel):
    id: str
    label: str
    type: str = "entity"  # entity | topic | document | source
    properties: dict[str, Any] = Field(default_factory=dict)


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    relationship: str = "related_to"
    weight: float = 1.0


class KnowledgeGraphData(BaseModel):
    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)


class ConversationMessage(BaseModel):
    id: Optional[int] = None
    conversation_id: str
    role: str  # user | assistant | system | tool
    content: str
    tool_calls: Optional[list[dict[str, Any]]] = None
    model: Optional[str] = None
    created_at: Optional[str] = None


class ConversationSummary(BaseModel):
    id: str
    title: str
    model: str
    created_at: str
    updated_at: str
    message_count: int = 0
