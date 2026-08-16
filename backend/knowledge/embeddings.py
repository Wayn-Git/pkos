"""Embedding generation service for PKOS using NVIDIA NIM."""
import logging
from typing import Optional
from langchain_nvidia_ai_endpoints import NVIDIAEmbeddings
from backend.config import get_settings

logger = logging.getLogger("pkos.embeddings")


class EmbeddingService:
    def __init__(self):
        self.settings = get_settings()
        self._embedder: Optional[NVIDIAEmbeddings] = None
        self._init_embedder()

    def _init_embedder(self):
        if self.settings.nvidia_api_key:
            try:
                self._embedder = NVIDIAEmbeddings(
                    model=self.settings.embedding_model,
                    api_key=self.settings.nvidia_api_key,
                )
                logger.info(f"NVIDIAEmbeddings initialized with model {self.settings.embedding_model}")
            except Exception as e:
                logger.warning(f"Failed to initialize NVIDIAEmbeddings: {e}")
                self._embedder = None

    def embed_text(self, text: str) -> list[float]:
        """Embed a single query or document."""
        if not text or not text.strip():
            return []
        if self._embedder:
            try:
                return self._embedder.embed_query(text)
            except Exception as e:
                logger.error(f"Error calling NVIDIAEmbeddings: {e}")
        # Deterministic lightweight hash-based fallback embedding if no API key / offline
        return self._fallback_embedding(text)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed multiple documents."""
        if not texts:
            return []
        if self._embedder:
            try:
                return self._embedder.embed_documents(texts)
            except Exception as e:
                logger.error(f"Error batch embedding with NVIDIAEmbeddings: {e}")
        return [self._fallback_embedding(t) for t in texts]

    def _fallback_embedding(self, text: str, dim: int = 1024) -> list[float]:
        """Pseudo-vector for offline zero-cloud test execution."""
        import hashlib
        import math
        vec = [0.0] * dim
        tokens = text.lower().split()
        for i, token in enumerate(tokens):
            h = int(hashlib.md5(token.encode("utf-8")).hexdigest(), 16)
            idx = h % dim
            vec[idx] += 1.0 / (1.0 + math.log(i + 1))
        # Normalize
        norm = math.sqrt(sum(x * x for x in vec))
        if norm > 0:
            vec = [x / norm for x in vec]
        return vec


_embedding_service: Optional[EmbeddingService] = None

def get_embedding_service() -> EmbeddingService:
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service
