"""
OpenAI LLM provider implementation with automatic model fallback + Prometheus metrics.

Uses the official openai SDK. If the primary model fails,
automatically falls back to the next model in chain.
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
    LLM_FALLBACKS_TOTAL,
)

logger = logging.getLogger(__name__)


class OpenAILLM(LLMProvider):
    """
    Concrete LLM provider using OpenAI API with automatic model fallback.

    Supports GPT-4o, GPT-4o-mini, GPT-4-turbo, GPT-3.5-turbo, etc.
    If the primary model call fails, it retries with the next in the chain.
    """

    def __init__(
        self,
        api_key: str,
        model_name: str = "gpt-4o-mini",
        fallback_models: Optional[List[str]] = None,
        default_temperature: float = 0.3,
    ):
        self._client = AsyncOpenAI(api_key=api_key)
        self._model_name = model_name
        self._fallback_models = fallback_models or []
        self._default_temperature = default_temperature

        chain = [self._model_name] + self._fallback_models
        logger.info("OpenAILLM initialized — model chain: %s", " → ".join(chain))

    @property
    def provider_name(self) -> str:
        return "openai"

    def _get_model_chain(self) -> List[str]:
        """Return the full model chain: primary + fallbacks."""
        return [self._model_name] + self._fallback_models

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        """Generate a response from a single prompt, with automatic fallback."""
        temp = temperature if temperature is not None else self._default_temperature

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        return await self._call_with_fallback(messages, temp, max_tokens)

    async def generate_with_history(
        self,
        messages: List[Message],
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        """Generate a response using conversation history, with automatic fallback."""
        temp = temperature if temperature is not None else self._default_temperature

        openai_messages = []
        if system_prompt:
            openai_messages.append({"role": "system", "content": system_prompt})

        for msg in messages:
            role = msg.role if msg.role in ("user", "assistant", "system") else "user"
            openai_messages.append({"role": role, "content": msg.content})

        return await self._call_with_fallback(openai_messages, temp, max_tokens)

    async def _call_with_fallback(
        self,
        messages: list,
        temperature: float,
        max_tokens: Optional[int],
    ) -> LLMResponse:
        """Try each model in the chain until one succeeds."""
        last_error = None

        for model in self._get_model_chain():
            try:
                logger.info(
                    "OpenAI: trying model %s", model,
                    extra={"provider": "openai", "model": model},
                )
                start = time.perf_counter()

                kwargs = {
                    "model": model,
                    "messages": messages,
                    "temperature": temperature,
                }
                if max_tokens:
                    kwargs["max_tokens"] = max_tokens

                response = await self._client.chat.completions.create(**kwargs)
                duration = time.perf_counter() - start

                choice = response.choices[0]
                tokens_used = 0
                if response.usage:
                    tokens_used = response.usage.total_tokens

                # Record Prometheus metrics
                LLM_CALLS_TOTAL.labels(provider="openai", model=model, status="success").inc()
                LLM_CALL_DURATION.labels(provider="openai", model=model).observe(duration)
                LLM_TOKENS_TOTAL.labels(provider="openai", model=model).inc(tokens_used)

                if model != self._model_name:
                    LLM_FALLBACKS_TOTAL.labels(
                        provider="openai", primary_model=self._model_name, fallback_model=model
                    ).inc()
                    logger.warning(
                        "OpenAI: used fallback model %s (primary %s failed) — %.1fs",
                        model, self._model_name, duration,
                        extra={"provider": "openai", "model": model, "duration_ms": round(duration * 1000)},
                    )

                logger.info(
                    "OpenAI response: model=%s, tokens=%d, duration=%.1fs",
                    model, tokens_used, duration,
                    extra={"provider": "openai", "model": model, "tokens": tokens_used, "duration_ms": round(duration * 1000)},
                )

                return LLMResponse(
                    text=choice.message.content or "",
                    tokens_used=tokens_used,
                    model=model,
                    finish_reason=choice.finish_reason or "",
                )

            except Exception as e:
                last_error = e
                LLM_CALLS_TOTAL.labels(provider="openai", model=model, status="error").inc()
                logger.warning(
                    "OpenAI model %s failed: %s — trying next...",
                    model, str(e)[:200],
                    extra={"provider": "openai", "model": model, "error": str(e)[:200]},
                )
                continue

        logger.error("All OpenAI models failed. Last error: %s", last_error)
        raise last_error

    def count_tokens(self, text: str) -> int:
        """Estimate token count (rough: 1 token ≈ 4 chars for OpenAI)."""
        return len(text) // 4
