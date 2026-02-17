"""
FastAPI request/response middleware for observability.

Handles:
- Request correlation IDs (X-Request-ID header)
- Structured request/response logging
- Prometheus HTTP metrics (duration, status, in-progress)
- User identification from request context
"""

import time
import logging

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from middleware.logging_config import (
    generate_request_id,
    set_request_context,
    get_request_id,
)
from middleware.metrics import (
    HTTP_REQUESTS_TOTAL,
    HTTP_REQUEST_DURATION,
    HTTP_REQUESTS_IN_PROGRESS,
)

logger = logging.getLogger(__name__)


def _normalize_path(path: str) -> str:
    """Normalize path for metric labels (avoid high cardinality)."""
    # Collapse path params to keep Prometheus label cardinality low
    parts = path.strip("/").split("/")
    normalized = []
    for part in parts:
        # If it looks like a UUID or ObjectId, replace with placeholder
        if len(part) > 20 or (len(part) == 24 and all(c in "0123456789abcdef" for c in part)):
            normalized.append("{id}")
        else:
            normalized.append(part)
    return "/" + "/".join(normalized) if normalized else "/"


class ObservabilityMiddleware(BaseHTTPMiddleware):
    """
    Middleware that instruments every HTTP request with:
    - Unique request ID (passed via X-Request-ID header)
    - Structured JSON logging
    - Prometheus metrics
    """

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        # --- Skip metrics endpoint itself ---
        if request.url.path == "/metrics":
            return await call_next(request)

        # --- Generate or use existing request ID ---
        request_id = request.headers.get("X-Request-ID", generate_request_id())
        user = request.headers.get("X-User-Email", "-")
        set_request_context(request_id, user)

        method = request.method
        path = _normalize_path(request.url.path)

        # Track in-progress requests
        HTTP_REQUESTS_IN_PROGRESS.labels(method=method, endpoint=path).inc()
        start_time = time.perf_counter()

        # Log request start
        logger.info(
            "→ %s %s",
            method,
            request.url.path,
            extra={"method": method, "path": request.url.path, "endpoint": path},
        )

        try:
            response = await call_next(request)
            duration = time.perf_counter() - start_time
            status = str(response.status_code)

            # Record metrics
            HTTP_REQUESTS_TOTAL.labels(
                method=method, endpoint=path, status=status
            ).inc()
            HTTP_REQUEST_DURATION.labels(
                method=method, endpoint=path
            ).observe(duration)

            # Log response
            duration_ms = round(duration * 1000, 1)
            log_level = logging.WARNING if response.status_code >= 400 else logging.INFO
            logger.log(
                log_level,
                "← %s %s → %s (%sms)",
                method, request.url.path, status, duration_ms,
                extra={
                    "method": method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration_ms": duration_ms,
                },
            )

            # Add observability headers to response
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Response-Time-Ms"] = str(duration_ms)

            return response

        except Exception as e:
            duration = time.perf_counter() - start_time
            duration_ms = round(duration * 1000, 1)

            HTTP_REQUESTS_TOTAL.labels(
                method=method, endpoint=path, status="500"
            ).inc()
            HTTP_REQUEST_DURATION.labels(
                method=method, endpoint=path
            ).observe(duration)

            logger.error(
                "← %s %s → 500 (%sms) ERROR: %s",
                method, request.url.path, duration_ms, str(e),
                extra={
                    "method": method,
                    "path": request.url.path,
                    "status_code": 500,
                    "duration_ms": duration_ms,
                    "error": str(e),
                },
                exc_info=True,
            )
            raise

        finally:
            HTTP_REQUESTS_IN_PROGRESS.labels(method=method, endpoint=path).dec()
