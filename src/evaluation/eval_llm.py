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
from src.evaluation import judge as judging
from src.ingestion.embeddings import get_embedder
from src.agent.llm import create_judge


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=50)
    args = parser.parse_args()

    settings = get_settings()
    lines = (settings.eval_dir / "qa_dataset.jsonl").read_text(encoding="utf-8").splitlines()
    records = [json.loads(line) for line in lines if line.strip()]
    records = random.Random(settings.random_seed).sample(records, min(args.limit, len(records)))

    judge = create_judge(settings)
    # Answer relevancy needs semantic embeddings; hash vectors are meaningless here.
    try:
        embedder = get_embedder(
            settings.model_copy(update={"embedding_backend": "sentence-transformers"})
        )
        embedder.embed_query("test")
    except Exception as exc:  # optional ML dependencies or model missing
        embedder = None
        print("Answer relevancy skipped:", exc)

    out = settings.results_dir / "llm_evaluation.json"
    cases = []
    for i, record in enumerate(records, 1):
        start = time.perf_counter()
        result = run_agent(record["user_id"], record["question"], settings=settings)
        seconds = time.perf_counter() - start
        keywords = [k.lower() for k in record.get("answer_keywords", [])]
        answer = result.answer.lower()
        cited = {c.doc_id for c in result.citations}
        refused = result.refused or answer.startswith("aucun document accessible")
        cases.append({
            "id": record["id"],
            "answer": result.answer,
            "refused": refused,
            "error": result.error,
            "keyword_score": sum(k in answer for k in keywords) / len(keywords) if keywords else 0.0,
            "correct_document_cited": bool(cited & set(record["expected_doc_ids"])),
            "seconds": seconds,
        })
        case = cases[-1]
        case.update(question=record["question"], faithfulness=None, correctness=None,
                    answer_relevancy=None)
        if judge and not refused and not result.error:
            context = "\n\n".join(item.text for item in result.retrieved)
            try:
                case["faithfulness"] = judging.faithfulness(judge, result.answer, context)
                case["correctness"] = judging.correctness(
                    judge, record["question"], result.answer, record["reference_answer"])
                if embedder:
                    case["answer_relevancy"] = judging.answer_relevancy(
                        judge, embedder, record["question"], result.answer)
            except Exception as exc:  # the judge is an external service
                print("Judge error:", exc)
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
            "judge": settings.judge_model or settings.llm_model if judge else None,
        }
        for name in ("faithfulness", "correctness", "answer_relevancy"):
            values = [c[name] for c in cases if c[name] is not None]
            summary[name] = sum(values) / len(values) if values else None
            summary[name + "_scored"] = len(values)
        out.write_text(
            json.dumps({"summary": summary, "cases": cases}, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        print(f"{i}/{len(records)} {record['id']} {seconds:.1f}s")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
