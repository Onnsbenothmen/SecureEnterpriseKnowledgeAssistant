"""Tests for loading, chunking, indexing and baseline retrieval."""

from __future__ import annotations

from src.agent.basic_rag import basic_answer
from src.ingestion.chunking import chunk_document, chunk_documents
from src.ingestion.embeddings import HashEmbedder, clear_embedder_cache, get_embedder
from src.ingestion.load import load_documents, parse_document
from src.ingestion.store import (
    VectorStore,
    build_index,
    load_index_manifest,
    validate_embedder_matches_index,
)


def test_load_documents(tmp_settings) -> None:
    documents = load_documents(tmp_settings.raw_docs_dir)
    assert len(documents) == 56
    assert len({document.doc_id for document in documents}) == 48
    current = [document for document in documents if document.status == "current"]
    assert len(current) == 48


def test_parse_frontmatter_rejects_missing_fields() -> None:
    try:
        parse_document("---\ndoc_id: x\n---\nbody")
    except ValueError as exc:
        assert "missing metadata fields" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("parse_document should have raised")


def test_chunking_respects_budget_and_metadata(tmp_settings) -> None:
    documents = load_documents(tmp_settings.raw_docs_dir)
    chunks = chunk_documents(documents, chunk_size_tokens=420, overlap_tokens=60)
    assert chunks
    assert len({chunk.chunk_id for chunk in chunks}) == len(chunks)
    for chunk in chunks:
        assert chunk.token_estimate <= 700  # a long sentence may overshoot the target
        assert chunk.section
        assert chunk.metadata["doc_id"] == chunk.doc_id
        assert chunk.metadata["status"] in {"current", "superseded"}
        roles = chunk.metadata["allowed_roles"].split(",")
        for role in ("employe", "manager", "rh", "finance", "it", "admin"):
            assert chunk.metadata[f"acl_{role}"] == (role in roles)


def test_chunking_produces_overlap_for_long_text() -> None:
    long_text = "\n\n".join(
        ["## Section"] + [f"Phrase numéro {i} avec des informations utiles." for i in range(120)]
    )
    text = (
        "---\n"
        "doc_id: test-doc\n"
        "title: Test\n"
        "department: policy\n"
        "confidentiality: public\n"
        "allowed_roles: [employe]\n"
        "version: '1.0'\n"
        "status: current\n"
        "date: '2026-01-01'\n"
        "owner: Test\n"
        "---\n"
        f"# Test\n\n{long_text}\n"
    )
    document = parse_document(text)
    chunks = chunk_document(document, chunk_size_tokens=300, overlap_tokens=60)
    assert len(chunks) >= 2
    assert chunks[0].chunk_id != chunks[1].chunk_id


def test_build_index_and_manifest(indexed_settings, hash_embedder) -> None:
    manifest = load_index_manifest(indexed_settings)
    assert manifest["chunks"] >= 48
    assert manifest["embedder"] == hash_embedder.name
    store = VectorStore(indexed_settings)
    assert store.count() == manifest["chunks"]
    validate_embedder_matches_index(indexed_settings, hash_embedder)


def test_embedder_mismatch_is_rejected(indexed_settings) -> None:
    other = HashEmbedder(dim=64)
    try:
        validate_embedder_matches_index(indexed_settings, other)
    except RuntimeError as exc:
        assert "mismatch" in str(exc).lower()
    else:  # pragma: no cover
        raise AssertionError("Expected RuntimeError for mismatched embedder")


def test_vector_search_finds_current_vpn_doc(indexed_settings, hash_embedder) -> None:
    store = VectorStore(indexed_settings)
    hits = store.query(
        hash_embedder.embed_query("Quel client VPN utiliser WireGuard ?"),
        top_k=5,
        where={"status": "current"},
    )
    assert hits
    assert any(hit.doc_id == "it-vpn" for hit in hits)
    assert all(hit.metadata["status"] == "current" for hit in hits)


def test_basic_rag_answer_contains_citation(indexed_settings, hash_embedder) -> None:
    result = basic_answer(
        "Quel client VPN faut-il utiliser ?",
        settings=indexed_settings,
        embedder=hash_embedder,
    )
    assert not result.refused
    assert "WireGuard" in result.answer
    assert "[it-vpn |" in result.answer


def test_hash_embedder_is_deterministic() -> None:
    embedder = HashEmbedder(dim=32)
    first = embedder.embed_query("politique de congés")
    second = embedder.embed_query("politique de congés")
    assert first == second
    assert abs(sum(value * value for value in first) - 1.0) < 1e-6


def test_get_embedder_honours_explicit_backend(tmp_settings) -> None:
    clear_embedder_cache()
    embedder = get_embedder(tmp_settings, backend="hash")
    assert isinstance(embedder, HashEmbedder)
    assert embedder.dim == tmp_settings.embedding_dim
