"""
RAG Pipeline — Orchestrates the full Retrieval-Augmented Generation flow.

Flow: Query → NLU → (shortcut | Guardrails → Retrieve → Build Context → LLM → Guardrails) → Response
"""

import logging
from typing import List, Optional
from dataclasses import dataclass, field

from core.retriever import Retriever
from core.guardrails import Guardrails
from core.interfaces.llm_provider import LLMProvider, Message
from core.interfaces.cache import Cache
from core.nlu import NLU, Intent, ConversationContext
from config import RAGConfig
from utils.token_counter import TokenCounter

logger = logging.getLogger(__name__)


@dataclass
class RAGResponse:
    """Complete response from the RAG pipeline."""
    answer: str
    citations: List[str] = field(default_factory=list)
    is_unfound: bool = False
    is_shortcut: bool = False
    detected_intent: str = ""
    missing_info: Optional[str] = None
    tokens_used: int = 0
    max_similarity: float = 0.0


class RAGPipeline:
    """
    Orchestrates the full RAG flow.

    Depends on (injected):
    - Retriever for document search
    - LLMProvider for response generation
    - Guardrails for safety
    - Cache for LLM response caching
    - RAGConfig for tuning parameters
    - TokenCounter for usage tracking
    """

    def __init__(
        self,
        retriever: Retriever,
        llm_provider: LLMProvider,
        guardrails: Guardrails,
        cache: Cache,
        rag_config: RAGConfig,
        token_counter: TokenCounter,
    ):
        self._retriever = retriever
        self._llm = llm_provider
        self._guardrails = guardrails
        self._cache = cache
        self._config = rag_config
        self._token_counter = token_counter
        self._nlu = NLU()
        self._conv_context = ConversationContext()

    async def query(
        self,
        user_query: str,
        chat_history: Optional[List[dict]] = None,
    ) -> RAGResponse:
        """
        Execute the full RAG pipeline.

        Steps:
        0. NLU intent detection (shortcut if conversational)
        1. Input guardrails
        2. Retrieve relevant chunks
        3. Build context from chunks
        4. Generate LLM response
        5. Output guardrails
        6. Return structured response
        """
        # ── Step 0: NLU Intent Detection ──────────────────
        self._conv_context.total_messages += 1
        nlu_result = self._nlu.classify(user_query, self._conv_context)

        if nlu_result.is_shortcut and nlu_result.response:
            logger.info(
                "NLU shortcut → intent=%s, confidence=%.2f: %s",
                nlu_result.intent.value, nlu_result.confidence, user_query[:50],
            )
            self._conv_context.last_intent = nlu_result.intent
            self._conv_context.last_answer_was_shortcut = True
            self._conv_context.last_answer_was_llm = False
            self._conv_context.consecutive_shortcuts += 1
            return RAGResponse(
                answer=nlu_result.response,
                is_unfound=False,
                is_shortcut=True,
                detected_intent=nlu_result.intent.value,
            )

        # If mixed intent, use the extracted knowledge part
        effective_query = nlu_result.knowledge_part or user_query

        # ── Step 1: Input Guardrails ─────────────────────
        input_check = self._guardrails.validate_input(effective_query)
        if not input_check.passed:
            return RAGResponse(
                answer=input_check.reason or "Invalid query.",
                is_unfound=False,
            )
        sanitized_query = input_check.sanitized_input or effective_query

        # ── Step 2: Check LLM response cache ─────────────
        history_str = self._format_history(chat_history)
        cache_key = TokenCounter.hash_for_cache(
            "rag", sanitized_query.lower(), history_str
        )
        cached_response = await self._cache.get(cache_key)
        if cached_response is not None:
            logger.info("RAG response cache hit for: %s", sanitized_query[:50])
            return cached_response

        # ── Step 3: Retrieve relevant chunks ─────────────
        results = await self._retriever.retrieve(
            query=sanitized_query,
            top_k=self._config.top_k,
            similarity_threshold=self._config.similarity_threshold,
            rerank_enabled=self._config.rerank_enabled,
        )

        max_similarity = max((r.score for r in results), default=0.0)

        # ── Step 4: Build context ────────────────────────
        context = self._build_context(results)

        # ── Step 5: Generate LLM response ────────────────
        prompt = self._config.user_prompt_template.format(
            context=context,
            history=history_str,
            query=sanitized_query,
        )

        # Trim prompt if it exceeds context window
        max_tokens = self._config.context_window_max_tokens
        token_count = self._llm.count_tokens(prompt)
        if token_count > max_tokens:
            logger.warning(
                "Prompt exceeds max tokens (%d > %d), trimming context",
                token_count, max_tokens,
            )
            trimmed_results = results[: max(1, len(results) // 2)]
            context = self._build_context(trimmed_results)
            prompt = self._config.user_prompt_template.format(
                context=context,
                history=history_str,
                query=sanitized_query,
            )

        # Build messages for multi-turn conversation
        messages = []
        if chat_history:
            for msg in chat_history[-6:]:
                messages.append(Message(
                    role=msg.get("role", "user"),
                    content=msg.get("content", ""),
                ))
        messages.append(Message(role="user", content=prompt))

        llm_response = await self._llm.generate_with_history(
            messages=messages,
            system_prompt=self._config.system_prompt,
            max_tokens=self._config.max_response_tokens,
        )

        self._token_counter.record_llm_usage(
            input_tokens=token_count,
            output_tokens=llm_response.tokens_used,
        )

        # ── Step 6: Output guardrails ────────────────────
        output_check = self._guardrails.validate_output(
            llm_response.text, results
        )
        answer = output_check.sanitized_input or llm_response.text

        # ── Step 7: Determine if unfound ─────────────────
        is_unfound = self._guardrails.is_unfound(answer, max_similarity)
        missing_info = None
        if is_unfound:
            # HALLUCINATION FIX:
            # If flagged as unfound (likely due to low score) BUT the LLM generated 
            # a positive/helpful answer (hallucination), we must suppress it.
            if not self._guardrails.is_response_negative(answer):
                answer = (
                    "I'm sorry, I don't have enough information in the provided documentation "
                    "to answer that question accurately."
                )
            
            missing_info = self._guardrails.extract_missing_info(
                answer, sanitized_query
            )

        # ── Build response (no raw citations exposed) ────
        response = RAGResponse(
            answer=answer,
            citations=[],  # Don't expose source filenames to the user
            is_unfound=is_unfound,
            is_shortcut=False,
            detected_intent=nlu_result.intent.value if nlu_result.intent != Intent.KNOWLEDGE else "",
            missing_info=missing_info,
            tokens_used=llm_response.tokens_used,
            max_similarity=max_similarity,
        )

        # Update conversation context for next NLU classification
        self._conv_context.last_answer_was_llm = True
        self._conv_context.last_answer_was_unfound = is_unfound
        self._conv_context.last_answer_was_shortcut = False
        self._conv_context.consecutive_shortcuts = 0
        self._conv_context.last_intent = nlu_result.intent

        # Cache the response
        await self._cache.set(cache_key, response)

        return response

    def _build_context(self, results) -> str:
        """Build context string from search results (no filenames exposed to LLM)."""
        if not results:
            return "No relevant documentation found."

        parts = []
        for i, result in enumerate(results, 1):
            # Include content only — no source filenames
            parts.append(
                f"[Excerpt {i}] (relevance: {result.score:.2f})\n"
                f"{result.chunk.content}"
            )
        return "\n\n---\n\n".join(parts)

    def _format_history(self, history: Optional[List[dict]]) -> str:
        """Format chat history for the prompt."""
        if not history:
            return "No previous conversation."

        recent = history[-6:]
        parts = []
        for msg in recent:
            role = msg.get("role", "user").capitalize()
            content = msg.get("content", "")
            if len(content) > 300:
                content = content[:300] + "..."
            parts.append(f"{role}: {content}")
        return "\n".join(parts)
