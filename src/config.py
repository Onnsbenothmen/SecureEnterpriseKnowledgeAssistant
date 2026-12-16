"""Central configuration for the Secure Enterprise Knowledge Assistant.

All runtime settings are read from environment variables (optionally loaded
from a ``.env`` file at the project root).  Nothing in this project hardcodes
secrets: API keys and model endpoints are configuration only.

The module exposes:
    * :class:`Settings` -- a typed settings object.
    * :func:`get_settings` -- cached accessor used across the code base.
    * :func:`reset_settings` -- clears the cache (useful in tests).
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT: Path = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    """Application settings loaded from environment variables / ``.env``.

    Attributes are grouped by concern (paths, embeddings, reranker, LLM,
    retrieval, MCP and evaluation).  Relative paths are resolved against the
    project root so the project works from any current working directory.
    """

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ------------------------------------------------------------------ app
    app_name: str = "Secure Enterprise Knowledge Assistant"
    app_env: Literal["dev", "test", "prod"] = "dev"
    log_level: str = "INFO"

    # ---------------------------------------------------------------- paths
    data_dir: Path = Field(default=PROJECT_ROOT / "data")
    raw_docs_dir: Path = Field(default=PROJECT_ROOT / "data" / "raw_docs")
    real_docs_dir: Path = Field(default=PROJECT_ROOT / "data")
    metadata_json: Path = Field(default=PROJECT_ROOT / "data" / "metadata.json")
    eval_dir: Path = Field(default=PROJECT_ROOT / "data" / "eval")
    chroma_dir: Path = Field(default=PROJECT_ROOT / "chroma_db")
    users_json: Path = Field(default=PROJECT_ROOT / "data" / "users.json")
    roles_policy_json: Path = Field(default=PROJECT_ROOT / "data" / "roles_policy.json")
    users_db_path: Path = Field(default=PROJECT_ROOT / "data" / "users.sqlite3")
    index_manifest_path: Path = Field(default=PROJECT_ROOT / "data" / "index_manifest.json")
    models_dir: Path = Field(default=PROJECT_ROOT / "models")
    results_dir: Path = Field(default=PROJECT_ROOT / "results")

    # ------------------------------------------------------------ embeddings
    # Hash embeddings keep the committed index usable offline; real multilingual
    # embeddings remain opt-in through EMBEDDING_BACKEND.
    embedding_backend: Literal["auto", "hash", "sentence-transformers"] = "hash"
    embedding_model: str = "intfloat/multilingual-e5-small"
    embedding_device: str = "cpu"
    embedding_dim: int = 384
    # E5 models expect asymmetric prefixes.
    embedding_query_prefix: str = "query: "
    embedding_passage_prefix: str = "passage: "
    embedding_batch_size: int = 32

    # -------------------------------------------------------------- reranker
    reranker_backend: Literal["auto", "mock", "cross-encoder"] = "mock"
    reranker_enabled: bool = True
    reranker_model: str = "BAAI/bge-reranker-base"
    reranker_finetuned_dir: Path = Field(default=PROJECT_ROOT / "models" / "reranker-finetuned")
    reranker_device: str = "cpu"
    reranker_batch_size: int = 16

    # ------------------------------------------------------------------- llm
    llm_provider: Literal["mock", "ollama", "openai"] = "mock"
    llm_model: str = "llama3.1:8b"
    llm_temperature: float = 0.0
    llm_max_tokens: int = 1024
    llm_timeout_seconds: int = 120
    ollama_base_url: str = "http://localhost:11434"
    openai_base_url: str = "https://api.openai.com/v1"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    judge_provider: Literal["mock", "ollama", "openai"] = "mock"
    judge_model: str = ""

    # ------------------------------------------------------------- retrieval
    # The short French corpus is the default for demos; public PDFs remain
    # available by setting DOCUMENT_SOURCE=real.
    document_source: Literal["real", "synthetic"] = "synthetic"
    collection_name: str = "knowledge"
    audit_log_enabled: bool = True
    chunk_size_tokens: int = 420
    chunk_overlap_tokens: int = 60
    chunk_size_chars: int = 800
    chunk_overlap_chars: int = 150
    default_top_k: int = 6
    fetch_k: int = 20
    search_mode: Literal["dense", "sparse", "hybrid"] = "hybrid"
    max_top_k: int = 20
    answer_min_score: float = 0.5
    default_status: Literal["current", "superseded", "all"] = "current"

    # ------------------------------------------------------------------- mcp
    mcp_transport: Literal["direct", "stdio"] = "direct"
    mcp_server_command: str = "python -m src.mcp_server.server"
    mcp_timeout_seconds: int = 120

    # ------------------------------------------------------------ evaluation
    eval_llm_judge: bool = False
    random_seed: int = 42

    @model_validator(mode="after")
    def _resolve_paths(self) -> Settings:
        """Make every relative path absolute relative to the project root."""
        for name in (
            "data_dir",
            "raw_docs_dir",
            "real_docs_dir",
            "metadata_json",
            "eval_dir",
            "chroma_dir",
            "users_json",
            "roles_policy_json",
            "users_db_path",
            "index_manifest_path",
            "models_dir",
            "results_dir",
            "reranker_finetuned_dir",
        ):
            value: Path = getattr(self, name)
            if not value.is_absolute():
                setattr(self, name, PROJECT_ROOT / value)
        return self

    def ensure_directories(self) -> None:
        """Create directories required at runtime (idempotent)."""
        for directory in (
            self.data_dir,
            self.real_docs_dir,
            self.chroma_dir,
            self.models_dir,
            self.results_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)
        self.metadata_json.parent.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide cached :class:`Settings` instance."""
    return Settings()


def reset_settings() -> None:
    """Clear the settings cache.  Intended for tests that mutate env vars."""
    get_settings.cache_clear()
