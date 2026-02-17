"""Abstract base class for caching (SRP + DIP)."""

from abc import ABC, abstractmethod
from typing import Any, Optional


class Cache(ABC):
    """
    Interface for caching layer.

    Implementations: MemoryCache, (future) RedisCache, MemcachedCache
    """

    @abstractmethod
    async def get(self, key: str) -> Optional[Any]:
        """Get a value by key. Returns None if not found or expired."""
        ...

    @abstractmethod
    async def set(self, key: str, value: Any, ttl_seconds: Optional[int] = None) -> None:
        """Set a value with optional TTL (time-to-live)."""
        ...

    @abstractmethod
    async def delete(self, key: str) -> bool:
        """Delete a key. Returns True if key existed."""
        ...

    @abstractmethod
    async def clear(self) -> None:
        """Clear all cached entries."""
        ...

    @abstractmethod
    async def has(self, key: str) -> bool:
        """Check if a key exists and is not expired."""
        ...
