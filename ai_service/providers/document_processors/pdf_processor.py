"""PDF document processor using pypdf."""

import logging
from typing import List

from pypdf import PdfReader
import io

from core.interfaces.document_processor import DocumentProcessor, ProcessedDocument

logger = logging.getLogger(__name__)


class PDFProcessor(DocumentProcessor):
    """Process PDF files into extracted text."""

    def process(self, content: bytes, filename: str) -> ProcessedDocument:
        """Extract text from PDF bytes."""
        try:
            reader = PdfReader(io.BytesIO(content))
            pages_text = []

            for i, page in enumerate(reader.pages):
                text = page.extract_text()
                if text and text.strip():
                    pages_text.append(f"[Page {i + 1}]\n{text.strip()}")

            full_text = "\n\n".join(pages_text)

            logger.info(
                "Processed PDF: %s (%d pages, %d chars)",
                filename, len(reader.pages), len(full_text),
            )

            return ProcessedDocument(
                text=full_text,
                metadata={
                    "source": filename,
                    "type": "pdf",
                    "pages": len(reader.pages),
                },
            )
        except Exception as e:
            logger.error("Failed to process PDF %s: %s", filename, e)
            raise ValueError(f"Failed to process PDF: {e}")

    @property
    def supported_extensions(self) -> List[str]:
        return [".pdf"]
