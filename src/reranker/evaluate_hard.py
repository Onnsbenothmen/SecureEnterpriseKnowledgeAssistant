"""Compare the base and fine-tuned rerankers on paraphrased questions.

The questions in data/eval/hard_questions.jsonl target only test documents
(never seen during fine-tuning) and avoid the documents' own wording.

    python -m src.reranker.evaluate_hard
"""

from __future__ import annotations

import json

from src.config import get_settings
from src.reranker.compare_finetuning import (
    BASE_MODEL,
    build_candidates,
    evaluate,
    load_records,
    split_by_document,
)


def main():
    from sentence_transformers import CrossEncoder

    settings = get_settings()
    records = load_records(settings.eval_dir / "rerank_pairs.jsonl")
    _, test = split_by_document(records, 0.3, settings.random_seed)
    by_doc = {r["positive"]["doc_id"]: r for r in test}
    hard = load_records(settings.eval_dir / "hard_questions.jsonl")
    unknown = {q["doc_id"] for q in hard} - set(by_doc)
    if unknown:
        raise SystemExit(f"Not test documents: {sorted(unknown)}")
    queries = [{**by_doc[q["doc_id"]], "query": q["query"]} for q in hard]
    cases = build_candidates(queries, records, 20, settings.random_seed)

    report = {"questions": len(cases), "candidates_per_question": 21}
    for name, path in (("baseline", BASE_MODEL), ("fine_tuned", str(settings.reranker_finetuned_dir))):
        model = CrossEncoder(path, max_length=256, device="cpu")
        report[name] = evaluate(model, cases)
        print(name, report[name])
    out = settings.results_dir / "finetuning_hard.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("Saved", out)


if __name__ == "__main__":
    main()
