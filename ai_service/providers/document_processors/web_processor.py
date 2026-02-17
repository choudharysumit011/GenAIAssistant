"""Web content processor using Trafilatura for high-quality extraction."""

import logging
from typing import List
import trafilatura

from core.interfaces.document_processor import DocumentProcessor, ProcessedDocument

logger = logging.getLogger(__name__)


class WebProcessor(DocumentProcessor):
    """Process web pages into extracted text using Trafilatura."""

    def process(self, content: bytes, filename: str) -> ProcessedDocument:
        """
        Process HTML content.
        'filename' is expected to be the URL.
        'content' is the raw HTML bytes.
        """
        try:
            # Trafilatura expects a string for the downloaded content
            html_content = content.decode("utf-8", errors="ignore")
            
            # Extract main content
            text = trafilatura.extract(
                html_content,
                include_comments=False,
                include_tables=True,
                no_fallback=False
            )

            if not text:
                logger.warning("Trafilatura extracted no text from %s. Fallback to basic extraction.", filename)
                # Fallback: extracting text from the bare html if trafilatura fails
                text = trafilatura.html2txt(html_content) or ""

            logger.info(
                "Processed Web Page: %s (%d chars)",
                filename, len(text),
            )

            return ProcessedDocument(
                text=text,
                metadata={
                    "source": filename,
                    "type": "web",
                    "extractor": "trafilatura"
                },
            )
        except Exception as e:
            logger.error("Failed to process web page %s: %s", filename, e)
            raise ValueError(f"Failed to process web page: {e}")

    @property
    def supported_extensions(self) -> List[str]:
        return [".html", ".htm"]
