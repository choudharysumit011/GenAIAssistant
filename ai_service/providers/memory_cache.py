"""
In-memory LRU cache implementation with TTL support.
"""

import logging
import time
from collections import OrderedDict
from typing import Any, Optional

from core.interfaces.cache import Cache

logger = logging.getLogger(__name__)


class MemoryCache(Cache):
    """
    Concrete cache using an in-memory OrderedDict (LRU eviction).

    Supports TTL (time-to-live) per entry and max size eviction.
    """

    def __init__(self, max_size: int = 1000, default_ttl: int = 3600):
        self._max_size = max_size
        self._default_ttl = default_ttl
        self._store: OrderedDict[str, dict] = OrderedDict()
        self._hits = 0
        self._misses = 0
        logger.info(
            "MemoryCache initialized (max_size=%d, default_ttl=%ds)",
            max_size, default_ttl,
        )

    async def get(self, key: str) -> Optional[Any]:
        """Get a value. Returns None if not found or expired."""
        entry = self._store.get(key)
        if entry is None:
            self._misses += 1
            return None

        # Check TTL
        if entry["expires_at"] and time.time() > entry["expires_at"]:
            del self._store[key]
            self._misses += 1
            return None

        # Move to end (most recently used)
        self._store.move_to_end(key)
        self._hits += 1
        return entry["value"]

    async def set(self, key: str, value: Any, ttl_seconds: Optional[int] = None) -> None:
        """Set a value with optional TTL."""
        ttl = ttl_seconds if ttl_seconds is not None else self._default_ttl
        expires_at = time.time() + ttl if ttl > 0 else None

        # If key exists, update it
        if key in self._store:
            self._store.move_to_end(key)
            self._store[key] = {"value": value, "expires_at": expires_at}
            return

        # Evict LRU if at capacity
        while len(self._store) >= self._max_size:
            evicted_key, _ = self._store.popitem(last=False)
            logger.debug("Cache evicted: %s", evicted_key)

        self._store[key] = {"value": value, "expires_at": expires_at}

    async def delete(self, key: str) -> bool:
        """Delete a key."""
        if key in self._store:
            del self._store[key]
            return True
        return False

    async def clear(self) -> None:
        """Clear all entries."""
        self._store.clear()
        logger.info("Cache cleared")

    async def has(self, key: str) -> bool:
        """Check if key exists and is not expired."""
        value = await self.get(key)
        return value is not None

    def get_stats(self) -> dict:
        """Get cache statistics."""
        total = self._hits + self._misses
        return {
            "size": len(self._store),
            "max_size": self._max_size,
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate": round(self._hits / total, 3) if total > 0 else 0.0,
        }
