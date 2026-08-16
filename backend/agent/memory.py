"""Long-term memory management and automatic extraction for PKOS."""
import re
import logging
from typing import Optional
from backend.db import get_db, MemoryModel

logger = logging.getLogger("pkos.agent.memory")


class MemoryService:
    def __init__(self):
        self.db = get_db()

    def get_relevant_memories(self, query: str = "", limit: int = 10) -> list[MemoryModel]:
        """Fetch important memories."""
        return self.db.get_memories(limit=limit)

    def extract_and_store_memory(self, user_message: str) -> Optional[MemoryModel]:
        """Extract explicit preferences, personal facts, or projects mentioned by user."""
        # Simple high-signal pattern matching for instant zero-latency memory capture
        patterns = [
            (r"(?:remember that|my name is|i prefer|i like|i always|i work on|my project is|i am using)\s+(.+)", "preference", 2),
            (r"(?:note that|keep in mind that)\s+(.+)", "note", 1),
            (r"(?:my email is|my github is|my handle is)\s+(.+)", "contact", 2),
        ]
        
        for pat, cat, importance in patterns:
            match = re.search(pat, user_message, re.IGNORECASE)
            if match:
                fact = match.group(1).strip()
                if len(fact) > 5:
                    mem = MemoryModel(content=fact, category=cat, importance=importance)
                    self.db.add_memory(mem)
                    logger.info(f"Captured long-term memory: {fact}")
                    return mem
        return None


_memory_service: Optional[MemoryService] = None

def get_memory_service() -> MemoryService:
    global _memory_service
    if _memory_service is None:
        _memory_service = MemoryService()
    return _memory_service
