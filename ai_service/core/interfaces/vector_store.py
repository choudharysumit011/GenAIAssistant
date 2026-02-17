"""Abstract base class for vector stores (SRP + DIP)."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any


@dataclass
class DocumentChunk:
    """A chunk of a document with its metadata."""
    id: str
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    embedding: Optional[List[float]] = None


@dataclass
class SearchResult:
    """A single search result from the vector store."""
    chunk: DocumentChunk
    score: float  # similarity score (higher = more similar)


class VectorStore(ABC):
    """
    Interface for vector database stores.

    Implementations: FAISSStore, (future) PineconeStore, WeaviateStore, MilvusStore
    """

    @abstractmethod
    async def add_chunks(self, chunks: List[DocumentChunk]) -> None:
        """Add document chunks (with embeddings) to the store."""
        ...

    @abstractmethod
    async def search(
        self,
        query_embedding: List[float],
        top_k: int = 3,
        filter_metadata: Optional[Dict[str, Any]] = None,
    ) -> List[SearchResult]:
        """Search for the most similar chunks to a query embedding."""
        ...

    @abstractmethod
    async def delete_by_metadata(self, metadata_filter: Dict[str, Any]) -> int:
        """Delete chunks matching metadata filter. Returns count deleted."""
        ...

    @abstractmethod
    async def save(self) -> None:
        """Persist the index to disk."""
        ...

    @abstractmethod
    async def load(self) -> None:
        """Load the index from disk."""
        ...

    @property
    @abstractmethod
    def count(self) -> int:
        """Return the total number of chunks in the store."""
        ...
