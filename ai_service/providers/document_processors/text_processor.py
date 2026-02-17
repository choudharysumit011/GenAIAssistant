"""Plain text and markdown document processor."""

import logging
from typing import List

from core.interfaces.document_processor import DocumentProcessor, ProcessedDocument

logger = logging.getLogger(__name__)


class TextProcessor(DocumentProcessor):
    """Process plain text (.txt) and markdown (.md) files."""

    def process(self, content: bytes, filename: str) -> ProcessedDocument:
        """Extract text from raw bytes."""
        try:
            # Try UTF-8 first, then fall back to latin-1
            try:
                text = content.decode("utf-8")
            except UnicodeDecodeError:
                text = content.decode("latin-1")

            text = text.strip()
            file_ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "txt"

            logger.info(
                "Processed %s: %s (%d chars)",
                file_ext.upper(), filename, len(text),
            )

            return ProcessedDocument(
                text=text,
                metadata={
                    "source": filename,
                    "type": file_ext,
                },
            )
        except Exception as e:
            logger.error("Failed to process text file %s: %s", filename, e)
            raise ValueError(f"Failed to process text file: {e}")

    @property
    def supported_extensions(self) -> List[str]:
        return [".txt", ".md"]
