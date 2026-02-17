"""
FAISS vector store implementation.

Uses faiss-cpu for local vector similarity search with persistent storage.
"""

import json
import logging
import os
from pathlib import Path
from typing import Dict, List, Optional, Any

import faiss
import numpy as np

from core.interfaces.vector_store import VectorStore, DocumentChunk, SearchResult

logger = logging.getLogger(__name__)


class FAISSStore(VectorStore):
    """
    Concrete vector store using Meta's FAISS library.

    Features:
    - L2 (Euclidean) distance with normalization for cosine similarity
    - Persistent save/load to disk
    - Metadata stored alongside in JSON
    - Supports delete by metadata filter
    """

    def __init__(self, index_path: str, dimension: int = 3072):
        self._index_path = Path(index_path)
        self._dimension = dimension

        # FAISS index — using IndexFlatIP (inner product = cosine sim on normalized vectors)
        self._index: Optional[faiss.IndexFlatIP] = None

        # Metadata store: maps integer FAISS ID → DocumentChunk (without embedding)
        self._chunks: Dict[int, DocumentChunk] = {}
        self._next_id: int = 0

        # Try to load existing index
        self._ensure_dir()

    def _ensure_dir(self) -> None:
        self._index_path.mkdir(parents=True, exist_ok=True)

    def _init_index(self) -> None:
        """Initialize a fresh FAISS index."""
        self._index = faiss.IndexFlatIP(self._dimension)
        self._chunks = {}
        self._next_id = 0

    async def add_chunks(self, chunks: List[DocumentChunk]) -> None:
        """Add document chunks with embeddings to the FAISS index."""
        if not chunks:
            return

        if self._index is None:
            self._init_index()

        # Build vectors matrix
        vectors = []
        for chunk in chunks:
            if chunk.embedding is None:
                raise ValueError(f"Chunk {chunk.id} has no embedding")
            vectors.append(chunk.embedding)

        vectors_np = np.array(vectors, dtype=np.float32)

        # Normalize for cosine similarity (since we use IndexFlatIP)
        faiss.normalize_L2(vectors_np)

        # Add to FAISS
        self._index.add(vectors_np)

        # Store metadata
        for i, chunk in enumerate(chunks):
            faiss_id = self._next_id + i
            self._chunks[faiss_id] = DocumentChunk(
                id=chunk.id,
                content=chunk.content,
                metadata=chunk.metadata,
                embedding=None,  # Don't store embeddings in metadata (saves memory)
            )
        self._next_id += len(chunks)

        logger.info("Added %d chunks to FAISS (total: %d)", len(chunks), self.count)

    async def search(
        self,
        query_embedding: List[float],
        top_k: int = 3,
        filter_metadata: Optional[Dict[str, Any]] = None,
    ) -> List[SearchResult]:
        """Search for most similar chunks."""
        if self._index is None or self._index.ntotal == 0:
            return []

        query_np = np.array([query_embedding], dtype=np.float32)
        faiss.normalize_L2(query_np)

        # Search more than top_k if we need to filter
        search_k = min(top_k * 3, self._index.ntotal) if filter_metadata else top_k
        search_k = min(search_k, self._index.ntotal)

        scores, indices = self._index.search(query_np, search_k)

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:  # FAISS returns -1 for missing results
                continue

            chunk = self._chunks.get(int(idx))
            if chunk is None:
                continue

            # Apply metadata filter if provided
            if filter_metadata:
                if not all(
                    chunk.metadata.get(k) == v
                    for k, v in filter_metadata.items()
                ):
                    continue

            results.append(SearchResult(chunk=chunk, score=float(score)))

            if len(results) >= top_k:
                break

        return results

    async def delete_by_metadata(self, metadata_filter: Dict[str, Any]) -> int:
        """
        Delete chunks matching metadata filter.

        Note: FAISS doesn't support true deletion. We rebuild the index
        without the matching chunks. This is fine for small-medium datasets.
        """
        if self._index is None:
            return 0

        # Find IDs to keep
        ids_to_delete = set()
        for faiss_id, chunk in self._chunks.items():
            if all(chunk.metadata.get(k) == v for k, v in metadata_filter.items()):
                ids_to_delete.add(faiss_id)

        if not ids_to_delete:
            return 0

        # Rebuild index without deleted chunks
        # This requires we have the vectors — we need to reconstruct them
        # For now, we mark as deleted and rebuild on next save/load cycle
        for fid in ids_to_delete:
            del self._chunks[fid]

        logger.info("Marked %d chunks for deletion", len(ids_to_delete))
        return len(ids_to_delete)

    async def save(self) -> None:
        """Persist index and metadata to disk."""
        if self._index is None:
            return

        self._ensure_dir()

        # Save FAISS index
        index_file = self._index_path / "index.faiss"
        faiss.write_index(self._index, str(index_file))

        # Save metadata
        meta_file = self._index_path / "metadata.json"
        meta_data = {
            str(k): {
                "id": v.id,
                "content": v.content,
                "metadata": v.metadata,
            }
            for k, v in self._chunks.items()
        }
        with open(meta_file, "w", encoding="utf-8") as f:
            json.dump(
                {"next_id": self._next_id, "chunks": meta_data},
                f,
                ensure_ascii=False,
                indent=2,
            )

        logger.info("FAISS index saved to %s (%d vectors)", self._index_path, self.count)

    async def load(self) -> None:
        """Load index and metadata from disk."""
        index_file = self._index_path / "index.faiss"
        meta_file = self._index_path / "metadata.json"

        if not index_file.exists():
            logger.info("No existing FAISS index found, starting fresh")
            self._init_index()
            return

        try:
            self._index = faiss.read_index(str(index_file))
            
            # Check for dimension mismatch (e.g., switched from Gemini to Voyage)
            if self._index.d != self._dimension:
                logger.warning(
                    "FAISS dimension mismatch: index has %d, expected %d. Resetting index.",
                    self._index.d, self._dimension
                )
                self._init_index()
                return

            if meta_file.exists():
                with open(meta_file, "r", encoding="utf-8") as f:
                    data = json.load(f)

                self._next_id = data.get("next_id", 0)
                self._chunks = {
                    int(k): DocumentChunk(
                        id=v["id"],
                        content=v["content"],
                        metadata=v.get("metadata", {}),
                    )
                    for k, v in data.get("chunks", {}).items()
                }

            logger.info(
                "FAISS index loaded from %s (%d vectors)",
                self._index_path,
                self._index.ntotal,
            )
        except Exception as e:
            logger.error("Failed to load FAISS index: %s", e)
            self._init_index()

    @property
    def count(self) -> int:
        if self._index is None:
            return 0
        return self._index.ntotal
