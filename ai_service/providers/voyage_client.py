"""
Lightweight REST client for Voyage AI.
Bypasses the official SDK to avoid Python 3.14 / Pydantic V1 compatibility issues.
"""

import logging
from typing import List, Dict, Any, Optional
import httpx

logger = logging.getLogger(__name__)


class VoyageClient:
    """
    Direct REST client for Voyage AI (Library-Free).
    Endpoints:
    - POST /v1/embeddings
    - POST /v1/rerank
    """

    BASE_URL = "https://ai.mongodb.com/v1"

    def __init__(self, api_key: str, timeout: float = 30.0):
        self._api_key = api_key
        self._headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        self._timeout = timeout

    async def embed(
        self,
        texts: List[str],
        model: str,
        input_type: Optional[str] = None,
        truncation: bool = True
    ) -> List[List[float]]:
        """
        Create embeddings for a list of texts.
        """
        payload = {
            "input": texts,
            "model": model,
            "truncation": truncation
        }
        if input_type:
            payload["input_type"] = input_type

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            try:
                response = await client.post(
                    f"{self.BASE_URL}/embeddings",
                    headers=self._headers,
                    json=payload
                )
                response.raise_for_status()
                data = response.json()
                # data["data"] is a list of {"embedding": [...], "index": 0}
                # Sort by index to maintain input order
                sorted_data = sorted(data["data"], key=lambda x: x["index"])
                return [item["embedding"] for item in sorted_data]
            except httpx.HTTPStatusError as e:
                logger.error("Voyage Embedding API error: %d - %s", e.response.status_code, e.response.text)
                raise
            except Exception as e:
                logger.error("Voyage Embedding request failed: %s", e)
                raise

    async def rerank(
        self,
        query: str,
        documents: List[str],
        model: str,
        top_k: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Rerank documents relative to a query.
        """
        payload = {
            "query": query,
            "documents": documents,
            "model": model
        }
        if top_k:
            payload["top_k"] = top_k

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            try:
                response = await client.post(
                    f"{self.BASE_URL}/rerank",
                    headers=self._headers,
                    json=payload
                )
                response.raise_for_status()
                return response.json()
            except httpx.HTTPStatusError as e:
                logger.error("Voyage Rerank API error: %d - %s", e.response.status_code, e.response.text)
                raise
            except Exception as e:
                logger.error("Voyage Rerank request failed: %s", e)
                raise
