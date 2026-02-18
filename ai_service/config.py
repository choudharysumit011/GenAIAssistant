"""
Centralized configuration management using Pydantic Settings.
All config is loaded from environment variables with sensible defaults.
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional
import yaml
from pathlib import Path


class Settings(BaseSettings):
    """Application-wide configuration. Loaded from env vars / .env file."""

    # --- LLM Strategy ---
    llm_strategy: str = Field(
        "round_robin",
        description="Load balancing strategy: 'round_robin', 'gemini_only', 'openai_only', 'huggingface_only'"
    )
    llm_temperature: float = Field(0.3, description="LLM temperature (0=deterministic, 0.3=balanced)")

    # --- Google Gemini ---
    google_api_key: str = Field(..., description="Google AI API key")
    gemini_primary_model: str = Field("gemini-2.0-flash-lite", description="Primary Gemini model")
    gemini_fallback_models: str = Field(
        "gemini-2.0-flash,gemini-2.5-flash-lite,gemini-2.5-flash,gemini-2.5-pro",
        description="Comma-separated Gemini fallback models"
    )
    embedding_model: str = Field("gemini-embedding-001", description="Embedding model")

    # --- OpenAI ---
    openai_api_key: str = Field("", description="OpenAI API key (leave empty to disable)")
    openai_primary_model: str = Field("gpt-4o-mini", description="Primary OpenAI model")
    openai_fallback_models: str = Field(
        "gpt-4o,gpt-3.5-turbo",
        description="Comma-separated OpenAI fallback models"
    )

    # --- Hugging Face ---
    huggingface_api_key: str = Field("", description="Hugging Face API key (optional)")
    huggingface_model: str = Field(
        "zai-org/GLM-5", 
        description="Primary Hugging Face model"
    )
    huggingface_fallback_models: str = Field(
        "meta-llama/Llama-3.1-8B-Instruct,mistralai/Mistral-7B-Instruct-v0.3",
        description="Comma-separated Hugging Face fallback models"
    )

    # --- OpenRouter ---
    openrouter_api_key: str = Field("", description="OpenRouter API key (optional)")
    openrouter_model: str = Field("openai/gpt-3.5-turbo", description="OpenRouter model")
    openrouter_site_url: str = Field("http://localhost:3000", description="Your site URL for OpenRouter ranking")
    openrouter_site_name: str = Field("Onboarding Assistant", description="Your site name for OpenRouter ranking")
    openrouter_embedding_model: str = Field("openai/text-embedding-3-small", description="OpenRouter embedding model")

    # --- Voyage AI ---
    voyage_api_key: str = Field("", description="Voyage AI API key (optional)")
    voyage_embedding_model: str = Field("voyage-4-large", description="Voyage embedding model")
    voyage_rerank_model: str = Field("rerank-2.5", description="Voyage rerank model")

    # --- Service ---
    host: str = Field("0.0.0.0", description="Service host")
    port: int = Field(8000, description="Service port")
    log_level: str = Field("INFO", description="Logging level")
    debug: bool = Field(False, description="Debug mode")

    # --- Storage Paths ---
    document_storage_path: str = Field("data/documents", description="Document storage directory")
    faiss_index_path: str = Field("data/faiss_index", description="FAISS index directory")

    # --- Guardrails ---
    max_query_length: int = Field(2000, description="Maximum query character length")
    min_query_length: int = Field(2, description="Minimum query character length")
    confidence_threshold: float = Field(0.4, description="Minimum similarity for 'found' answers")

    # --- Cache ---
    cache_max_size: int = Field(1000, description="Max cache entries")
    cache_ttl_seconds: int = Field(3600, description="Cache TTL in seconds")

    # --- File Upload ---
    max_attachment_size: int = Field(10_485_760, description="Max file size (bytes)")
    allowed_file_types: str = Field(".pdf,.txt,.md,.docx", description="Allowed upload extensions")

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


class RAGConfig:
    """RAG tuning parameters loaded from rag_config.yaml."""

    def __init__(self, config_path: Optional[str] = None):
        self._config_path = config_path or str(
            Path(__file__).parent / "rag_config.yaml"
        )
        self._config = self._load()

    def _load(self) -> dict:
        path = Path(self._config_path)
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                return yaml.safe_load(f) or {}
        return {}

    def reload(self) -> None:
        """Hot-reload config from disk."""
        self._config = self._load()

    # --- Retrieval ---
    @property
    def top_k(self) -> int:
        return self._config.get("retrieval", {}).get("top_k", 3)

    @property
    def similarity_threshold(self) -> float:
        return self._config.get("retrieval", {}).get("similarity_threshold", 0.3)

    @property
    def rerank_enabled(self) -> bool:
        return self._config.get("retrieval", {}).get("rerank_enabled", False)

    @property
    def embedding_provider(self) -> str:
        """One of 'gemini', 'voyage'"""
        return self._config.get("retrieval", {}).get("embedding_provider", "gemini")

    @property
    def rerank_model(self) -> str:
        return self._config.get("retrieval", {}).get("rerank_model", "rerank-2")

    # --- Chunking ---
    @property
    def chunk_size(self) -> int:
        return self._config.get("chunking", {}).get("default", {}).get("chunk_size", 1000)

    @property
    def chunk_overlap(self) -> int:
        return self._config.get("chunking", {}).get("default", {}).get("chunk_overlap", 200)

    def chunk_config_for(self, doc_type: str) -> dict:
        """Get chunk config for a specific document type (pdf, md, txt, docx)."""
        defaults = {
            "chunk_size": self.chunk_size,
            "chunk_overlap": self.chunk_overlap,
        }
        overrides = self._config.get("chunking", {}).get(doc_type, {})
        return {**defaults, **overrides}

    # --- Context Window ---
    @property
    def context_window_max_tokens(self) -> int:
        return self._config.get("context", {}).get("max_tokens", 4000)

    @property
    def max_response_tokens(self) -> int:
        return self._config.get("context", {}).get("max_response_tokens", 1024)

    # --- Prompt Templates ---
    @property
    def system_prompt(self) -> str:
        default = (
            "You are an onboarding assistant. Answer questions ONLY based on the "
            "provided context from company documentation. If the answer is not in "
            "the context, say so clearly. Be concise and helpful."
        )
        return self._config.get("prompts", {}).get("system", default)

    @property
    def user_prompt_template(self) -> str:
        default = (
            "Context:\n{context}\n\n"
            "Chat History:\n{history}\n\n"
            "Question: {query}\n\n"
            "Answer based ONLY on the context above:"
        )
        return self._config.get("prompts", {}).get("user_template", default)

    @property
    def general_greeting(self) -> str:
        """Canned response for general/meta queries that bypass RAG."""
        default = (
            "Hey there! 👋 I'm your onboarding assistant.\n\n"
            "I can help you with:\n\n"
            "- **Onboarding steps** — what to do in your first days and weeks\n"
            "- **Troubleshooting** — common issues with tools\n"
            "- **FAQs** — company policies and processes\n\n"
            "Just ask me anything!"
        )
        return self._config.get("prompts", {}).get("general_greeting", default)


# Singleton instances
_settings: Optional[Settings] = None
_rag_config: Optional[RAGConfig] = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def get_rag_config() -> RAGConfig:
    global _rag_config
    if _rag_config is None:
        _rag_config = RAGConfig()
    return _rag_config
