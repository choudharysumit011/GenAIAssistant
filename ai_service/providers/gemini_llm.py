"""
Google Gemini LLM provider with automatic model fallback + Prometheus metrics.

Uses the official google-genai SDK (Client-based API).
If the primary model fails, automatically falls back to the next model in chain.
"""

import logging
import time
from typing import List, Optional

from google import genai
from google.genai import types

from core.interfaces.llm_provider import LLMProvider, LLMResponse, Message
from middleware.metrics import (
    LLM_CALLS_TOTAL,
    LLM_CALL_DURATION,
    LLM_TOKENS_TOTAL,
    LLM_FALLBACKS_TOTAL,
)

logger = logging.getLogger(__name__)


class GeminiLLM(LLMProvider):
    """
    Concrete LLM provider using Google Gemini with automatic model fallback.

    If the primary model call fails (rate limit, outage, etc.),
    it automatically retries with the next model in the fallback chain.
    """

    def __init__(
        self,
        api_key: str,
        model_name: str = "gemini-2.5-pro",
        fallback_models: Optional[List[str]] = None,
        default_temperature: float = 0.0,
    ):
        self._client = genai.Client(api_key=api_key)
        self._model_name = model_name
        self._fallback_models = fallback_models or ["gemini-2.5-flash", "gemini-2.0-flash"]
        self._default_temperature = default_temperature

        chain = [self._model_name] + self._fallback_models
        logger.info("GeminiLLM initialized — model chain: %s", " → ".join(chain))

    @property
    def provider_name(self) -> str:
        return "gemini"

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

        config = types.GenerateContentConfig(
            temperature=temp,
            max_output_tokens=max_tokens,
            system_instruction=system_prompt if system_prompt else None,
        )

        last_error = None
        for model in self._get_model_chain():
            try:
                logger.info("Trying model: %s", model, extra={"provider": "gemini", "model": model})
                start = time.perf_counter()

                response = await self._client.aio.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=config,
                )

                duration = time.perf_counter() - start
                tokens_used = 0
                if response.usage_metadata:
                    tokens_used = getattr(response.usage_metadata, "total_token_count", 0)

                # Record Prometheus metrics
                LLM_CALLS_TOTAL.labels(provider="gemini", model=model, status="success").inc()
                LLM_CALL_DURATION.labels(provider="gemini", model=model).observe(duration)
                LLM_TOKENS_TOTAL.labels(provider="gemini", model=model).inc(tokens_used)

                if model != self._model_name:
                    LLM_FALLBACKS_TOTAL.labels(
                        provider="gemini", primary_model=self._model_name, fallback_model=model
                    ).inc()
                    logger.warning(
                        "Used fallback model %s (primary %s failed) — %.1fs",
                        model, self._model_name, duration,
                        extra={"provider": "gemini", "model": model, "duration_ms": round(duration * 1000)},
                    )

                logger.info(
                    "Gemini response: model=%s, tokens=%d, duration=%.1fs",
                    model, tokens_used, duration,
                    extra={"provider": "gemini", "model": model, "tokens": tokens_used, "duration_ms": round(duration * 1000)},
                )

                return LLMResponse(
                    text=response.text,
                    tokens_used=tokens_used,
                    model=model,
                    finish_reason=str(
                        response.candidates[0].finish_reason
                        if response.candidates
                        else ""
                    ),
                )
            except Exception as e:
                last_error = e
                LLM_CALLS_TOTAL.labels(provider="gemini", model=model, status="error").inc()
                logger.warning(
                    "Model %s failed: %s — trying next fallback...",
                    model, str(e)[:200],
                    extra={"provider": "gemini", "model": model, "error": str(e)[:200]},
                )
                continue

        logger.error("All Gemini models failed. Last error: %s", last_error)
        raise last_error

    async def generate_with_history(
        self,
        messages: List[Message],
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        """Generate a response using conversation history, with automatic fallback."""
        temp = temperature if temperature is not None else self._default_temperature

        config = types.GenerateContentConfig(
            temperature=temp,
            max_output_tokens=max_tokens,
            system_instruction=system_prompt if system_prompt else None,
        )

        # Convert messages to Gemini Content format
        contents = []
        for msg in messages:
            role = "user" if msg.role == "user" else "model"
            contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=msg.content)],
                )
            )

        last_error = None
        for model in self._get_model_chain():
            try:
                logger.info("Trying model: %s (with history)", model, extra={"provider": "gemini", "model": model})
                start = time.perf_counter()

                response = await self._client.aio.models.generate_content(
                    model=model,
                    contents=contents,
                    config=config,
                )

                duration = time.perf_counter() - start
                tokens_used = 0
                if response.usage_metadata:
                    tokens_used = getattr(response.usage_metadata, "total_token_count", 0)

                # Record Prometheus metrics
                LLM_CALLS_TOTAL.labels(provider="gemini", model=model, status="success").inc()
                LLM_CALL_DURATION.labels(provider="gemini", model=model).observe(duration)
                LLM_TOKENS_TOTAL.labels(provider="gemini", model=model).inc(tokens_used)

                if model != self._model_name:
                    LLM_FALLBACKS_TOTAL.labels(
                        provider="gemini", primary_model=self._model_name, fallback_model=model
                    ).inc()
                    logger.warning(
                        "Used fallback model %s (primary %s failed) — %.1fs",
                        model, self._model_name, duration,
                        extra={"provider": "gemini", "model": model, "duration_ms": round(duration * 1000)},
                    )

                logger.info(
                    "Gemini response: model=%s, tokens=%d, duration=%.1fs",
                    model, tokens_used, duration,
                    extra={"provider": "gemini", "model": model, "tokens": tokens_used, "duration_ms": round(duration * 1000)},
                )

                return LLMResponse(
                    text=response.text,
                    tokens_used=tokens_used,
                    model=model,
                    finish_reason=str(
                        response.candidates[0].finish_reason
                        if response.candidates
                        else ""
                    ),
                )
            except Exception as e:
                last_error = e
                LLM_CALLS_TOTAL.labels(provider="gemini", model=model, status="error").inc()
                logger.warning(
                    "Model %s failed: %s — trying next fallback...",
                    model, str(e)[:200],
                    extra={"provider": "gemini", "model": model, "error": str(e)[:200]},
                )
                continue

        logger.error("All Gemini models failed. Last error: %s", last_error)
        raise last_error

    def count_tokens(self, text: str) -> int:
        """Count tokens using Gemini's tokenizer."""
        for model in self._get_model_chain():
            try:
                result = self._client.models.count_tokens(
                    model=model,
                    contents=text,
                )
                return result.total_tokens
            except Exception:
                continue
        return len(text) // 4
