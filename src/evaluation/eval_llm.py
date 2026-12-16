"""Evaluate answers produced by a real LLM on a sample of the QA dataset.

    python -m src.evaluation.eval_llm --limit 50
"""

from __future__ import annotations

import argparse
import json
import random
import time

from src.agent.graph import run_agent
from src.config import get_settings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=50)
    args = parser.parse_args()

    settings = get_settings()
    lines = (settings.eval_dir / "qa_dataset.jsonl").read_text(encoding="utf-8").splitlines()
    records = [json.loads(line) for line in lines if line.strip()]
    records = random.Random(settings.random_seed).sample(records, min(args.limit, len(records)))

    out = settings.results_dir / "llm_evaluation.json"
    cases = []
    for i, record in enumerate(records, 1):
        start = time.perf_counter()
        result = run_agent(record["user_id"], record["question"], settings=settings)
        seconds = time.perf_counter() - start
        keywords = [k.lower() for k in record.get("answer_keywords", [])]
        answer = result.answer.lower()
        cited = {c.doc_id for c in result.citations}
        cases.append({
            "id": record["id"],
            "answer": result.answer,
            "refused": result.refused,
            "error": result.error,
            "keyword_score": sum(k in answer for k in keywords) / len(keywords) if keywords else 0.0,
            "correct_document_cited": bool(cited & set(record["expected_doc_ids"])),
            "seconds": seconds,
        })
        n = len(cases)
        summary = {
            "provider": settings.llm_provider,
            "model": settings.llm_model,
            "reranker": settings.reranker_backend,
            "questions": n,
            "keyword_score": sum(c["keyword_score"] for c in cases) / n,
            "correct_document_cited": sum(c["correct_document_cited"] for c in cases) / n,
            "refusal_rate": sum(c["refused"] for c in cases) / n,
            "llm_errors": sum(c["error"] == "llm_error" for c in cases),
            "mean_seconds": sum(c["seconds"] for c in cases) / n,
        }
        out.write_text(
            json.dumps({"summary": summary, "cases": cases}, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        print(f"{i}/{len(records)} {record['id']} {seconds:.1f}s")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
