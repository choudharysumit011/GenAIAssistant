"""
Token counter utility for tracking API usage and costs.
"""

import hashlib
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class TokenCounter:
    """
    Tracks token usage across LLM and embedding calls.

    Provides:
    - Running totals for monitoring
    - Per-request counts for logging
    - Hash generation for cache keys
    """

    def __init__(self):
        self._total_input_tokens: int = 0
        self._total_output_tokens: int = 0
        self._total_embedding_tokens: int = 0
        self._request_count: int = 0

    def record_llm_usage(self, input_tokens: int, output_tokens: int) -> None:
        """Record tokens from an LLM call."""
        self._total_input_tokens += input_tokens
        self._total_output_tokens += output_tokens
        self._request_count += 1
        logger.debug(
            "LLM tokens — input: %d, output: %d, total requests: %d",
            input_tokens, output_tokens, self._request_count,
        )

    def record_embedding_usage(self, tokens: int) -> None:
        """Record tokens from an embedding call."""
        self._total_embedding_tokens += tokens

    @property
    def total_input_tokens(self) -> int:
        return self._total_input_tokens

    @property
    def total_output_tokens(self) -> int:
        return self._total_output_tokens

    @property
    def total_embedding_tokens(self) -> int:
        return self._total_embedding_tokens

    @property
    def total_tokens(self) -> int:
        return (
            self._total_input_tokens
            + self._total_output_tokens
            + self._total_embedding_tokens
        )

    @property
    def request_count(self) -> int:
        return self._request_count

    def get_stats(self) -> dict:
        """Get current usage statistics."""
        return {
            "total_input_tokens": self._total_input_tokens,
            "total_output_tokens": self._total_output_tokens,
            "total_embedding_tokens": self._total_embedding_tokens,
            "total_tokens": self.total_tokens,
            "request_count": self._request_count,
        }

    def reset(self) -> None:
        """Reset all counters."""
        self._total_input_tokens = 0
        self._total_output_tokens = 0
        self._total_embedding_tokens = 0
        self._request_count = 0

    @staticmethod
    def hash_for_cache(*parts: str) -> str:
        """Generate a deterministic cache key from input parts."""
        combined = "|".join(parts)
        return hashlib.sha256(combined.encode("utf-8")).hexdigest()[:16]
