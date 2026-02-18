"""
FastAPI router — all API endpoints.

Endpoints:
- POST /chat — ask a question (RAG pipeline)
- POST /ingest_knowledge — upload a document
- GET  /health — service health check
- GET  /stats — usage statistics
- POST /reload-config — hot-reload RAG config
"""

import logging
import uuid
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException

from api.schemas import (
    ChatRequest,
    ChatResponse,
    IngestResponse,
    HealthResponse,
    StatsResponse,
    WebIngestRequest,
    ApiIngestRequest,
    UnfoundQueryResponse,
)
from core.interfaces.vector_store import DocumentChunk
from factory import ServiceFactory
from providers.document_processors.web_processor import WebProcessor
from providers.document_processors.api_processor import ApiProcessor
from services.feedback_service import FeedbackService
import httpx
from fastapi import BackgroundTasks

logger = logging.getLogger(__name__)

router = APIRouter()

# Factory reference — set by main.py at startup
_factory: ServiceFactory | None = None


def set_factory(factory: ServiceFactory) -> None:
    """Set the service factory (called once at startup)."""
    global _factory
    global _factory
    _factory = factory
    # Initialize feedback service
    global _feedback_service
    _feedback_service = FeedbackService()

_feedback_service: FeedbackService | None = None

def _get_feedback_service() -> FeedbackService:
    if _feedback_service is None:
        raise HTTPException(status_code=503, detail="Feedback service not initialized")
    return _feedback_service


def _get_factory() -> ServiceFactory:
    if _factory == None:
        raise HTTPException(status_code=503, detail="Service not initialized")
    return _factory


# ─── Chat Endpoint ──────────────────────────────────────

