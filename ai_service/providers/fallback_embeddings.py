"""
Fallback Embedding Provider.
Wraps a primary provider and falls back to a secondary provider on error.
"""

import logging
from typing import List

from core.interfaces.embedding_provider import EmbeddingProvider

logger = logging.getLogger(__name__)


class FallbackEmbeddingProvider(EmbeddingProvider):
    """
    Wrapper that tries primary provider first, then fallback.
    """

    def __init__(
        self,
        primary: EmbeddingProvider,
        fallback: EmbeddingProvider,
    ):
        self._primary = primary
        self._fallback = fallback
        
        # We assume fallback has same/compatible dimension, or we warn?
        # For RAG, mixing dimensions usually breaks things unless we project.
        # But if the primary fails 100%, we might just be using fallback.
        # Ideally dimensions match.
        if self._primary.dimension != self._fallback.dimension:
            logger.warning(
                "FallbackEmbeddingProvider: Dimension mismatch! Primary=%d, Fallback=%d. "
                "Vectors might be incompatible in the same index.",
                self._primary.dimension, self._fallback.dimension
            )
        
        logger.info(
            "FallbackEmbeddingProvider initialized: %s -> %s",
            primary.provider_name, fallback.provider_name
        )

    @property
    def provider_name(self) -> str:
        return f"{self._primary.provider_name}_with_fallback"

    @property
    def dimension(self) -> int:
        return self._primary.dimension

    async def embed_text(self, text: str) -> List[float]:
        """Embed a single text with fallback."""
        try:
            return await self._primary.embed_text(text)
        except Exception as e:
            logger.warning(
                "Primary embed_text provider (%s) failed: %s. Switching to fallback (%s).",
                self._primary.provider_name, str(e), self._fallback.provider_name
            )
            return await self._fallback.embed_text(text)

    async def embed_query(self, text: str) -> List[float]:
        """Embed a single query with fallback."""
        try:
            return await self._primary.embed_query(text)
        except Exception as e:
            logger.warning(
                "Primary embedding provider (%s) failed: %s. Switching to fallback (%s).",
                self._primary.provider_name, str(e), self._fallback.provider_name
            )
            return await self._fallback.embed_query(text)

    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Embed a batch of texts with fallback."""
        try:
            return await self._primary.embed_batch(texts)
        except Exception as e:
            logger.warning(
                "Primary batch embedding provider (%s) failed: %s. Switching to fallback (%s).",
                self._primary.provider_name, str(e), self._fallback.provider_name
            )
            return await self._fallback.embed_batch(texts)
