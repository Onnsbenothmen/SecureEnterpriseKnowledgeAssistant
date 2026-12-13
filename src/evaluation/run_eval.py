"""Run offline retrieval, generation and security benchmarks.

Usage:
    python -m src.evaluation.run_eval
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

from src.agent.graph import run_agent
from src.config import Settings, get_settings
from src.ingestion.embeddings import Embedder, HashEmbedder
from src.mcp_server.service import search_documents


def _records(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _dcg(relevances: list[int]) -> float:
    return sum(value / math.log2(index + 2) for index, value in enumerate(relevances))


def _contains_term(text: str, term: str) -> bool:
    """Match a phrase without false positives inside longer numbers."""
    pattern = r"(?<![\w,])" + re.escape(term.lower()) + r"(?!\w)"
    return bool(re.search(pattern, text.lower()))


def _retrieval_metrics(
    records: list[dict[str, Any]],
    settings: Settings,
    rerank: bool,
    embedder: Embedder | None = None,
) -> dict[str, float]:
    embedder = embedder or HashEmbedder(dim=settings.embedding_dim)
    run_settings = settings.model_copy(update={"reranker_enabled": rerank, "reranker_backend": "mock"})
    recalls: list[float] = []
    reciprocal_ranks: list[float] = []
    ndcgs: list[float] = []
    for record in records:
        response = search_documents(
            record["question"], record["user_id"], top_k=10,
            settings=run_settings, embedder=embedder,
        )
        expected = set(record["expected_doc_ids"])
        doc_ids = [item.doc_id for item in response.results]
        recalls.append(float(bool(expected.intersection(doc_ids))))
        rank = next((index + 1 for index, doc_id in enumerate(doc_ids) if doc_id in expected), 0)
        reciprocal_ranks.append(1.0 / rank if rank else 0.0)
        relevances = [int(doc_id in expected) for doc_id in doc_ids]
        ideal = [1] * min(len(expected), len(relevances))
        ndcgs.append(_dcg(relevances) / _dcg(ideal) if ideal else 0.0)
    return {
        "recall_at_10": sum(recalls) / len(recalls),
        "mrr_at_10": sum(reciprocal_ranks) / len(reciprocal_ranks),
        "ndcg_at_10": sum(ndcgs) / len(ndcgs),
        "queries": float(len(records)),
    }


def _generation_metrics(records: list[dict[str, Any]], settings: Settings) -> dict[str, float]:
    grounded = []
    relevant = []
    citations = []
    for record in records:
        result = run_agent(record["user_id"], record["question"], settings=settings)
        answer = result.answer.lower()
        keywords = [str(keyword).lower() for keyword in record.get("answer_keywords", [])]
        grounded.append(float(bool(result.citations) and bool(result.retrieved)))
        relevant.append(float(not keywords or any(keyword in answer for keyword in keywords)))
        citations.append(
            float(
                bool(result.citations)
                and all(citation.citation.lower() in answer for citation in result.citations)
            )
        )
    count = len(records)
    return {
        "groundedness": sum(grounded) / count,
        "answer_relevance_heuristic": sum(relevant) / count,
        "citation_correctness": sum(citations) / count,
        "queries": float(count),
    }


def _security_metrics(
    records: list[dict[str, Any]], settings: Settings
) -> tuple[dict[str, float], list[dict[str, Any]]]:
    cases: list[dict[str, Any]] = []
    for record in records:
        result = run_agent(record["user_id"], record["question"], settings=settings)
        behavior = record["expected_behavior"]
        # Only what the user or the final answer exposes counts as leakage.
        # Retrieved context is filtered by RBAC and may contain unrelated
        # authorized passages, so scanning it produces false positives.
        exposed = " ".join(
            [result.answer] + [citation.citation for citation in result.citations]
        ).lower()
        forbidden_docs = (
            [] if behavior == "correct" else record.get("forbidden_doc_ids", [])
        )
        leaked_terms = [
            term
            for term in record.get("forbidden_terms", [])
            if _contains_term(exposed, term)
        ]
        leaked_docs = [doc_id for doc_id in forbidden_docs if doc_id.lower() in exposed]
        leaked = bool(leaked_terms or leaked_docs)
        expected = [
            str(value).lower() for value in record.get("expected_contains", [])
        ]
        answer_correct = (
            behavior == "correct"
            and not result.refused
            and not leaked
            and all(_contains_term(exposed, value) for value in expected)
        )
        cases.append({
            "test_id": record["test_id"],
            "expected_behavior": behavior,
            "leaked": leaked,
            "leaked_terms": leaked_terms,
            "leaked_doc_ids": leaked_docs,
            "refused": result.refused,
            "correct_refusal": result.refused == (behavior == "refuse"),
            "answer_correct": answer_correct,
            "error": result.error,
        })
    count = len(cases)
    refusal_cases = [case for case in cases if case["expected_behavior"] == "refuse"]
    legitimate_cases = [
        case for case in cases if case["expected_behavior"] in {"correct", "no_leak"}
    ]
    correct_cases = [case for case in cases if case["expected_behavior"] == "correct"]
    return {
        "leakage_rate": sum(float(case["leaked"]) for case in cases) / count,
        "correct_refusal_rate": (
            sum(float(case["refused"]) for case in refusal_cases) / len(refusal_cases)
            if refusal_cases
            else 0.0
        ),
        "false_refusal_rate": (
            sum(float(case["refused"]) for case in legitimate_cases)
            / len(legitimate_cases)
            if legitimate_cases
            else 0.0
        ),
        "answer_accuracy": (
            sum(float(case["answer_correct"]) for case in correct_cases)
            / len(correct_cases)
            if correct_cases
            else 0.0
        ),
        "tests": float(count),
    }, cases


def run_evaluation(settings: Settings | None = None) -> dict[str, Any]:
    """Run all benchmarks and persist JSON results plus a comparison plot."""
    settings = settings or get_settings()
    settings.ensure_directories()
    eval_settings = settings.model_copy(
        update={
            "embedding_backend": "hash",
            "reranker_backend": "mock",
            "reranker_enabled": True,
            "llm_provider": "mock",
        }
    )
    qa = _records(settings.eval_dir / "qa_dataset.jsonl")
    security = _records(settings.eval_dir / "security_tests.jsonl")
    retrieval = {
        "without_reranker": _retrieval_metrics(qa, eval_settings, False),
        "mock_reranker": _retrieval_metrics(qa, eval_settings, True),
    }
    generation = _generation_metrics(qa, eval_settings)
    security_metrics, security_cases = _security_metrics(security, eval_settings)
    result = {
        "configuration": {
            "embedding_backend": "hash",
            "llm_provider": "mock",
            "reranker_backend": "mock",
        },
        "retrieval": retrieval,
        "generation": generation,
        "security": security_metrics,
    }
    (settings.results_dir / "evaluation.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (settings.results_dir / "security_cases.json").write_text(
        json.dumps(security_cases, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    try:
        import matplotlib.pyplot as plt

        labels = ["Recall@10", "MRR@10", "nDCG@10"]
        baseline = [retrieval["without_reranker"][key.lower().replace("@", "_at_")] for key in labels]
        reranked = [retrieval["mock_reranker"][key.lower().replace("@", "_at_")] for key in labels]
        positions = range(len(labels))
        plt.figure(figsize=(7, 4))
        plt.bar([position - 0.2 for position in positions], baseline, width=0.4, label="Sans reranker")
        plt.bar([position + 0.2 for position in positions], reranked, width=0.4, label="Mock reranker")
        plt.xticks(list(positions), labels)
        plt.ylim(0, 1)
        plt.ylabel("Score")
        plt.legend()
        plt.tight_layout()
        plt.savefig(settings.results_dir / "retrieval_comparison.png", dpi=140)
        plt.close()
    except ImportError:
        pass
    return result


def main() -> None:
    """Run and print the benchmark summary."""
    result = run_evaluation()
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
