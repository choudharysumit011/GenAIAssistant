"""Abstract base class for document processors (SRP + DIP)."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List


@dataclass
class ProcessedDocument:
    """Result of processing a raw document."""
    text: str
    metadata: dict  # source filename, page numbers, etc.


class DocumentProcessor(ABC):
    """
    Interface for document parsing/processing.

    Each implementation handles one file type.
    Implementations: PDFProcessor, DOCXProcessor, TextProcessor
    """

    @abstractmethod
    def process(self, content: bytes, filename: str) -> ProcessedDocument:
        """Parse raw document bytes into extracted text + metadata."""
        ...

    @property
    @abstractmethod
    def supported_extensions(self) -> List[str]:
        """File extensions this processor handles (e.g., ['.pdf'])."""
        ...
