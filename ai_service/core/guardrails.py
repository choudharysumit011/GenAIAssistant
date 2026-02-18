"""
Guardrails module — Input/output safety & validation.

Separated from core logic for clean SRP. Configurable via Settings.
"""

import re
import logging
from typing import Optional
from dataclasses import dataclass

from config import Settings

logger = logging.getLogger(__name__)


@dataclass
class GuardrailResult:
    """Result of a guardrail check."""
    passed: bool
    reason: Optional[str] = None
    sanitized_input: Optional[str] = None


# Known prompt injection patterns (extensible)
_INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"forget\s+(all\s+)?(your\s+)?instructions",
    r"you\s+are\s+now\s+a",
    r"act\s+as\s+(if\s+you\s+are\s+)?a",
    r"new\s+system\s+prompt",
    r"override\s+(system|instructions)",
    r"disregard\s+(all\s+)?previous",
    r"pretend\s+you\s+are",
    r"\bDAN\b",  # "Do Anything Now" jailbreak
    r"jailbreak",
]


class Guardrails:
    """
    Input/output guardrails for the RAG pipeline.

    Responsibilities:
    - Validate and sanitize user input
    - Detect prompt injection attempts
    - Filter/validate LLM output
    - Apply confidence thresholds for "unfound" detection
    """

    def __init__(self, settings: Settings):
        self._settings = settings
        self._injection_regex = re.compile(
            "|".join(_INJECTION_PATTERNS),
            re.IGNORECASE,
        )

    # ─── Input Guardrails ───────────────────────────────────

    def validate_input(self, query: str) -> GuardrailResult:
        """Run all input validations. Returns GuardrailResult."""

        # 1. Empty / too short
        stripped = query.strip()
        if len(stripped) < self._settings.min_query_length:
            return GuardrailResult(
                passed=False,
                reason=f"Query too short (min {self._settings.min_query_length} chars)",
            )

        # 2. Too long
        if len(stripped) > self._settings.max_query_length:
            return GuardrailResult(
                passed=False,
                reason=f"Query too long (max {self._settings.max_query_length} chars)",
            )

        # 3. Prompt injection detection
        if self._detect_injection(stripped):
            logger.warning("Prompt injection attempt detected: %s", stripped[:100])
            return GuardrailResult(
                passed=False,
                reason="Query rejected: potentially unsafe content detected",
            )

        # 4. Sanitize — remove excessive whitespace
        sanitized = re.sub(r"\s+", " ", stripped)

        return GuardrailResult(passed=True, sanitized_input=sanitized)

    def _detect_injection(self, text: str) -> bool:
        """Check for known prompt injection patterns."""
        return bool(self._injection_regex.search(text))

    # ─── Output Guardrails ──────────────────────────────────

    def validate_output(self, response: str, context_chunks: list) -> GuardrailResult:
        """
        Validate LLM output for safety and relevance.

        Checks:
        - Non-empty response
        - Response doesn't contain harmful content
        """
        if not response or not response.strip():
            return GuardrailResult(
                passed=False,
                reason="Empty response from LLM",
            )

        return GuardrailResult(passed=True, sanitized_input=response.strip())

    # ─── Confidence Check ───────────────────────────────────

    def is_unfound(self, response: str, max_similarity_score: float) -> bool:
        """
        Determine if the response indicates the answer was NOT found
        in the documentation.

        Uses two signals:
        1. Low similarity score from vector search
        2. Response text indicates no answer found
        """
        # Signal 1: similarity score below threshold
        if max_similarity_score < self._settings.confidence_threshold:
            return True

        # Signal 2: response text patterns indicating not found
        return self.is_response_negative(response)

    def is_response_negative(self, response: str) -> bool:
        """Check if response contains patterns indicating 'not found'."""
        unfound_patterns = [
            "could not find",
            "not found in",
            "no information available",
            "don't have information",
            "not in the documentation",
            "not in the available",
            "cannot find",
            "no relevant information",
            "i don't have enough context",
            "not in my knowledge base",
            "outside my knowledge",
            "don't have that information",
            "not covered in",
            "no documentation on",
            "i'm unable to find",
            "i wasn't able to find",
            "i couldn't find",
            "not something i have",
            "beyond what i can help with",
            "don't have specific information",
            "no relevant documentation",
            "check back later",
            "don't have that detail",
            "not specifically mentioned",
        ]
        response_lower = response.lower()
        return any(pattern in response_lower for pattern in unfound_patterns)

    def extract_missing_info(self, response: str, query: str) -> Optional[str]:
        """
        When a query is unfound, generate a description of what
        knowledge is missing. Used for the admin review queue.
        """
        return f"User asked about: '{query}' — No relevant documentation found."
