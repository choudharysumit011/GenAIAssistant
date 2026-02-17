"""
Prometheus metrics definitions for the AI Service.

Centralized metric registry — all counters, histograms, and gauges
are defined here and imported by middleware/providers.

Production-ready: labels designed for Grafana dashboard queries.
"""

from prometheus_client import (
    Counter,
    Histogram,
    Gauge,
    Info,
    generate_latest,
    CONTENT_TYPE_LATEST,
)

# ─── Service Info ────────────────────────────────────────

SERVICE_INFO = Info("ai_service", "AI Service build information")
SERVICE_INFO.info({
    "version": "2.0.0",
    "service": "onboarding-ai",
})

# ─── HTTP Request Metrics ────────────────────────────────

HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)

HTTP_REQUEST_DURATION = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "endpoint"],
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0],
)

HTTP_REQUESTS_IN_PROGRESS = Gauge(
    "http_requests_in_progress",
    "Number of HTTP requests currently being processed",
    ["method", "endpoint"],
)

# ─── LLM Model Metrics ──────────────────────────────────

LLM_CALLS_TOTAL = Counter(
    "llm_calls_total",
    "Total LLM API calls",
    ["provider", "model", "status"],  # status: success, error
)

LLM_CALL_DURATION = Histogram(
    "llm_call_duration_seconds",
    "LLM API call duration in seconds",
    ["provider", "model"],
    buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 60.0, 120.0],
)

LLM_TOKENS_TOTAL = Counter(
    "llm_tokens_total",
    "Total tokens consumed by LLM calls",
    ["provider", "model"],
)

LLM_FALLBACKS_TOTAL = Counter(
    "llm_fallbacks_total",
    "Total times a fallback model was used",
    ["provider", "primary_model", "fallback_model"],
)

# ─── RAG Pipeline Metrics ───────────────────────────────

RAG_QUERIES_TOTAL = Counter(
    "rag_queries_total",
    "Total RAG pipeline queries",
    ["status"],  # found, unfound, cached, error
)

RAG_QUERY_DURATION = Histogram(
    "rag_query_duration_seconds",
    "RAG pipeline end-to-end duration",
    buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0],
)

RETRIEVAL_DURATION = Histogram(
    "retrieval_duration_seconds",
    "Vector search + retrieval duration",
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0],
)

DOCUMENTS_INGESTED_TOTAL = Counter(
    "documents_ingested_total",
    "Total documents ingested",
    ["doc_type"],  # pdf, docx, txt, md
)

VECTOR_STORE_SIZE = Gauge(
    "vector_store_size",
    "Current number of vectors in FAISS index",
)


def get_metrics() -> bytes:
    """Generate Prometheus metrics output."""
    return generate_latest()


def get_content_type() -> str:
    """Get the Prometheus content type header."""
    return CONTENT_TYPE_LATEST
