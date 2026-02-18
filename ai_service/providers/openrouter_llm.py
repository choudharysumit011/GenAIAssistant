"""
OpenRouter LLM provider implementation.
Compatible with OpenAI SDK, using OpenRouter's base URL.
"""

import logging
import time
from typing import List, Optional

from openai import AsyncOpenAI

from core.interfaces.llm_provider import LLMProvider, LLMResponse, Message
from middleware.metrics import (
    LLM_CALLS_TOTAL,
    LLM_CALL_DURATION,
    LLM_TOKENS_TOTAL,
)

logger = logging.getLogger(__name__)


class OpenRouterLLM(LLMProvider):
    """
    Concrete LLM provider using OpenRouter API.
    
    OpenRouter provides a unified API for many models (OpenAI, Anthropic, etc.)
    and handles rate limiting/routing internally.
    """

    def __init__(
        self,
        api_key: str,
        model_name: str = "openai/gpt-3.5-turbo",
        site_url: str = "http://localhost:3000",
        site_name: str = "Onboarding Assistant",
        default_temperature: float = 0.3,
    ):
        self._client = AsyncOpenAI(
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1",
            default_headers={
                "HTTP-Referer": site_url,
                "X-Title": site_name,
            },
        )
        self._model_name = model_name
        self._default_temperature = default_temperature
        
        logger.info("OpenRouterLLM initialized with model: %s", model_name)

    @property
    def provider_name(self) -> str:
        return "openrouter"

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        """Generate a response from a single prompt."""
        # Convert single prompt to messages
        messages = []
        if system_prompt:
            messages.append(Message(role="system", content=system_prompt))
        messages.append(Message(role="user", content=prompt))
        
        return await self.generate_with_history(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    async def generate_with_history(
        self,
        messages: List[Message],
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        """Generate a response using conversation history."""
        temp = temperature if temperature is not None else self._default_temperature

        # Prepare messages in OpenAI format
        openai_messages = []
        if system_prompt and not any(m.role == "system" for m in messages):
             openai_messages.append({"role": "system", "content": system_prompt})

        for msg in messages:
            # Ensure role is valid
            role = msg.role if msg.role in ("user", "assistant", "system") else "user"
            openai_messages.append({"role": role, "content": msg.content})

        try:
            start = time.perf_counter()
            logger.info("OpenRouter request: model=%s", self._model_name)

            kwargs = {
                "model": self._model_name,
                "messages": openai_messages,
                "temperature": temp,
            }
            if max_tokens:
                kwargs["max_tokens"] = max_tokens

            response = await self._client.chat.completions.create(**kwargs)
            duration = time.perf_counter() - start

            choice = response.choices[0]
            content = choice.message.content or ""
            tokens_used = 0
            if response.usage:
                tokens_used = response.usage.total_tokens

            # Metrics
            LLM_CALLS_TOTAL.labels(provider="openrouter", model=self._model_name, status="success").inc()
            LLM_CALL_DURATION.labels(provider="openrouter", model=self._model_name).observe(duration)
            LLM_TOKENS_TOTAL.labels(provider="openrouter", model=self._model_name).inc(tokens_used)

            logger.info(
                "OpenRouter response: tokens=%d, duration=%.2fs",
                tokens_used, duration
            )

            return LLMResponse(
                text=content,
                tokens_used=tokens_used,
                model=self._model_name,
                finish_reason=choice.finish_reason or "",
            )

        except Exception as e:
            LLM_CALLS_TOTAL.labels(provider="openrouter", model=self._model_name, status="error").inc()
            logger.error("OpenRouter request failed: %s", str(e))
            raise e

    def count_tokens(self, text: str) -> int:
        """
        Estimate token count.
        OpenRouter doesn't provide a tokenizer API, so we use a rough heuristic
        similar to OpenAI (1 token ~= 4 chars).
        """
        return len(text) // 4
