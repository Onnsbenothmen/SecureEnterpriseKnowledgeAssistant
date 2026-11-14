"""Offline tests for reranker selection and training-pair generation."""

from __future__ import annotations

import json

from src.ingestion.store import SearchHit
from src.reranker.base import MockReranker, NoOpReranker
from src.reranker.generate_pairs import build_pairs


def _hit(doc_id: str, text: str, score: float) -> SearchHit:
    return SearchHit(
        chunk_id=f"{doc_id}-0",
        doc_id=doc_id,
        title=doc_id,
        version="1.0",
        section="Document",
        text=text,
        score=score,
        distance=1.0 - score,
        metadata={"doc_id": doc_id},
    )


def test_mock_reranker_orders_lexical_match() -> None:
    hits = [_hit("weak", "Le télétravail est encadré.", 0.9), _hit("strong", "VPN WireGuard obligatoire.", 0.1)]
    ranked = MockReranker().rerank("Quel client VPN utiliser ?", hits)
    assert ranked[0][0].doc_id == "strong"
    assert ranked[0][1] is not None


def test_noop_reranker_preserves_order() -> None:
    hits = [_hit("first", "a", 0.1), _hit("second", "b", 0.9)]
    assert [hit.doc_id for hit, _ in NoOpReranker().rerank("x", hits)] == ["first", "second"]


def test_pair_generation_is_reproducible(tmp_settings, monkeypatch) -> None:
    monkeypatch.setattr("src.reranker.generate_pairs.get_settings", lambda: tmp_settings)
    first = build_pairs(seed=7, negatives_per_query=2)
    second = build_pairs(seed=7, negatives_per_query=2)
    assert first == second
    assert len(first) >= 100
    assert all(pair["positive"]["doc_id"] not in {n["doc_id"] for n in pair["hard_negatives"]} for pair in first)
