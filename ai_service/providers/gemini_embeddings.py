"""
Google Gemini embedding provider implementation.

Uses the official google-genai SDK with gemini-embedding-001 model.
"""

import logging
from typing import List

from google import genai
from google.genai import types

from core.interfaces.embedding_provider import EmbeddingProvider

logger = logging.getLogger(__name__)

# gemini-embedding-001 produces 3072-dimensional vectors by default
_GEMINI_EMBEDDING_DIMENSION = 3072


class GeminiEmbeddings(EmbeddingProvider):
    """
    Concrete embedding provider using Google gemini-embedding-001.

    Uses the new google-genai SDK with Client architecture.
    Supports single and batch embedding with task type differentiation.
    """

    def __init__(self, api_key: str, model_name: str = "gemini-embedding-001"):
        self._client = genai.Client(api_key=api_key)
        self._model_name = model_name
        logger.info("GeminiEmbeddings initialized with model: %s", model_name)

    async def embed_text(self, text: str) -> List[float]:
        """Embed a single text string (for document indexing)."""
        try:
            result = self._client.models.embed_content(
                model=self._model_name,
                contents=text,
                config=types.EmbedContentConfig(
                    task_type="RETRIEVAL_DOCUMENT",
                ),
            )
            return result.embeddings[0].values
        except Exception as e:
            logger.error("Gemini embedding failed: %s", e)
            raise

    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Embed multiple texts efficiently (for document indexing)."""
        if not texts:
            return []

        try:
            result = self._client.models.embed_content(
                model=self._model_name,
                contents=texts,
                config=types.EmbedContentConfig(
                    task_type="RETRIEVAL_DOCUMENT",
                ),
            )
            return [e.values for e in result.embeddings]
        except Exception as e:
            logger.error("Gemini batch embedding failed: %s", e)
            raise

    async def embed_query(self, text: str) -> List[float]:
        """Embed a query (uses RETRIEVAL_QUERY task type for better matching)."""
        try:
            result = self._client.models.embed_content(
                model=self._model_name,
                contents=text,
                config=types.EmbedContentConfig(
                    task_type="RETRIEVAL_QUERY",
                ),
            )
            return result.embeddings[0].values
        except Exception as e:
            logger.error("Gemini query embedding failed: %s", e)
            raise

    @property
    def dimension(self) -> int:
        return _GEMINI_EMBEDDING_DIMENSION
