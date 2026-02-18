"""
Pydantic request/response schemas for the API.

Matches the Spring Boot DTOs for seamless integration.
"""

from pydantic import BaseModel, Field
from typing import List, Optional


# ─── Chat Schemas ───────────────────────────────────────

class MessageDto(BaseModel):
    """A message in the chat history."""
    role: str = Field(..., description="'user' or 'assistant'")
    content: str = Field(..., description="Message content")


class AttachmentDto(BaseModel):
    """An attached file (base64 encoded)."""
    filename: str
    content: str  # Base64 encoded
    type: str     # MIME type


class ChatRequest(BaseModel):
    """
    Request body for POST /chat.
    Matches Spring Boot's AiChatRequestDto.
    """
    query: str = Field(..., description="User's question")
    history: Optional[List[MessageDto]] = Field(default_factory=list, description="Chat history")
    attachments: Optional[List[AttachmentDto]] = Field(default_factory=list, description="Attached files")
    user_id: Optional[str] = Field(None, description="User ID for tracking")


class ChatResponse(BaseModel):
    """
    Response body for POST /chat.
    Matches Spring Boot's AiChatResponseDto.
    """
    answer: str = Field(..., description="AI's answer")
    citations: List[str] = Field(default_factory=list, description="Source documents cited")
    unfound: bool = Field(False, description="True if answer wasn't found in docs")
    is_shortcut: bool = Field(False, description="True if answered without LLM (NLU shortcut)")
    intent: str = Field("", description="Detected NLU intent (greeting, thanks, etc.)")
    missing_info: Optional[str] = Field(None, description="What knowledge is missing")


# ─── Ingest Schemas ─────────────────────────────────────

class IngestResponse(BaseModel):
    """Response body for POST /ingest_knowledge."""
    status: str
    document_id: str
    filename: str
    chunks_created: int


# ─── Health / Stats ─────────────────────────────────────

class HealthResponse(BaseModel):
    """Response for GET /health."""
    status: str = "ok"
    vector_count: int = 0
    documents_count: int = 0


class StatsResponse(BaseModel):
    """Response for GET /stats."""
    token_usage: dict = {}
    cache_stats: dict = {}
    vector_count: int = 0
    documents_count: int = 0


class UnfoundQueryResponse(BaseModel):
    id: int
    query: str
    created_at: str
    status: str
    resolution_details: Optional[str] = None
    user_id: Optional[str] = None
    bot_response: Optional[str] = None


# ─── Web / API Schemas ──────────────────────────────────

class WebIngestRequest(BaseModel):
    """
    Request body for POST /ingest_web.
    """
    url: str = Field(..., description="Target URL to crawl")
    depth: int = Field(1, description="Crawling depth (default: 1)")


class ApiIngestRequest(BaseModel):
    """
    Request body for POST /ingest_api.
    """
    url: str = Field(..., description="Target API endpoint")
    method: str = Field("GET", description="HTTP Method (GET, POST)")
    headers: Optional[dict] = Field({}, description="HTTP Headers (e.g. Authorization)")
    body: Optional[dict] = Field(None, description="JSON Body for POST requests")
