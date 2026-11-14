"""Tests for metric helpers and evaluation output contracts."""

from __future__ import annotations

from src.evaluation.run_eval import _dcg, _retrieval_metrics


def test_dcg_is_discounted() -> None:
    assert _dcg([1, 0, 1]) > _dcg([0, 1, 1])


def test_retrieval_metrics_shape(indexed_settings) -> None:
    records = [{
        "question": "Quel client VPN utiliser ?",
        "user_id": "u001",
        "expected_doc_ids": ["it-vpn"],
    }]
    metrics = _retrieval_metrics(records, indexed_settings, rerank=True)
    assert set(metrics) == {"recall_at_10", "mrr_at_10", "ndcg_at_10", "queries"}
    assert metrics["recall_at_10"] == 1.0
