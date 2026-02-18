"""
Voyage AI embedding provider implementation.

Uses a custom REST client to bypass SDK compatibility issues.
"""

import logging
from typing import List

from core.interfaces.embedding_provider import EmbeddingProvider
from providers.voyage_client import VoyageClient

logger = logging.getLogger(__name__)

# voyage-3 dimension
_VOYAGE_EMBEDDING_DIMENSION = 1024


class VoyageEmbeddings(EmbeddingProvider):
    """
    Concrete embedding provider using Voyage AI REST API.
    Default model: voyage-3
    """

    def __init__(self, api_key: str, model_name: str = "voyage-3"):
        self._client = VoyageClient(api_key=api_key)
        self._model_name = model_name
        logger.info("VoyageEmbeddings initialized with model: %s (REST mode)", model_name)

    @property
    def provider_name(self) -> str:
        return "voyage"

    async def embed_text(self, text: str) -> List[float]:
        """Embed a single text string (for document indexing)."""
        try:
            embeddings = await self._client.embed(
                texts=[text],
                model=self._model_name,
                input_type="document"
            )
            return embeddings[0]
        except Exception as e:
            logger.error("Voyage embedding failed: %s", e)
            raise

    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Embed multiple texts efficiently."""
        if not texts:
            return []

        try:
            return await self._client.embed(
                texts=texts,
                model=self._model_name,
                input_type="document"
            )
        except Exception as e:
            logger.error("Voyage batch embedding failed: %s", e)
            raise

    async def embed_query(self, text: str) -> List[float]:
        """Embed a query."""
        try:
            embeddings = await self._client.embed(
                texts=[text],
                model=self._model_name,
                input_type="query"
            )
            return embeddings[0]
        except Exception as e:
            logger.error("Voyage query embedding failed: %s", e)
            raise

    @property
    def dimension(self) -> int:
        if "lite" in self._model_name:
            return 512
        return _VOYAGE_EMBEDDING_DIMENSION
