"""
Hugging Face LLM provider implementation using the Inference API.
Provides an alternative to Gemini/OpenAI when quotas are exhausted.
"""

import logging
import json
from typing import List, Optional
import httpx

from core.interfaces.llm_provider import LLMProvider, Message, LLMResponse

logger = logging.getLogger(__name__)


class HuggingFaceLLM(LLMProvider):
    """
    LLM Provider using the Hugging Face Inference API.
    """

    BASE_URL = "https://router.huggingface.co/v1"

    def __init__(
        self,
        api_key: str,
        model_name: str = "mistralai/Mistral-7B-Instruct-v0.3",
        fallback_models: Optional[List[str]] = None,
        default_temperature: float = 0.3,
        timeout: float = 60.0
    ):
        self._api_key = api_key
        self._primary_model = model_name
        self._fallbacks = fallback_models or []
        self._temperature = default_temperature
        self._timeout = timeout
        self._headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        logger.info("HuggingFaceLLM initialized with model: %s (Router Mode)", model_name)

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 1024,
    ) -> LLMResponse:
        """Single-turn generation."""
        messages = []
        if system_prompt:
            messages.append(Message(role="system", content=system_prompt))
        messages.append(Message(role="user", content=prompt))
        
        return await self.generate_with_history(messages, system_prompt, max_tokens)

    async def generate_with_history(
        self,
        messages: List[Message],
        system_prompt: Optional[str] = None,
        max_tokens: int = 1024,
    ) -> LLMResponse:
        """Multi-turn generation with fallbacks using the Router API."""
        last_error = None
        models_to_try = [self._primary_model] + self._fallbacks

        for model in models_to_try:
            try:
                return await self._call_inference_api(model, messages, system_prompt, max_tokens)
            except Exception as e:
                logger.warning("Hugging Face model %s failed: %s", model, e)
                last_error = e
                # Check status code to see if we should try next
                if isinstance(e, httpx.HTTPStatusError) and e.response.status_code in (429, 500, 502, 503, 504):
                    continue
                # If it's a model specific error (404, 400), try next too
                continue

        logger.error("All Hugging Face models failed. Last error: %s", last_error)
        raise last_error or RuntimeError("Hugging Face generation failed")

    async def _call_inference_api(
        self,
        model: str,
        messages: List[Message],
        system_prompt: Optional[str] = None,
        max_tokens: int = 1024,
    ) -> LLMResponse:
        """Call the OpenAI-compatible Hugging Face Router API."""
        url = f"{self.BASE_URL}/chat/completions"
        
        # Format messages for the API (OpenAI format)
        formatted_messages = []
        
        # Avoid duplicating system prompt if it's already in messages
        has_system_in_history = any(m.role == "system" for m in messages)
        
        if system_prompt and not has_system_in_history:
            formatted_messages.append({"role": "system", "content": system_prompt})
            
        for msg in messages:
            formatted_messages.append({"role": msg.role, "content": msg.content})

        payload = {
            "model": model,
            "messages": formatted_messages,
            "max_tokens": max_tokens,
            "temperature": self._temperature,
            "stream": False
        }

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.post(url, headers=self._headers, json=payload)
            response.raise_for_status()
            result = response.json()
            
            text = result["choices"][0]["message"]["content"]
            tokens_used = result.get("usage", {}).get("total_tokens", 0)
            
            # Correct keyword argument: model instead of model_name
            return LLMResponse(text=text, tokens_used=tokens_used, model=model)

    def count_tokens(self, text: str) -> int:
        """Rough estimate: 1 token ~= 4 chars."""
        return len(text) // 4
