"""DOCX document processor using python-docx."""

import logging
from typing import List

from docx import Document
import io

from core.interfaces.document_processor import DocumentProcessor, ProcessedDocument

logger = logging.getLogger(__name__)


class DOCXProcessor(DocumentProcessor):
    """Process DOCX files into extracted text."""

    def process(self, content: bytes, filename: str) -> ProcessedDocument:
        """Extract text from DOCX bytes."""
        try:
            doc = Document(io.BytesIO(content))
            paragraphs = []

            for para in doc.paragraphs:
                text = para.text.strip()
                if text:
                    paragraphs.append(text)

            # Also extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(
                        cell.text.strip() for cell in row.cells if cell.text.strip()
                    )
                    if row_text:
                        paragraphs.append(row_text)

            full_text = "\n\n".join(paragraphs)

            logger.info(
                "Processed DOCX: %s (%d paragraphs, %d chars)",
                filename, len(paragraphs), len(full_text),
            )

            return ProcessedDocument(
                text=full_text,
                metadata={
                    "source": filename,
                    "type": "docx",
                    "paragraphs": len(paragraphs),
                },
            )
        except Exception as e:
            logger.error("Failed to process DOCX %s: %s", filename, e)
            raise ValueError(f"Failed to process DOCX: {e}")

    @property
    def supported_extensions(self) -> List[str]:
        return [".docx"]
