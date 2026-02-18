"""
OpenRouter Embeddings provider implementation.
Uses the OpenAI SDK compatible endpoint.
"""

import logging
from typing import List

from openai import AsyncOpenAI

from core.interfaces.embedding_provider import EmbeddingProvider

logger = logging.getLogger(__name__)


class OpenRouterEmbeddings(EmbeddingProvider):
    """
    Concrete Embedding provider using OpenRouter API.
    """

    def __init__(
        self,
        api_key: str,
        model_name: str = "openai/text-embedding-3-small",
        dimensions: int = 1536,
        site_url: str = "http://localhost:3000",
        site_name: str = "Onboarding Assistant",
    ):
        self._client = AsyncOpenAI(
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1",
            default_headers={
                "HTTP-Referer": site_url,
                "X-Title": site_name,
            },
        )
        self._model_name = model_name
        self._dimension = dimensions
        
        logger.info("OpenRouterEmbeddings initialized: %s (dim=%d)", model_name, dimensions)

    @property
    def provider_name(self) -> str:
        return "openrouter"

    @property
    def dimension(self) -> int:
        return self._dimension

    async def embed_text(self, text: str) -> List[float]:
        """Embed a single document text."""
        # For OpenAI/OpenRouter, text and query embeddings are same endpoint
        return await self.embed_query(text)

    async def embed_query(self, text: str) -> List[float]:
        """Embed a single query string."""
        try:
            # Check if model supports dimensions (text-embedding-3 mostly)
            kwargs = {"model": self._model_name, "input": text}
            if "text-embedding-3" in self._model_name:
                kwargs["dimensions"] = self._dimension

            response = await self._client.embeddings.create(**kwargs)
            return response.data[0].embedding
        except Exception as e:
            logger.error("OpenRouter embedding failed: %s", str(e))
            raise e

    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Embed a batch of texts."""
        try:
            kwargs = {"model": self._model_name, "input": texts}
            if "text-embedding-3" in self._model_name:
                kwargs["dimensions"] = self._dimension

            response = await self._client.embeddings.create(**kwargs)
            # Sort by index to ensure order
            data = sorted(response.data, key=lambda x: x.index)
            return [d.embedding for d in data]
        except Exception as e:
            logger.error("OpenRouter batch embedding failed: %s", str(e))
            raise e
