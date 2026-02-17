"""
Retriever module — handles document retrieval from vector store.

Sits between the RAG pipeline and the vector store,
adding caching and score filtering.
"""

import logging
from typing import List, Optional

from core.interfaces.vector_store import SearchResult
from core.interfaces.embedding_provider import EmbeddingProvider
from core.interfaces.vector_store import VectorStore
from core.interfaces.cache import Cache
from utils.token_counter import TokenCounter

logger = logging.getLogger(__name__)


class Retriever:
    """
    Retrieval engine — finds relevant document chunks for a query.

    Responsibilities:
    - Embed the query
    - Search the vector store
    - Filter by similarity threshold
    - Cache results
    """

    def __init__(
        self,
        embedding_provider: EmbeddingProvider,
        vector_store: VectorStore,
        cache: Cache,
        token_counter: TokenCounter,
        reranker: Optional[Reranker] = None,
    ):
        self._embedding_provider = embedding_provider
        self._vector_store = vector_store
        self._cache = cache
        self._token_counter = token_counter
        self._reranker = reranker

    async def retrieve(
        self,
        query: str,
        top_k: int = 3,
        similarity_threshold: float = 0.3,
        rerank_enabled: bool = False,
    ) -> List[SearchResult]:
        """
        Retrieve relevant chunks for a query.

        Returns chunks sorted by relevance score (descending).
        """
        # Check cache first (include rerank_enabled in key)
        cache_key = TokenCounter.hash_for_cache(query, f"{top_k}_{rerank_enabled}")
        cached = await self._cache.get(cache_key)
        if cached is not None:
            logger.debug("Retrieval cache hit for query: %s", query[:50])
            return cached

        # Embed the query
        query_embedding = await self._embedding_provider.embed_query(query)

        # 1. Base Retrieval
        # If reranking is enabled, fetch more candidates initially (e.g., top_k * 5)
        fetch_k = top_k * 5 if (rerank_enabled and self._reranker) else top_k
        
        results = await self._vector_store.search(
            query_embedding=query_embedding,
            top_k=fetch_k,
        )

        # 2. Reranking (optional second stage)
        final_results = results
        if rerank_enabled and self._reranker and results:
            logger.info("Rerank stage: refining %d candidates for query: %s", len(results), query[:50])
            
            # Extract texts for reranker
            doc_texts = [r.chunk.content for r in results]
            
            # Call reranker
            reranked = await self._reranker.rerank(
                query=query,
                documents=doc_texts,
                top_k=top_k
            )
            
            # Map back to SearchResult format
            final_results = []
            for rr in reranked:
                orig = results[rr.index]
                final_results.append(SearchResult(
                    chunk=orig.chunk,
                    score=rr.relevance_score  # Update with semantic score
                ))
        else:
            # If not reranking, just take top_k and filter
            final_results = results[:top_k]

        # Filter by similarity threshold (only for base scores; rerank scores use different scale)
        # Note: Voyage rerank scores are 0-1, similar to cosine but more aggressive.
        # We apply threshold filtering before reranking if we want, or after.
        # Let's keep it simple: filter the final set.
        filtered = [r for r in final_results if r.score >= (similarity_threshold if not rerank_enabled else 0.1)]

        if not filtered:
            logger.info(
                "No results above threshold for query: %s",
                query[:80],
            )
        else:
            logger.info(
                "Retrieved %d chunks (rerank=%s) for query: %s",
                len(filtered), rerank_enabled, query[:80],
            )

        # Cache results
        await self._cache.set(cache_key, filtered)

        return filtered
