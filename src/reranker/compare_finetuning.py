"""Fine-tune a small reranker and compare it with the baseline on unseen documents.

Documents are split into train and test groups, so no test document (or any of
its questions) is seen during training.

Run from the project root:
    python -m src.reranker.compare_finetuning
"""

from __future__ import annotations

import argparse
import json
import random
import time

from src.config import get_settings

BASE_MODEL = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"


def load_records(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def split_by_document(records, test_ratio, seed):
    doc_ids = sorted({r["positive"]["doc_id"] for r in records})
    random.Random(seed).shuffle(doc_ids)
    test_docs = set(doc_ids[: max(1, int(len(doc_ids) * test_ratio))])
    train = [r for r in records if r["positive"]["doc_id"] not in test_docs]
    test = [r for r in records if r["positive"]["doc_id"] in test_docs]
    return train, test


def build_candidates(test, records, n_negatives, seed):
    """One positive plus hard negatives and random passages from other documents."""
    rng = random.Random(seed)
    pool = {}
    for r in records:
        pool[r["positive"]["text"]] = r["positive"]["doc_id"]
    cases = []
    for r in test:
        positive = r["positive"]
        negatives = [n["text"] for n in r.get("hard_negatives", [])]
        others = [t for t, d in pool.items() if d != positive["doc_id"] and t not in negatives]
        negatives += rng.sample(others, max(0, min(n_negatives - len(negatives), len(others))))
        cases.append((r["query"], positive["text"], negatives))
    return cases


def evaluate(model, cases):
    hit1 = hit3 = mrr = 0.0
    start = time.perf_counter()
    for query, positive, negatives in cases:
        scores = model.predict(
            [(query, text) for text in [positive, *negatives]], show_progress_bar=False
        )
        # Ties count against the positive passage.
        rank = 1 + sum(float(s) >= float(scores[0]) for s in scores[1:])
        hit1 += rank <= 1
        hit3 += rank <= 3
        mrr += 1 / rank
    n = len(cases)
    return {
        "recall_at_1": hit1 / n,
        "recall_at_3": hit3 / n,
        "mrr": mrr / n,
        "seconds_per_query": (time.perf_counter() - start) / n,
    }


def main():
    from sentence_transformers import CrossEncoder, InputExample
    from torch.utils.data import DataLoader

    settings = get_settings()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=BASE_MODEL)
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--negatives", type=int, default=20)
    args = parser.parse_args()

    seed = settings.random_seed
    random.seed(seed)
    records = load_records(settings.eval_dir / "rerank_pairs.jsonl")
    train, test = split_by_document(records, 0.3, seed)
    cases = build_candidates(test, records, args.negatives, seed)
    print(f"Train: {len(train)} questions | Test: {len(test)} questions")

    model = CrossEncoder(args.model, num_labels=1, max_length=256, device="cpu")
    baseline = evaluate(model, cases)
    print("Baseline :", baseline)

    examples = []
    for r in train:
        examples.append(InputExample(texts=[r["query"], r["positive"]["text"]], label=1.0))
        for negative in r.get("hard_negatives", []):
            examples.append(InputExample(texts=[r["query"], negative["text"]], label=0.0))
    loader = DataLoader(examples, shuffle=True, batch_size=args.batch_size)
    model.fit(train_dataloader=loader, epochs=args.epochs, warmup_steps=10)
    model.save_pretrained(str(settings.reranker_finetuned_dir))

    tuned = evaluate(model, cases)
    print("Fine-tuned:", tuned)

    report = {
        "base_model": args.model,
        "epochs": args.epochs,
        "train_questions": len(train),
        "test_questions": len(test),
        "candidates_per_question": args.negatives + 1,
        "seed": seed,
        "baseline": baseline,
        "fine_tuned": tuned,
    }
    out = settings.results_dir / "finetuning_comparison.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("Saved", out)


if __name__ == "__main__":
    main()
