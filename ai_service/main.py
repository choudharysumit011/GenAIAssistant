"""
Onboarding Assistant — AI Service Entry Point.

FastAPI application with:
- Structured JSON logging (disk + console)
- Prometheus metrics endpoint (/metrics)
- Request observability middleware (correlation IDs, timing)
- CORS for Spring Boot backend + React frontend
"""

import logging
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import Response

from config import get_settings
from factory import ServiceFactory
from api.router import router, set_factory
from middleware.logging_config import setup_logging
from middleware.request_middleware import ObservabilityMiddleware
from middleware.metrics import get_metrics, get_content_type, VECTOR_STORE_SIZE

# ─── Logging Setup (MUST be first) ────────────────────────

settings = get_settings()
setup_logging(
    log_level=settings.log_level,
    log_dir="logs",
    json_console=False,  # Set True in production
)
logger = logging.getLogger(__name__)

# ─── App Lifespan (startup/shutdown) ────────────────────

factory: ServiceFactory | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize services on startup, cleanup on shutdown."""
    global factory

    logger.info("🚀 Starting AI Service...")

    try:
        factory = ServiceFactory(settings=settings)
        await factory.initialize()
        set_factory(factory)

        # Set initial vector store gauge
        VECTOR_STORE_SIZE.set(factory.vector_store.count)

        logger.info("✅ AI Service ready (vectors: %d)", factory.vector_store.count)
    except Exception as e:
        logger.error("❌ Failed to initialize: %s", e, exc_info=True)
        raise

    yield

    # Shutdown
    logger.info("Shutting down AI Service...")
    if factory:
        try:
            await factory.vector_store.save()
            logger.info("FAISS index saved on shutdown")
        except Exception as e:
            logger.warning("Failed to save index on shutdown: %s", e)


# ─── FastAPI App ────────────────────────────────────────

app = FastAPI(
    title="Onboarding Assistant AI Service",
    description="RAG-powered AI service for onboarding documentation Q&A",
    version="2.0.0",
    lifespan=lifespan,
)

# Observability middleware (MUST be added before CORS)
app.add_middleware(ObservabilityMiddleware)

# CORS — allow Spring Boot backend + React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8081",  # Spring Boot
        "http://localhost:5173",  # Vite dev server
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API routes
app.include_router(router)


# ─── Prometheus Metrics Endpoint ──────────────────────

@app.get("/metrics", include_in_schema=False)
async def metrics():
    """Prometheus scrape endpoint."""
    return Response(
        content=get_metrics(),
        media_type=get_content_type(),
    )


# ─── Health Check ────────────────────────────────────

@app.get("/health", include_in_schema=False)
async def health():
    """Health check for monitoring systems."""
    return {
        "status": "healthy",
        "service": "onboarding-ai",
        "version": "2.0.0",
        "vectors": factory.vector_store.count if factory else 0,
    }


# ─── CLI Entry Point ───────────────────────────────────

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
