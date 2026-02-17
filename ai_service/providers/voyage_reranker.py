"""
Voyage AI reranking provider implementation.

Uses a custom REST client to bypass SDK compatibility issues.
"""

import logging
from typing import List, Optional

from providers.voyage_client import VoyageClient
from core.interfaces.reranker import Reranker, RerankResult

logger = logging.getLogger(__name__)


class VoyageReranker(Reranker):
    """
    Concrete reranker using Voyage AI REST API.
    Default model: rerank-2
    """

    def __init__(self, api_key: str, default_model: str = "rerank-2"):
        self._client = VoyageClient(api_key=api_key)
        self._default_model = default_model
        logger.info("VoyageReranker initialized with model: %s (REST mode)", default_model)

    async def rerank(
        self,
        query: str,
        documents: List[str],
        top_k: Optional[int] = None,
        model: Optional[str] = None,
    ) -> List[RerankResult]:
        """
        Rerank documents using Voyage AI Rerank REST API.
        """
        if not documents:
            return []

        try:
            target_model = model or self._default_model
            
            # Voyage rerank REST call
            data = await self._client.rerank(
                query=query,
                documents=documents,
                model=target_model,
                top_k=top_k
            )

            # Convert to internal RerankResult format
            # API returns data like: {"data": [{"index": 0, "relevance_score": 0.9, "document": "..."}, ...]}
            return [
                RerankResult(
                    index=res["index"],
                    relevance_score=res["relevance_score"],
                    content=res.get("document")
                )
                for res in data["data"]
            ]

        except Exception as e:
            logger.error("Voyage rerank failed: %s", e)
            # Fallback: return original order if rerank fails (minimal disruption)
            return [
                RerankResult(index=i, relevance_score=0.0, content=documents[i])
                for i in range(len(documents))
            ]
