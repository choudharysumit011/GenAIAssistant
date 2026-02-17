"""Abstract base class for document storage (SRP + DIP)."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from datetime import datetime


@dataclass
class StoredDocument:
    """Metadata about a stored document."""
    id: str
    filename: str
    file_type: str
    storage_path: str
    size_bytes: int
    uploaded_at: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)


class DocumentStore(ABC):
    """
    Interface for raw document storage.

    Implementations: LocalDocumentStore, (future) S3DocumentStore, GCSDocumentStore
    """

    @abstractmethod
    async def store(self, filename: str, content: bytes) -> StoredDocument:
        """Store a document and return its metadata."""
        ...

    @abstractmethod
    async def retrieve(self, document_id: str) -> bytes:
        """Retrieve document content by ID."""
        ...

    @abstractmethod
    async def delete(self, document_id: str) -> bool:
        """Delete a document. Returns True if deleted."""
        ...

    @abstractmethod
    async def list_documents(self) -> List[StoredDocument]:
        """List all stored documents."""
        ...

    @abstractmethod
    async def exists(self, document_id: str) -> bool:
        """Check if a document exists."""
        ...
