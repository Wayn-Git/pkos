"""Knowledge Graph extraction and management for PKOS."""
import re
import uuid
import logging
from typing import Optional
from backend.db import get_db, GraphNode, GraphEdge, KnowledgeGraphData

logger = logging.getLogger("pkos.graph")


class KnowledgeGraphService:
    def __init__(self):
        self.db = get_db()

    def get_graph(self) -> KnowledgeGraphData:
        return self.db.get_knowledge_graph()

    def extract_and_update_graph(self, title: str, text: str, source: str = "document") -> tuple[list[GraphNode], list[GraphEdge]]:
        """Extract key entities, topics, and relationships from text and insert into knowledge graph."""
        nodes_created = []
        edges_created = []

        # 1. Create a Document Node
        doc_node_id = f"doc-{uuid.uuid4().hex[:8]}"
        doc_node = GraphNode(
            id=doc_node_id,
            label=title[:40],
            type="document",
            properties={"source": source, "length": len(text)}
        )
        self.db.save_graph_node(doc_node)
        nodes_created.append(doc_node)

        # 2. Extract potential entities/keywords (capitalized terms, markdown headings, tech terms)
        headings = re.findall(r"^#{1,3}\s+(.+)$", text, re.MULTILINE)
        capitalized_words = re.findall(r"\b[A-Z][a-zA-Z0-9_\-\.]{2,}\b", text)
        
        # Filter common stopwords
        stopwords = {"The", "This", "That", "There", "When", "What", "Where", "Which", "With", "From", "Into", "About", "Some", "Your", "Have", "Will", "Each", "All", "Any", "For", "And", "Not", "You", "Our", "They", "Then", "More"}
        entities = set([h.strip() for h in headings if len(h.strip()) > 2] + [w for w in capitalized_words if w not in stopwords])
        
        # Limit to top 5 entities per document chunk
        top_entities = list(entities)[:6]

        for ent in top_entities:
            ent_id = f"entity-{re.sub(r'[^a-zA-Z0-9]', '_', ent.lower())}"
            ent_node = GraphNode(
                id=ent_id,
                label=ent,
                type="topic" if ent in headings else "entity",
                properties={"mentions": 1}
            )
            self.db.save_graph_node(ent_node)
            nodes_created.append(ent_node)

            # Create edge between document and entity
            edge_id = f"edge-{doc_node_id}-{ent_id}"
            edge = GraphEdge(
                id=edge_id,
                source=doc_node_id,
                target=ent_id,
                relationship="contains_topic" if ent in headings else "references",
                weight=1.0
            )
            self.db.save_graph_edge(edge)
            edges_created.append(edge)

        return nodes_created, edges_created


_graph_service: Optional[KnowledgeGraphService] = None

def get_graph_service() -> KnowledgeGraphService:
    global _graph_service
    if _graph_service is None:
        _graph_service = KnowledgeGraphService()
    return _graph_service
