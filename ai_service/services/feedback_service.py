"""
Feedback Service - Manages the 'Agent Review' loop.

Tracks unfound queries and periodically re-checks them against the knowledge base.
Uses a lightweight SQLite database for persistence.
"""

import logging
import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any
from dataclasses import dataclass

from core.retriever import Retriever

logger = logging.getLogger(__name__)


@dataclass
class UnfoundQuery:
    id: int
    query: str
    context: Dict[str, Any]  # e.g., user_id, session_id
    created_at: str
    status: str  # 'pending', 'resolved', 'ignored'
    resolved_at: Optional[str] = None
    resolution_details: Optional[str] = None


class FeedbackService:
    """
    Manages the lifecycle of unfound queries.
    """

    def __init__(self, db_path: str = "data/feedback.db"):
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
        logger.info("FeedbackService initialized at: %s", self._db_path)

    def _init_db(self):
        """Initialize the SQLite schema."""
        with sqlite3.connect(self._db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS unfound_queries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    query TEXT NOT NULL,
                    context TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT DEFAULT 'pending',
                    resolved_at TIMESTAMP,
                    resolution_details TEXT
                )
            """)
            # Index for fast lookups
            conn.execute("CREATE INDEX IF NOT EXISTS idx_status ON unfound_queries(status)")

    async def add_unfound(self, query: str, context: Dict[str, Any] = None) -> int:
        """Record a new unfound query."""
        if context is None:
            context = {}
            
        # Deduplicate: Don't add if pending duplicate exists
        with sqlite3.connect(self._db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id FROM unfound_queries WHERE query = ? AND status = 'pending'",
                (query,)
            )
            if cursor.fetchone():
                logger.debug("Skipping duplicate unfound query: %s", query)
                return -1

            cursor.execute(
                "INSERT INTO unfound_queries (query, context, status) VALUES (?, ?, 'pending')",
                (query, json.dumps(context))
            )
            logger.info("Recorded unfound query: %s", query)
            return cursor.lastrowid

    async def get_pending(self) -> List[UnfoundQuery]:
        """Get all pending queries."""
        with sqlite3.connect(self._db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                "SELECT * FROM unfound_queries WHERE status = 'pending' ORDER BY created_at DESC"
            )
            return [self._row_to_obj(row) for row in cursor.fetchall()]

    async def resolve(self, query_id: int, details: str):
        """Mark a query as resolved."""
        with sqlite3.connect(self._db_path) as conn:
            conn.execute(
                """
                UPDATE unfound_queries 
                SET status = 'resolved', resolved_at = CURRENT_TIMESTAMP, resolution_details = ?
                WHERE id = ?
                """,
                (details, query_id)
            )
            logger.info("Resolved query ID %d", query_id)

    async def ignore(self, query_id: int):
        """Mark a query as ignored (won't be fixed)."""
        with sqlite3.connect(self._db_path) as conn:
            conn.execute(
                "UPDATE unfound_queries SET status = 'ignored' WHERE id = ?",
                (query_id,)
            )

    async def reassess_pending(self, retriever: Retriever):
        """
        Re-run all pending queries against the current knowledge base.
        Called after new documents are ingested.
        """
        pending = await self.get_pending()
        if not pending:
            return

        logger.info("Reassessing %d pending queries...", len(pending))
        
        resolved_count = 0
        for item in pending:
            try:
                # Check if it finds results now
                results = await retriever.retrieve(
                    query=item.query,
                    top_k=1,
                    similarity_threshold=0.6, # Strict threshold for auto-resolution
                    rerank_enabled=True # Use best possible search
                )
                
                if results:
                    # Found it!
                    best_match = results[0]
                    details = f"Auto-resolved by document: {best_match.chunk.metadata.get('filename', 'unknown')} (score: {best_match.score:.2f})"
                    await self.resolve(item.id, details)
                    resolved_count += 1
            except Exception as e:
                logger.error("Error reassessing query %d: %s", item.id, e)

        if resolved_count > 0:
            logger.info("Auto-resolved %d queries after ingestion!", resolved_count)

    def _row_to_obj(self, row) -> UnfoundQuery:
        """Convert SQLite row to data object."""
        return UnfoundQuery(
            id=row["id"],
            query=row["query"],
            context=json.loads(row["context"] or "{}"),
            created_at=row["created_at"],
            status=row["status"],
            resolved_at=row["resolved_at"],
            resolution_details=row["resolution_details"],
        )
