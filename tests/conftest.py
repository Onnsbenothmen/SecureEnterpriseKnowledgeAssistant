"""Shared pytest fixtures.

All fixtures use the deterministic hash embedder and the mock LLM so the test
suite runs offline, on CPU, without downloading any model.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from src.config import PROJECT_ROOT, Settings
from src.ingestion.embeddings import HashEmbedder
from src.ingestion.store import build_index

TEST_DIM = 128


@pytest.fixture()
def tmp_settings(tmp_path: Path) -> Settings:
    """Settings pointing at the real generated docs but temporary runtime dirs."""
    return Settings(
        app_env="test",
        data_dir=tmp_path / "data",
        raw_docs_dir=PROJECT_ROOT / "data" / "raw_docs",
        eval_dir=PROJECT_ROOT / "data" / "eval",
        users_json=PROJECT_ROOT / "data" / "users.json",
        roles_policy_json=PROJECT_ROOT / "data" / "roles_policy.json",
        chroma_dir=tmp_path / "chroma",
        users_db_path=tmp_path / "users.sqlite3",
        index_manifest_path=tmp_path / "index_manifest.json",
        models_dir=tmp_path / "models",
        results_dir=tmp_path / "results",
        reranker_finetuned_dir=tmp_path / "models" / "reranker-finetuned",
        document_source="synthetic",
        collection_name="test_knowledge",
        embedding_backend="hash",
        embedding_dim=TEST_DIM,
        chunk_size_tokens=420,
        chunk_overlap_tokens=60,
        reranker_backend="mock",
        reranker_enabled=True,
        llm_provider="mock",
        judge_provider="mock",
        default_top_k=5,
        answer_min_score=0.19,
    )


@pytest.fixture()
def hash_embedder() -> HashEmbedder:
    """Deterministic hash embedder used by retrieval tests."""
    return HashEmbedder(dim=TEST_DIM)


@pytest.fixture()
def indexed_settings(tmp_settings: Settings, hash_embedder: HashEmbedder) -> Settings:
    """Settings whose Chroma collection has been populated."""
    tmp_settings.ensure_directories()
    build_index(tmp_settings, embedder=hash_embedder, rebuild=True)
    return tmp_settings
