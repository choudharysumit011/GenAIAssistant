"""Abstract base class for LLM providers (SRP + DIP)."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class LLMResponse:
    """Standardized LLM response across all providers."""
    text: str
    tokens_used: int = 0
    model: str = ""
    finish_reason: str = ""


@dataclass
class Message:
    """A single message in a conversation."""
    role: str   # "user", "assistant", "system"
    content: str


class LLMProvider(ABC):
    """
    Interface for Large Language Model providers.

    Implementations: GeminiLLM, (future) OpenAILLM, AnthropicLLM, OllamaLLM
    """

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        """Generate a response from a single prompt."""
        ...

    @abstractmethod
    async def generate_with_history(
        self,
        messages: List[Message],
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        """Generate a response using conversation history."""
        ...

    @abstractmethod
    def count_tokens(self, text: str) -> int:
        """Count the number of tokens in a text string."""
        ...
