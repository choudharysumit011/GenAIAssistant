"""Abstract base class for embedding providers (SRP + DIP)."""

from abc import ABC, abstractmethod
from typing import List


class EmbeddingProvider(ABC):
    """
    Interface for text embedding providers.

    Implementations: GeminiEmbeddings, (future) OpenAIEmbeddings, SentenceTransformers
    """

    @abstractmethod
    async def embed_text(self, text: str) -> List[float]:
        """Embed a single text string into a vector."""
        ...

    @abstractmethod
    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Embed multiple texts into vectors (batch for efficiency)."""
        ...

    @property
    @abstractmethod
    def dimension(self) -> int:
        """Return the embedding vector dimension."""
        ...
