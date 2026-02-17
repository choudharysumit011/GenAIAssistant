"""
Structured JSON logging configuration for the AI Service.

Production-ready logging with:
- JSON format for machine parsing (Loki/Promtail/ELK)
- Correlation IDs for request tracing
- Log rotation for disk management
- Human-readable console fallback for development

Logs are written to: logs/ai_service.log (JSON)
Console output: human-readable (dev) or JSON (production)
"""

import logging
import logging.handlers
import json
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from contextvars import ContextVar


# ─── Context Variables (per-request) ─────────────────────

request_id_var: ContextVar[str] = ContextVar("request_id", default="-")
user_var: ContextVar[str] = ContextVar("user", default="-")


def get_request_id() -> str:
    return request_id_var.get()


def get_user() -> str:
    return user_var.get()


def set_request_context(request_id: str, user: str = "-"):
    request_id_var.set(request_id)
    user_var.set(user)


def generate_request_id() -> str:
    return str(uuid.uuid4())[:8]


# ─── JSON Formatter ─────────────────────────────────────

class JSONLogFormatter(logging.Formatter):
    """Structured JSON log formatter for production use."""

    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "service": "onboarding-ai",
            "request_id": get_request_id(),
            "user": get_user(),
        }

        # Add exception info if present
        if record.exc_info and record.exc_info[0]:
            log_entry["exception"] = {
                "type": record.exc_info[0].__name__,
                "message": str(record.exc_info[1]),
                "traceback": self.formatException(record.exc_info),
            }

        # Add extra fields if attached
        for key in ("model", "provider", "duration_ms", "tokens", "status_code",
                     "method", "path", "endpoint", "doc_type", "error"):
            if hasattr(record, key):
                log_entry[key] = getattr(record, key)

        return json.dumps(log_entry, ensure_ascii=False)


# ─── Setup Function ─────────────────────────────────────

def setup_logging(
    log_level: str = "INFO",
    log_dir: str = "logs",
    json_console: bool = False,
    max_bytes: int = 50 * 1024 * 1024,  # 50MB per file
    backup_count: int = 10,             # Keep 10 rotated files = 500MB max
):
    """
    Configure structured logging for the entire AI service.

    Args:
        log_level: Minimum log level (DEBUG, INFO, WARNING, ERROR)
        log_dir: Directory for log files (relative to ai_service/)
        json_console: If True, console output is JSON too (for production)
        max_bytes: Max size per log file before rotation
        backup_count: Number of rotated log files to keep
    """
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)

    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    # Clear existing handlers
    root_logger.handlers.clear()

    # --- JSON File Handler (always JSON, with rotation) ---
    file_handler = logging.handlers.RotatingFileHandler(
        filename=str(log_path / "ai_service.log"),
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding="utf-8",
    )
    file_handler.setFormatter(JSONLogFormatter())
    file_handler.setLevel(logging.DEBUG)  # File gets everything
    root_logger.addHandler(file_handler)

    # --- Error-only file (separate for quick error scanning) ---
    error_handler = logging.handlers.RotatingFileHandler(
        filename=str(log_path / "ai_service_errors.log"),
        maxBytes=max_bytes,
        backupCount=5,
        encoding="utf-8",
    )
    error_handler.setFormatter(JSONLogFormatter())
    error_handler.setLevel(logging.WARNING)
    root_logger.addHandler(error_handler)

    # --- Console Handler ---
    console_handler = logging.StreamHandler(sys.stdout)
    if json_console:
        console_handler.setFormatter(JSONLogFormatter())
    else:
        console_handler.setFormatter(logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        ))
    console_handler.setLevel(getattr(logging, log_level.upper(), logging.INFO))
    root_logger.addHandler(console_handler)

    # Suppress noisy third-party loggers
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)

    logging.getLogger(__name__).info(
        "Logging configured — level=%s, dir=%s, json_console=%s, "
        "rotation=%dMB x %d files",
        log_level, log_path.resolve(), json_console,
        max_bytes // (1024 * 1024), backup_count,
    )
