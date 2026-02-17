"""Abstract base class for reranking providers (SRP + DIP)."""

from abc import ABC, abstractmethod
from typing import List, Optional
from dataclasses import dataclass


@dataclass
class RerankResult:
    """A document chunk that has been reranked."""
    index: int  # Original index in the input list
    relevance_score: float
    content: Optional[str] = None


class Reranker(ABC):
    """
    Interface for document reranking providers.

    Implementations: VoyageReranker, CohereReranker, (future) LocalReranker
    """

    @abstractmethod
    async def rerank(
        self,
        query: str,
        documents: List[str],
        top_k: Optional[int] = None,
        model: Optional[str] = None,
    ) -> List[RerankResult]:
        """
        Rerank a list of documents relative to a query.

        Args:
            query: The search query
            documents: List of document strings (chunks)
            top_k: Number of results to return (optional)
            model: Model name to use (optional, uses default if None)

        Returns:
            List of RerankResult sorted by relevance_score (descending)
        """
        ...
