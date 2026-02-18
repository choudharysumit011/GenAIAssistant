"""
Local filesystem document store implementation.

Stores documents in ai_service/data/documents/ with JSON metadata.
Ready to swap for S3 in the future.
"""

import json
import logging
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import List

from core.interfaces.document_store import DocumentStore, StoredDocument

logger = logging.getLogger(__name__)


class LocalDocumentStore(DocumentStore):
    """
    Concrete document store using the local filesystem.

    Structure:
        {base_path}/
            {document_id}/
                original_file.pdf
                metadata.json
    """

    def __init__(self, base_path: str):
        self._base_path = Path(base_path)
        self._base_path.mkdir(parents=True, exist_ok=True)
        logger.info("LocalDocumentStore initialized at: %s", self._base_path)

    async def store(self, filename: str, content: bytes, metadata: dict = None) -> StoredDocument:
        """Store a document on the local filesystem."""
        doc_id = metadata.get("id") if metadata else str(uuid.uuid4())
        doc_dir = self._base_path / doc_id
        doc_dir.mkdir(parents=True, exist_ok=True)

        # Save the file
        file_path = doc_dir / filename
        with open(file_path, "wb") as f:
            f.write(content)

    async def save(self, file_name: str, content: bytes, metadata: dict = None) -> StoredDocument:
        """Alias for store(), for backward compatibility with router.py."""
        return await self.store(filename=file_name, content=content, metadata=metadata)

        # Determine file type
        file_type = Path(filename).suffix.lower()

        # Create metadata
        doc = StoredDocument(
            id=doc_id,
            filename=filename,
            file_type=file_type,
            storage_path=str(file_path),
            size_bytes=len(content),
            uploaded_at=datetime.utcnow(),
            metadata={"original_filename": filename},
        )

        # Save metadata
        meta_path = doc_dir / "metadata.json"
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "id": doc.id,
                    "filename": doc.filename,
                    "file_type": doc.file_type,
                    "storage_path": doc.storage_path,
                    "size_bytes": doc.size_bytes,
                    "uploaded_at": doc.uploaded_at.isoformat(),
                    "metadata": doc.metadata,
                },
                f,
                indent=2,
            )

        logger.info("Stored document: %s (id=%s, %d bytes)", filename, doc_id, len(content))
        return doc

    async def retrieve(self, document_id: str) -> bytes:
        """Retrieve document content by ID."""
        meta = self._load_metadata(document_id)
        if meta is None:
            raise FileNotFoundError(f"Document {document_id} not found")

        file_path = Path(meta["storage_path"])
        if not file_path.exists():
            raise FileNotFoundError(f"Document file not found: {file_path}")

        with open(file_path, "rb") as f:
            return f.read()

    async def delete(self, document_id: str) -> bool:
        """Delete a document and its directory."""
        doc_dir = self._base_path / document_id
        if not doc_dir.exists():
            return False

        import shutil
        shutil.rmtree(doc_dir)
        logger.info("Deleted document: %s", document_id)
        return True

    async def list_documents(self) -> List[StoredDocument]:
        """List all stored documents."""
        documents = []
        if not self._base_path.exists():
            return documents

        for doc_dir in self._base_path.iterdir():
            if not doc_dir.is_dir():
                continue

            meta = self._load_metadata(doc_dir.name)
            if meta:
                documents.append(
                    StoredDocument(
                        id=meta["id"],
                        filename=meta["filename"],
                        file_type=meta["file_type"],
                        storage_path=meta["storage_path"],
                        size_bytes=meta["size_bytes"],
                        uploaded_at=datetime.fromisoformat(meta["uploaded_at"]),
                        metadata=meta.get("metadata", {}),
                    )
                )

        return sorted(documents, key=lambda d: d.uploaded_at, reverse=True)

    async def exists(self, document_id: str) -> bool:
        """Check if a document exists."""
        doc_dir = self._base_path / document_id
        return doc_dir.exists() and (doc_dir / "metadata.json").exists()

    def _load_metadata(self, document_id: str) -> dict | None:
        """Load metadata JSON for a document."""
        meta_path = self._base_path / document_id / "metadata.json"
        if not meta_path.exists():
            return None
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.warning("Failed to load metadata for %s: %s", document_id, e)
            return None
