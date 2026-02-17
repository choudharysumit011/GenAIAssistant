"""API content processor for JSON responses."""

import logging
import json
from typing import List, Dict, Any, Union
import httpx

from core.interfaces.document_processor import DocumentProcessor, ProcessedDocument

logger = logging.getLogger(__name__)


class ApiProcessor(DocumentProcessor):
    """Process API JSON responses into linear text."""

    def process(self, content: bytes, filename: str) -> ProcessedDocument:
        """
        Process JSON content.
        'filename' is expected to be the URL.
        'content' is expected to be the raw JSON bytes.
        """
        try:
            # Decode JSON
            json_content = json.loads(content.decode("utf-8"))
            
            # Flatten JSON to readable text
            text = self._flatten_json(json_content)
            
            logger.info(
                "Processed API Response: %s (%d chars)",
                filename, len(text),
            )

            return ProcessedDocument(
                text=text,
                metadata={
                    "source": filename,
                    "type": "api",
                },
            )
        except Exception as e:
            logger.error("Failed to process API response %s: %s", filename, e)
            raise ValueError(f"Failed to process API response: {e}")

    def _flatten_json(self, data: Any, prefix: str = "") -> str:
        """Recursively flatten JSON into Key: Value lines."""
        lines = []
        
        if isinstance(data, dict):
            for key, value in data.items():
                new_prefix = f"{prefix}.{key}" if prefix else key
                lines.extend(self._flatten_json(value, new_prefix))
        elif isinstance(data, list):
            for i, item in enumerate(data):
                new_prefix = f"{prefix}[{i}]"
                lines.extend(self._flatten_json(item, new_prefix))
        else:
            # Base case: value
            lines.append(f"{prefix}: {data}")
            
        # Return string for top-level call, list for recursion? 
        # Actually my recursive structure returns list of strings.
        # But look at the return type hint... it's str?
        # Let's fix the return type or logic. 
        # If I want to return a string from top level, I should join at the end.
        
        # Let's start over with a cleaner recursive helper
        return lines

    def process(self, content: bytes, filename: str) -> ProcessedDocument:
        try:
            json_content = json.loads(content.decode("utf-8"))
            lines = self._flatten(json_content)
            text = "\n".join(lines)
            
            logger.info(
                "Processed API Response: %s (%d chars)",
                filename, len(text),
            )
            
            return ProcessedDocument(
                text=text,
                metadata={
                    "source": filename,
                    "type": "api"
                }
            )
        except Exception as e:
             logger.error("Failed to process API response %s: %s", filename, e)
             raise ValueError(f"Failed to process API response: {e}")

    def _flatten(self, data: Any, prefix: str = "") -> List[str]:
        lines = []
        if isinstance(data, dict):
            for key, value in data.items():
                new_prefix = f"{prefix}.{key}" if prefix else key
                lines.extend(self._flatten(value, new_prefix))
        elif isinstance(data, list):
            for i, item in enumerate(data):
                new_prefix = f"{prefix}[{i}]"
                lines.extend(self._flatten(item, new_prefix))
        else:
            if data is not None and str(data).strip():
                lines.append(f"{prefix}: {data}")
        return lines

    @property
    def supported_extensions(self) -> List[str]:
        return [".json"]
