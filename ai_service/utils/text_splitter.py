"""
Smart text splitting for document chunking.

Supports configurable chunk sizes per document type.
Uses recursive character splitting with overlap.
"""

from typing import List
from dataclasses import dataclass


@dataclass
class TextChunk:
    """A chunk of text with its position metadata."""
    text: str
    chunk_index: int
    start_char: int
    end_char: int


class TextSplitter:
    """
    Recursive character text splitter with configurable separators.

    Tries to split on paragraph breaks first, then sentences,
    then words — preserving semantic boundaries.
    """

    SEPARATORS = ["\n\n", "\n", ". ", "! ", "? ", "; ", ", ", " "]

    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be less than chunk_size")
        self._chunk_size = chunk_size
        self._chunk_overlap = chunk_overlap

    def split(self, text: str) -> List[TextChunk]:
        """Split text into overlapping chunks."""
        if not text or not text.strip():
            return []

        # Clean the text
        text = text.strip()

        if len(text) <= self._chunk_size:
            return [TextChunk(text=text, chunk_index=0, start_char=0, end_char=len(text))]

        chunks = []
        start = 0
        chunk_index = 0

        while start < len(text):
            end = start + self._chunk_size

            if end >= len(text):
                # Last chunk — take everything remaining
                chunk_text = text[start:]
                chunks.append(TextChunk(
                    text=chunk_text.strip(),
                    chunk_index=chunk_index,
                    start_char=start,
                    end_char=len(text),
                ))
                break

            # Try to find a good split point (semantic boundary)
            split_point = self._find_split_point(text, start, end)
            chunk_text = text[start:split_point]

            chunks.append(TextChunk(
                text=chunk_text.strip(),
                chunk_index=chunk_index,
                start_char=start,
                end_char=split_point,
            ))

            # Move forward with overlap
            start = split_point - self._chunk_overlap
            if start <= chunks[-1].start_char:
                # Prevent infinite loop — just step forward
                start = split_point
            chunk_index += 1

        return [c for c in chunks if c.text]  # filter empty

    def _find_split_point(self, text: str, start: int, end: int) -> int:
        """Find the best split point near `end`, preferring semantic boundaries."""
        # Look backwards from end to find a clean separator
        search_start = max(start + self._chunk_size // 2, start)

        for separator in self.SEPARATORS:
            # Find the last occurrence of this separator before end
            pos = text.rfind(separator, search_start, end)
            if pos != -1:
                return pos + len(separator)

        # No good separator found — hard split at end
        return end
