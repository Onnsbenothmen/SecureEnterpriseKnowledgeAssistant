"""Tests for metric helpers and evaluation output contracts."""

from __future__ import annotations

from pathlib import Path

from src.evaluation.benchmark_backends import run_benchmark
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


def test_backend_benchmark_is_isolated(tmp_settings, tmp_path: Path) -> None:
    output = tmp_path / "benchmark.json"
    report = run_benchmark(settings=tmp_settings, backends=["hash"], output_path=output)
    backend = report["backends"]["hash"]
    assert backend["queries"] == 111
    assert backend["embedder"] == "hash:128"
    assert backend["mock_reranker"]["recall_at_10"] >= 0.98
    assert output.exists()
    assert tmp_settings.chroma_dir.exists()
