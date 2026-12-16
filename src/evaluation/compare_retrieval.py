"""Compare dense, sparse (BM25) and hybrid search, with and without reranking.

    python -m src.evaluation.compare_retrieval

Metrics are computed per document (several chunks of one document count once).
A bootstrap 95% confidence interval says whether hybrid really beats dense.
"""

from __future__ import annotations

import json
import math
import random

from src.config import get_settings
from src.mcp_server.service import search_documents


def metrics(doc_ids: list[str], expected: set[str], k: int = 5) -> dict[str, float]:
    ranked = list(dict.fromkeys(doc_ids))
    top = ranked[:k]
    rank = next((i for i, d in enumerate(ranked, 1) if d in expected), 0)
    dcg = sum(1 / math.log2(i + 1) for i, d in enumerate(top, 1) if d in expected)
    ideal = sum(1 / math.log2(i + 1) for i in range(1, min(len(expected), k) + 1))
    return {
        f"recall@{k}": len(expected & set(top)) / len(expected),
        "mrr": 1 / rank if rank else 0.0,
        f"ndcg@{k}": dcg / ideal if ideal else 0.0,
    }


def bootstrap_interval(differences: list[float], seed: int, rounds: int = 10000) -> list[float]:
    rng = random.Random(seed)
    n = len(differences)
    means = sorted(sum(rng.choices(differences, k=n)) / n for _ in range(rounds))
    return [means[int(0.025 * rounds)], means[int(0.975 * rounds)]]


def main():
    settings = get_settings()
    lines = (settings.eval_dir / "qa_dataset.jsonl").read_text(encoding="utf-8").splitlines()
    records = [json.loads(line) for line in lines if line.strip()]
    report = {"questions": len(records), "embedding": settings.embedding_backend,
              "reranker": settings.reranker_backend, "configurations": {}}
    mrr = {}
    for rerank in (False, True):
        for mode in ("dense", "sparse", "hybrid"):
            run = settings.model_copy(update={"search_mode": mode, "reranker_enabled": rerank})
            name = mode + ("+reranker" if rerank else "")
            rows = []
            for r in records:
                response = search_documents(r["question"], r["user_id"], top_k=10, settings=run)
                rows.append(metrics([x.doc_id for x in response.results], set(r["expected_doc_ids"])))
            mrr[name] = [row["mrr"] for row in rows]
            report["configurations"][name] = {k: sum(row[k] for row in rows) / len(rows) for k in rows[0]}
            print(name, {k: round(v, 3) for k, v in report["configurations"][name].items()})
    differences = [h - d for h, d in zip(mrr["hybrid"], mrr["dense"], strict=True)]
    report["mrr_hybrid_minus_dense_ci95"] = bootstrap_interval(differences, settings.random_seed)
    print("95% CI of MRR(hybrid) - MRR(dense):", report["mrr_hybrid_minus_dense_ci95"])
    out = settings.results_dir / "retrieval_comparison.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("Saved", out)


if __name__ == "__main__":
    main()
