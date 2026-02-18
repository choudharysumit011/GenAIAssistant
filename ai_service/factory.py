"""
Service Factory — Dependency Injection container.

Wires all components together based on configuration.
Single source of truth for object creation and lifecycle.
"""

import logging
from pathlib import Path
from typing import Dict, List

from config import Settings, RAGConfig, get_settings, get_rag_config
from core.guardrails import Guardrails
from core.retriever import Retriever
from core.rag_pipeline import RAGPipeline
from core.interfaces.document_processor import DocumentProcessor
from core.interfaces.llm_provider import LLMProvider
from providers.gemini_llm import GeminiLLM
from providers.openai_llm import OpenAILLM
from providers.openrouter_llm import OpenRouterLLM
from providers.huggingface_llm import HuggingFaceLLM
from providers.load_balancer import LLMLoadBalancer
from providers.gemini_embeddings import GeminiEmbeddings
from providers.voyage_embeddings import VoyageEmbeddings
from providers.voyage_reranker import VoyageReranker
from providers.openrouter_embeddings import OpenRouterEmbeddings
from providers.fallback_embeddings import FallbackEmbeddingProvider
from providers.faiss_store import FAISSStore
from providers.local_document_store import LocalDocumentStore
from providers.memory_cache import MemoryCache
from providers.document_processors.pdf_processor import PDFProcessor
from providers.document_processors.docx_processor import DOCXProcessor
from providers.document_processors.text_processor import TextProcessor
from core.interfaces.reranker import Reranker
from utils.text_splitter import TextSplitter
from utils.token_counter import TokenCounter
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class ServiceFactory:
    """
    Central factory that creates and wires all service components.

    Usage:
        factory = ServiceFactory()
        await factory.initialize()
        pipeline = factory.rag_pipeline
    """

    def __init__(
        self,
        settings: Settings | None = None,
        rag_config: RAGConfig | None = None,
    ):
        self._settings = settings or get_settings()
        self._rag_config = rag_config or get_rag_config()

        # Component instances (lazily created)
        self._llm = None
        self._embeddings = None
        self._vector_store = None
        self._document_store = None
        self._cache = None
        self._guardrails = None
        self._retriever = None
        self._rag_pipeline = None
        self._token_counter = None
        self._document_processors: Dict[str, DocumentProcessor] = {}
        self._text_splitter = None
        self._initialized = False

    async def initialize(self) -> None:
        """Initialize all components and load persisted data."""
        if self._initialized:
            return

        logger.info("Initializing service factory...")

        # Create all components
        self._create_components()

        # Load persisted FAISS index
        await self._vector_store.load()

        self._initialized = True
        logger.info(
            "Service factory initialized (FAISS vectors: %d)",
            self._vector_store.count,
        )

    def _create_components(self) -> None:
        """Create all component instances with dependency injection."""
        s = self._settings

        # --- Standalone components ---
        self._token_counter = TokenCounter()
        self._guardrails = Guardrails(s)

        self._cache = MemoryCache(
            max_size=s.cache_max_size,
            default_ttl=s.cache_ttl_seconds,
        )

        # --- LLM Providers & Load Balancer ---
        self._llm = self._create_llm(s)

        # --- Embeddings & Reranking ---
        self._embeddings = self._create_embeddings(s)
        self._reranker = self._create_reranker(s)

        # --- Storage ---
        base = Path(__file__).parent
        self._vector_store = FAISSStore(
            index_path=str(base / s.faiss_index_path),
            dimension=self._embeddings.dimension,
        )

        self._document_store = LocalDocumentStore(
            base_path=str(base / s.document_storage_path),
        )

        # --- Document Processors ---
        processors: List[DocumentProcessor] = [
            PDFProcessor(),
            DOCXProcessor(),
            TextProcessor(),
        ]
        for proc in processors:
            for ext in proc.supported_extensions:
                self._document_processors[ext] = proc

        # --- Text Splitter (default config) ---
        self._text_splitter = TextSplitter(
            chunk_size=self._rag_config.chunk_size,
            chunk_overlap=self._rag_config.chunk_overlap,
        )

        # --- Retriever ---
        self._retriever = Retriever(
            embedding_provider=self._embeddings,
            vector_store=self._vector_store,
            cache=self._cache,
            token_counter=self._token_counter,
            reranker=self._reranker,
        )

        # --- RAG Pipeline ---
        self._rag_pipeline = RAGPipeline(
            retriever=self._retriever,
            llm_provider=self._llm,
            guardrails=self._guardrails,
            cache=self._cache,
            rag_config=self._rag_config,
            token_counter=self._token_counter,
        )

    # ─── Accessors ──────────────────────────────────────────

    @property
    def rag_pipeline(self) -> RAGPipeline:
        self._ensure_initialized()
        return self._rag_pipeline

    @property
    def vector_store(self) -> FAISSStore:
        self._ensure_initialized()
        return self._vector_store

    @property
    def document_store(self) -> LocalDocumentStore:
        self._ensure_initialized()
        return self._document_store

    @property
    def embeddings(self) -> GeminiEmbeddings | VoyageEmbeddings:
        self._ensure_initialized()
        return self._embeddings

    @property
    def token_counter(self) -> TokenCounter:
        self._ensure_initialized()
        return self._token_counter

    @property
    def text_splitter(self) -> TextSplitter:
        self._ensure_initialized()
        return self._text_splitter

    @property
    def cache(self) -> MemoryCache:
        self._ensure_initialized()
        return self._cache

    @property
    def guardrails(self) -> Guardrails:
        self._ensure_initialized()
        return self._guardrails

    @property
    def rag_config(self) -> RAGConfig:
        return self._rag_config

    @property
    def retriever(self) -> Retriever:
        self._ensure_initialized()
        return self._retriever

    @property
    def settings(self) -> Settings:
        return self._settings

    def get_processor_for(self, extension: str) -> DocumentProcessor | None:
        """Get the document processor for a file extension."""
        return self._document_processors.get(extension.lower())

    def get_text_splitter_for(self, doc_type: str) -> TextSplitter:
        """Get a text splitter configured for a specific document type."""
        config = self._rag_config.chunk_config_for(doc_type)
        return TextSplitter(
            chunk_size=config["chunk_size"],
            chunk_overlap=config["chunk_overlap"],
        )

    def _create_llm(self, s: Settings) -> LLMProvider:
        """
        Create the LLM provider(s) based on strategy config.

        Strategies:
        - 'round_robin': Alternate between Gemini and OpenAI
        - 'gemini_only': Only use Gemini models
        - 'openai_only': Only use OpenAI models
        """
        providers: list[LLMProvider] = []
        strategy = s.llm_strategy.lower()

        # --- Build Gemini provider ---
        if strategy in ("round_robin", "gemini_only"):
            gemini = GeminiLLM(
                api_key=s.google_api_key,
                model_name=s.gemini_primary_model,
                fallback_models=[m.strip() for m in s.gemini_fallback_models.split(",") if m.strip()],
                default_temperature=s.llm_temperature,
            )
            providers.append(gemini)

        # --- Build OpenAI provider ---
        if strategy in ("round_robin", "openai_only") and s.openai_api_key:
            openai_llm = OpenAILLM(
                api_key=s.openai_api_key,
                model_name=s.openai_primary_model,
                fallback_models=[m.strip() for m in s.openai_fallback_models.split(",") if m.strip()],
                default_temperature=s.llm_temperature,
            )
            providers.append(openai_llm)

        # --- Build Hugging Face provider ---
        if strategy in ("round_robin", "huggingface_only") and s.huggingface_api_key:
            hf_llm = HuggingFaceLLM(
                api_key=s.huggingface_api_key,
                model_name=s.huggingface_model,
                fallback_models=[m.strip() for m in s.huggingface_fallback_models.split(",") if m.strip()],
                default_temperature=s.llm_temperature,
            )
            providers.append(hf_llm)
        elif strategy == "huggingface_only" and not s.huggingface_api_key:
            logger.warning("Hugging Face API key not set — falling back to Gemini-only strategy")
            if not providers:
                # If huggingface_only but no key, still create Gemini as safety net
                gemini = GeminiLLM(
                    api_key=s.google_api_key,
                    model_name=s.gemini_primary_model,
                    fallback_models=[m.strip() for m in s.gemini_fallback_models.split(",") if m.strip()],
                    default_temperature=s.llm_temperature,
                )
                providers.append(gemini)

        # --- Build OpenRouter provider ---
        if strategy == "openrouter":
            if s.openrouter_api_key:
                openrouter = OpenRouterLLM(
                    api_key=s.openrouter_api_key,
                    model_name=s.openrouter_model,
                    site_url=s.openrouter_site_url,
                    site_name=s.openrouter_site_name,
                    default_temperature=s.llm_temperature,
                )
                providers.append(openrouter)
            else:
                logger.warning("OpenRouter strategy selected but OPENROUTER_API_KEY is missing. Falling back to Gemini.")
                gemini = GeminiLLM(
                    api_key=s.google_api_key,
                    model_name=s.gemini_primary_model,
                    fallback_models=[m.strip() for m in s.gemini_fallback_models.split(",") if m.strip()],
                    default_temperature=s.llm_temperature,
                )
                providers.append(gemini)

        if not providers:
            raise RuntimeError("No LLM providers configured. Check your settings.")

        # Single provider → use directly; multiple → load balancer
        if len(providers) == 1:
            return providers[0]

        return LLMLoadBalancer(providers)

    def _ensure_initialized(self) -> None:
        if not self._initialized:
            raise RuntimeError(
                "ServiceFactory not initialized. Call `await factory.initialize()` first."
            )

    def _create_embeddings(self, s: Settings) -> GeminiEmbeddings | VoyageEmbeddings:
        """Create the embedding provider based on config."""
        provider_type = self._rag_config.embedding_provider.lower()
        
        if provider_type == "voyage" and s.voyage_api_key:
            voyage = VoyageEmbeddings(
                api_key=s.voyage_api_key,
                model_name=s.voyage_embedding_model,
            )
            
            # Add OpenRouter Fallback if key exists
            if s.openrouter_api_key:
                logger.info("Configuring Voyage embeddings with OpenRouter fallback (dim=1024)")
                openrouter = OpenRouterEmbeddings(
                    api_key=s.openrouter_api_key,
                    model_name=s.openrouter_embedding_model,
                    dimensions=1024, # Force match Voyage-4-large/3 dimension
                    site_url=s.openrouter_site_url,
                    site_name=s.openrouter_site_name,
                )
                return FallbackEmbeddingProvider(
                    primary=voyage,
                    fallback=openrouter,
                )
            
            return voyage
        
        # Default to Gemini
        return GeminiEmbeddings(
            api_key=s.google_api_key,
            model_name=s.embedding_model,
        )

    def _create_reranker(self, s: Settings) -> Optional[Reranker]:
        """Create the reranker provider if enabled and key present."""
        if not self._rag_config.rerank_enabled:
            return None
            
        if s.voyage_api_key:
            return VoyageReranker(
                api_key=s.voyage_api_key,
                default_model=self._rag_config.rerank_model,
            )
            
        logger.warning("Reranking enabled but VOYAGE_API_KEY is missing.")
        return None
