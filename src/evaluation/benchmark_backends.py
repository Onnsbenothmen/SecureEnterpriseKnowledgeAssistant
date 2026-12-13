"""Compare retrieval backends on the committed evaluation set.

The benchmark builds a throw-away Chroma index for every embedding backend,
runs the same 111 questions with and without the mock reranker, and stores
latency, memory and ranking metrics under ``results/``.

Usage:
    python -m src.evaluation.benchmark_backends
    python -m src.evaluation.benchmark_backends --backends hash
"""

from __future__ import annotations

import argparse
import gc
import json
import tempfile
import time
import tracemalloc
from pathlib import Path
from typing import Any

from src.config import Settings, get_settings
from src.evaluation.run_eval import _records, _retrieval_metrics
from src.ingestion.embeddings import Embedder, get_embedder
from src.ingestion.store import build_index


def _benchmark_settings(base: Settings, backend: str, root: Path) -> Settings:
    """Return isolated settings for one backend."""
    backend_dir = root / backend.replace("/", "-")
    benchmark_settings = base.model_copy(
        update={
            "embedding_backend": backend,
            "reranker_backend": "mock",
            "reranker_enabled": True,
            "chroma_dir": backend_dir / "chroma",
            "index_manifest_path": backend_dir / "index_manifest.json",
            "users_db_path": backend_dir / "users.sqlite3",
        }
    )
    benchmark_settings.ensure_directories()
    return benchmark_settings


def _measure_build(
    settings: Settings, embedder: Embedder
) -> tuple[dict[str, Any], float, float]:
    """Build the index and return manifest, elapsed seconds and peak Python allocation."""
    gc.collect()
    tracemalloc.start()
    started = time.perf_counter()
    manifest = build_index(settings, embedder=embedder, rebuild=True)
    elapsed = time.perf_counter() - started
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return manifest, elapsed, peak / (1024 * 1024)


def _benchmark_backend(
    base: Settings,
    backend: str,
    qa: list[dict[str, Any]],
    root: Path,
) -> dict[str, Any]:
    """Run index build and both retrieval configurations for one backend."""
    settings = _benchmark_settings(base, backend, root)
    embedder = get_embedder(settings, backend=backend)
    manifest, build_seconds, peak_mb = _measure_build(settings, embedder)

    results: dict[str, Any] = {
        "embedder": manifest["embedder"],
        "embedding_dim": manifest["embedding_dim"],
        "chunks": manifest["chunks"],
        "index_build_seconds": round(build_seconds, 2),
        "index_peak_python_mb": round(peak_mb, 2),
        "queries": len(qa),
    }

    for label, rerank in (("without_reranker", False), ("mock_reranker", True)):
        started = time.perf_counter()
        metrics = _retrieval_metrics(qa, settings, rerank=rerank, embedder=embedder)
        elapsed = time.perf_counter() - started
        results[label] = {
            **metrics,
            "mean_query_ms": round((elapsed / len(qa)) * 1000, 2),
        }

    return results


def run_benchmark(
    settings: Settings | None = None,
    backends: list[str] | None = None,
    output_path: Path | None = None,
) -> dict[str, Any]:
    """Run the backend benchmark and persist a JSON report."""
    base = settings or get_settings()
    base.ensure_directories()
    backends = backends or ["hash", "sentence-transformers"]
    output_path = output_path or base.results_dir / "backend_benchmark.json"
    qa = _records(base.eval_dir / "qa_dataset.jsonl")
    report: dict[str, Any] = {
        "dataset": {
            "name": "qa_dataset.jsonl",
            "queries": len(qa),
            "users": len({record["user_id"] for record in qa}),
        },
        "configuration": {
            "reranker_backend": "mock",
            "reranker_enabled": True,
            "llm_provider": "mock",
        },
        "backends": {},
    }

    with tempfile.TemporaryDirectory(
        prefix="seka-benchmark-", ignore_cleanup_errors=True
    ) as temp:
        root = Path(temp)
        for backend in backends:
            try:
                report["backends"][backend] = _benchmark_backend(base, backend, qa, root)
            except Exception as exc:
                report["backends"][backend] = {
                    "error": f"{type(exc).__name__}: {exc}",
                }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return report


def _plot(report: dict[str, Any], path: Path) -> None:
    """Persist a compact comparison plot when matplotlib is available."""
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return

    usable = {
        name: data
        for name, data in report["backends"].items()
        if "without_reranker" in data
    }
    if not usable:
        return
    labels = ["Recall@10", "MRR@10", "nDCG@10"]
    keys = ["recall_at_10", "mrr_at_10", "ndcg_at_10"]
    positions = range(len(labels))
    width = 0.8 / len(usable)
    plt.figure(figsize=(8, 4.5))
    for index, (name, data) in enumerate(usable.items()):
        values = [data["mock_reranker"][key] for key in keys]
        offset = (index - (len(usable) - 1) / 2) * width
        plt.bar([position + offset for position in positions], values, width=width, label=name)
    plt.xticks(list(positions), labels)
    plt.ylim(0, 1)
    plt.ylabel("Score")
    plt.legend()
    plt.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(path, dpi=140)
    plt.close()


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--backends",
        default="hash,sentence-transformers",
        help="Comma-separated embedding backends (default: hash,sentence-transformers).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Destination JSON file (default: results/backend_benchmark.json).",
    )
    args = parser.parse_args()
    settings = get_settings()
    backends = [backend.strip() for backend in args.backends.split(",") if backend.strip()]
    report = run_benchmark(settings=settings, backends=backends, output_path=args.output)
    output = args.output or settings.results_dir / "backend_benchmark.json"
    _plot(report, output.with_suffix(".png"))
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
