"""
LLM Load Balancer — Round-robin across multiple LLM providers.

SOLID Principles:
- Open/Closed: Add new providers without modifying balancer code
- Liskov Substitution: LLMLoadBalancer IS an LLMProvider — drop-in replacement
- Dependency Inversion: Depends on LLMProvider abstraction, not concrete classes
- Single Responsibility: Only handles routing; each provider handles its own logic

Strategy:
- Round-robin alternation between providers (e.g., Gemini → OpenAI → Gemini → ...)
- If the current provider fails entirely (all its models fail), try the next provider
- Thread-safe counter for concurrent requests
"""

import logging
import threading
from typing import List, Optional

from core.interfaces.llm_provider import LLMProvider, LLMResponse, Message

logger = logging.getLogger(__name__)


class LLMLoadBalancer(LLMProvider):
    """
    Load balancer that distributes requests across multiple LLM providers
    in round-robin fashion.

    Usage:
        balancer = LLMLoadBalancer([gemini_provider, openai_provider])
        response = await balancer.generate("Hello")  # Uses provider 0
        response = await balancer.generate("World")  # Uses provider 1
        response = await balancer.generate("!")       # Uses provider 0 again

    If a provider fails completely (all its internal models fail),
    the balancer automatically tries the next provider.
    """

    def __init__(self, providers: List[LLMProvider]):
        if not providers:
            raise ValueError("At least one LLM provider is required")

        self._providers = providers
        self._counter = 0
        self._lock = threading.Lock()

        provider_names = [
            getattr(p, 'provider_name', p.__class__.__name__)
            for p in providers
        ]
        logger.info(
            "LLMLoadBalancer initialized with %d providers: %s",
            len(providers), " ↔ ".join(provider_names),
        )

    @property
    def provider_name(self) -> str:
        return "load_balancer"

    @property
    def provider_count(self) -> int:
        return len(self._providers)

    def _next_index(self) -> int:
        """Get the next provider index (thread-safe round-robin)."""
        with self._lock:
            idx = self._counter % len(self._providers)
            self._counter += 1
            return idx

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        """Generate using round-robin provider selection with fallback."""
        start_idx = self._next_index()
        last_error = None

        for attempt in range(len(self._providers)):
            idx = (start_idx + attempt) % len(self._providers)
            provider = self._providers[idx]
            name = getattr(provider, 'provider_name', provider.__class__.__name__)

            try:
                logger.info("Load balancer → %s (slot %d)", name, idx)
                return await provider.generate(
                    prompt=prompt,
                    system_prompt=system_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            except Exception as e:
                last_error = e
                logger.warning(
                    "Provider %s failed completely: %s — rotating to next...",
                    name, str(e)[:200],
                )
                continue

        logger.error("All providers in load balancer failed. Last error: %s", last_error)
        raise last_error

    async def generate_with_history(
        self,
        messages: List[Message],
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        """Generate with history using round-robin provider selection with fallback."""
        start_idx = self._next_index()
        last_error = None

        for attempt in range(len(self._providers)):
            idx = (start_idx + attempt) % len(self._providers)
            provider = self._providers[idx]
            name = getattr(provider, 'provider_name', provider.__class__.__name__)

            try:
                logger.info("Load balancer → %s (slot %d, with history)", name, idx)
                return await provider.generate_with_history(
                    messages=messages,
                    system_prompt=system_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            except Exception as e:
                last_error = e
                logger.warning(
                    "Provider %s failed completely: %s — rotating to next...",
                    name, str(e)[:200],
                )
                continue

        logger.error("All providers in load balancer failed. Last error: %s", last_error)
        raise last_error

    def count_tokens(self, text: str) -> int:
        """Count tokens using the first available provider."""
        for provider in self._providers:
            try:
                return provider.count_tokens(text)
            except Exception:
                continue
        return len(text) // 4