@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Process a chat query through the RAG pipeline."""
    factory = _get_factory()

    try:
        # Convert history to dict format
        history = [
            {"role": msg.role, "content": msg.content}
            for msg in request.history
        ]
        
        # Log incoming request
        logger.info("Chat request: %s", request.query)

        # Execute pipeline
        result = await factory.rag_pipeline.query(
            user_query=request.query,
            chat_history=history,
        )



        # Agent-Review Logic: Track unfound queries
        if result.is_unfound:
            feedback = _get_feedback_service()
            await feedback.add_unfound(
                query=request.query,
                context={
                    "history_len": len(history),
                    "user_id": request.user_id,
                    "bot_response": result.answer
                }
            )

        return ChatResponse(
            answer=result.answer,
            citations=result.citations,
            unfound=result.is_unfound,
            is_shortcut=result.is_shortcut,
            intent=result.detected_intent,
            missing_info=result.missing_info,
        )
    except Exception as e:
        logger.error("Chat endpoint error: %s", str(e), exc_info=True)
        # Check if it is a safe-to-expose error? For now, 500
        raise HTTPException(status_code=500, detail=str(e))


# ─── Ingest Endpoints ───────────────────────────────────

@router.post("/ingest_knowledge", response_model=IngestResponse)
async def ingest_knowledge(file: UploadFile = File(...)):
    """Upload and ingest a document (PDF, TXT, MD, DOCX)."""
    factory = _get_factory()
    
    filename = file.filename or "unknown"
    logger.info("Ingesting document: %s", filename)

    try:
        content = await file.read()
        
        # 1. Process document
        ext = "".join(Path(filename).suffixes)
        processor = factory.get_processor_for(ext)
        if not processor:
             raise ValueError(f"No processor found for file type: {ext}")
             
        doc = processor.process(
            content=content,
            filename=filename
        )
        
        # 2. Store original (optional, for debugging/reference)
        # We can store it in the local doc store
        doc_id = str(uuid.uuid4())
        await factory.document_store.save(
            file_name=filename,
            content=content,
            metadata={"id": doc_id}
        )
        
        # 3. Chunking
        text_chunks = factory.text_splitter.split(doc.text)
        chunks = []
        for tc in text_chunks:
            chunks.append(DocumentChunk(
                id=str(uuid.uuid4()),
                content=tc.text,
                metadata={
                    **doc.metadata,
                    "doc_id": doc_id,
                    "chunk_index": tc.chunk_index
                }
            ))
            
        # Generate embeddings
        texts = [c.content for c in chunks]
        embeddings = await factory.embeddings.embed_batch(texts)
        for chunk, emb in zip(chunks, embeddings):
            chunk.embedding = emb
            
        await factory.vector_store.add_chunks(chunks)
        await factory.vector_store.save()
        
        logger.info(
            "Ingested document: %s → %d chunks",
            filename, len(chunks)
        )

        
        # Agent-Review Logic: Reassess pending queries
        feedback = _get_feedback_service()
        # Trigger background reassessment
        # background_tasks.add_task(feedback.reassess_pending, factory.retriever)
        # For now, just fire and forget loop
        import asyncio
        asyncio.create_task(feedback.reassess_pending(factory.retriever))

        return IngestResponse(
            status="success",
            document_id=doc_id,
            filename=filename,
            chunks_created=len(chunks),
        )

    except ValueError as e:
        logger.warning("Ingest validation error: %s", e)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Ingest failed: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail="Document ingestion failed")


@router.post("/ingest_web", response_model=IngestResponse)
async def ingest_web(request: WebIngestRequest):
    """Crawl and ingest a web page."""
    factory = _get_factory()
    processor = WebProcessor()  # Instantiate directly for now
    
    logger.info("Ingesting web page: %s", request.url)
    
    try:
        async with httpx.AsyncClient(follow_redirects=True, verify=False) as client:
            resp = await client.get(request.url, timeout=30.0)
            resp.raise_for_status()
            content = resp.content
            
        # Process
        doc = processor.process(content, request.url)
        
        # Store metadata only in doc store? Or skip raw storage for web/api?
        # Let's skip raw storage for now to keep it simple, or store a text file.
        doc_id = str(uuid.uuid4())
        
        # Chunking
        text_chunks = factory.text_splitter.split(doc.text)
        chunks = []
        for tc in text_chunks:
            chunks.append(DocumentChunk(
                id=str(uuid.uuid4()),
                content=tc.text,
                metadata={
                    **doc.metadata,
                    "doc_id": doc_id,
                    "chunk_index": tc.chunk_index
                }
            ))
            
        # Generate embeddings
        texts = [c.content for c in chunks]
        embeddings = await factory.embeddings.embed_batch(texts)
        for chunk, emb in zip(chunks, embeddings):
            chunk.embedding = emb
            
        await factory.vector_store.add_chunks(chunks)
        await factory.vector_store.save()
        
        logger.info("Ingested web page: %s → %d chunks", request.url, len(chunks))
        
        return IngestResponse(
            status="success",
            document_id=doc_id,
            filename=request.url,
            chunks_created=len(chunks),
        )
        
    except httpx.HTTPError as e:
        logger.error("Web crawl failed: %s", e)
        raise HTTPException(status_code=400, detail=f"Failed to fetch URL: {e}")
    except Exception as e:
        logger.error("Web ingest failed: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Web ingestion failed: {e}")


@router.post("/ingest_api", response_model=IngestResponse)
async def ingest_api(request: ApiIngestRequest):
    """Fetch and ingest data from a JSON API."""
    factory = _get_factory()
    processor = ApiProcessor()
    
    logger.info("Ingesting API: %s %s", request.method, request.url)
    
    try:
        async with httpx.AsyncClient(verify=False) as client:
            resp = await client.request(
                method=request.method,
                url=request.url,
                headers=request.headers,
                json=request.body,
                timeout=30.0
            )
            resp.raise_for_status()
            content = resp.content
            
        # Process
        doc = processor.process(content, request.url)
        
        doc_id = str(uuid.uuid4())
        
        # Chunking
        text_chunks = factory.text_splitter.split(doc.text)
        chunks = []
        for tc in text_chunks:
            chunks.append(DocumentChunk(
                id=str(uuid.uuid4()),
                content=tc.text,
                metadata={
                    **doc.metadata,
                    "doc_id": doc_id,
                    "chunk_index": tc.chunk_index
                }
            ))
            
        # Generate embeddings
        texts = [c.content for c in chunks]
        embeddings = await factory.embeddings.embed_batch(texts)
        for chunk, emb in zip(chunks, embeddings):
            chunk.embedding = emb
            
        await factory.vector_store.add_chunks(chunks)
        await factory.vector_store.save()
        
        logger.info("Ingested API data: %s → %d chunks", request.url, len(chunks))
        
        return IngestResponse(
            status="success",
            document_id=doc_id,
            filename=request.url,
            chunks_created=len(chunks),
        )

    except httpx.HTTPError as e:
        logger.error("API fetch failed: %s", e)
        raise HTTPException(status_code=400, detail=f"Failed to call API: {e}")
    except Exception as e:
        logger.error("API ingest failed: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"API ingestion failed: {e}")


# ─── Health & Stats ─────────────────────────────────────

@router.get("/health", response_model=HealthResponse)
async def health():
    """Service health check."""
    factory = _get_factory()
    docs = await factory.document_store.list_documents()
    return HealthResponse(
        status="ok",
        vector_count=factory.vector_store.count,
        documents_count=len(docs),
    )


@router.get("/stats", response_model=StatsResponse)
async def stats():
    """Get usage statistics."""
    factory = _get_factory()
    docs = await factory.document_store.list_documents()
    return StatsResponse(
        token_usage=factory.token_counter.get_stats(),
        cache_stats=factory.cache.get_stats(),
        vector_count=factory.vector_store.count,
        documents_count=len(docs),
    )


@router.post("/reload-config")
async def reload_config():
    """Hot-reload RAG configuration from rag_config.yaml."""
    factory = _get_factory()
    factory.rag_config.reload()
    logger.info("RAG config reloaded")
    logger.info("RAG config reloaded")
    return {"status": "config reloaded"}


@router.get("/agent-review", response_model=list[UnfoundQueryResponse])
async def agent_review():
    """Get list of pending unfound queries."""
    feedback = _get_feedback_service()
    pending = await feedback.get_pending()
    return [
        UnfoundQueryResponse(
            id=p.id,
            query=p.query,
            created_at=p.created_at,
            status=p.status,
            resolution_details=p.resolution_details,
            user_id=p.context.get("user_id"),
            bot_response=p.context.get("bot_response"),
        )
        for p in pending
    ]
