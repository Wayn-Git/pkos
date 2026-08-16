"""Knowledge base ingestion, semantic search, and document management service."""
import logging
from typing import Optional, Any
from backend.db import get_db, DocumentModel
from backend.knowledge.embeddings import get_embedding_service
from backend.knowledge.graph import get_graph_service

logger = logging.getLogger("pkos.knowledge")


class KnowledgeService:
    def __init__(self):
        self.db = get_db()
        self.embedder = get_embedding_service()
        self.graph = get_graph_service()

    def chunk_text(self, text: str, chunk_size: int = 800, overlap: int = 100) -> list[str]:
        """Split text into overlapping chunks."""
        if not text or len(text) <= chunk_size:
            return [text] if text else []
        
        chunks = []
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]
            if chunk.strip():
                chunks.append(chunk.strip())
            start += chunk_size - overlap
        return chunks

    def ingest_text(
        self,
        title: str,
        content: str,
        source: str = "manual",
        metadata: Optional[dict[str, Any]] = None
    ) -> list[int]:
        """Ingest text, split into chunks, embed, save to vector store and knowledge graph."""
        if not content or not content.strip():
            return []
        
        metadata = metadata or {}
        chunks = self.chunk_text(content)
        doc_ids = []

        # Generate embeddings
        embeddings = self.embedder.embed_documents(chunks)

        for i, (chunk, emb) in enumerate(zip(chunks, embeddings)):
            chunk_title = f"{title} (Part {i+1}/{len(chunks)})" if len(chunks) > 1 else title
            chunk_meta = {**metadata, "chunk_index": i, "total_chunks": len(chunks), "parent_title": title}
            
            doc = DocumentModel(
                title=chunk_title,
                content=chunk,
                embedding=emb,
                source=source,
                metadata=chunk_meta
            )
            doc_id = self.db.add_document(doc)
            doc_ids.append(doc_id)

        # Update Knowledge Graph
        try:
            self.graph.extract_and_update_graph(title, content, source=source)
        except Exception as e:
            logger.warning(f"Error extracting knowledge graph for {title}: {e}")

        logger.info(f"Ingested '{title}' into {len(doc_ids)} chunks.")
        return doc_ids

    def search_knowledge(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        """Search the knowledge base using semantic vector similarity."""
        if not query or not query.strip():
            return []
        
        query_emb = self.embedder.embed_text(query)
        results = self.db.search_similar(query_emb, limit=limit)
        return results

    def list_documents(self, limit: int = 50) -> list[DocumentModel]:
        return self.db.list_documents(limit=limit)

    def delete_document(self, doc_id: int) -> bool:
        return self.db.delete_document(doc_id)


_knowledge_service: Optional[KnowledgeService] = None

def get_knowledge_service() -> KnowledgeService:
    global _knowledge_service
    if _knowledge_service is None:
        _knowledge_service = KnowledgeService()
    return _knowledge_service
