"""Knowledge base, semantic search, and knowledge graph API endpoints."""
from typing import Optional, Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.knowledge import get_knowledge_service, get_graph_service

router = APIRouter()


class IngestRequest(BaseModel):
    title: str
    content: str
    source: str = "manual"
    metadata: dict[str, Any] = Field(default_factory=dict)


class SearchRequest(BaseModel):
    query: str
    limit: int = 5


@router.post("/knowledge/ingest")
def ingest_document(req: IngestRequest):
    """Ingest text into the knowledge base, chunking, embedding, and linking to graph."""
    ks = get_knowledge_service()
    try:
        chunk_ids = ks.ingest_text(
            title=req.title,
            content=req.content,
            source=req.source,
            metadata=req.metadata
        )
        return {"status": "success", "chunks_created": len(chunk_ids), "chunk_ids": chunk_ids}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/knowledge/documents")
def list_documents(limit: int = 50):
    """List ingested knowledge documents."""
    ks = get_knowledge_service()
    return ks.list_documents(limit=limit)


@router.delete("/knowledge/documents/{doc_id}")
def delete_document(doc_id: int):
    """Delete a document chunk."""
    ks = get_knowledge_service()
    success = ks.delete_document(doc_id)
    if not success:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"status": "deleted", "id": doc_id}


@router.post("/knowledge/search")
def search_knowledge_endpoint(req: SearchRequest):
    """Semantic vector search over personal knowledge base."""
    ks = get_knowledge_service()
    return ks.search_knowledge(req.query, limit=req.limit)


@router.get("/knowledge/graph")
def get_knowledge_graph_endpoint():
    """Retrieve all nodes and edges for the Knowledge Graph visualizer."""
    graph_svc = get_graph_service()
    return graph_svc.get_graph()
