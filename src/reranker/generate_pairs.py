"""Generate deterministic CrossEncoder training pairs from the QA dataset."""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Any

from src.config import get_settings
from src.data_gen.catalog import ALL_DOCUMENTS, current_version


def _passage(document: dict[str, Any]) -> str:
    version = current_version(document)
    sections = " ".join(
        paragraph
        for section in version["sections"]
        for paragraph in section["paragraphs"]
    )
    return f"{document['title']}\n{version['summary']}\n{sections}"


def build_pairs(seed: int = 42, negatives_per_query: int = 2) -> list[dict[str, Any]]:
    """Build positive and hard-negative passages from answerable questions."""
    settings = get_settings()
    rng = random.Random(seed)
    documents = {document["doc_id"]: _passage(document) for document in ALL_DOCUMENTS}
    records = [
        json.loads(line)
        for line in (settings.eval_dir / "qa_dataset.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    pairs: list[dict[str, Any]] = []
    for record in records:
        expected = [doc_id for doc_id in record["expected_doc_ids"] if doc_id in documents]
        if not expected:
            continue
        positive_id = expected[0]
        candidates = [doc_id for doc_id in documents if doc_id not in expected]
        rng.shuffle(candidates)
        hard_negatives = candidates[:negatives_per_query]
        pairs.append(
            {
                "query": record["question"],
                "positive": {"doc_id": positive_id, "text": documents[positive_id]},
                "hard_negatives": [
                    {"doc_id": doc_id, "text": documents[doc_id]} for doc_id in hard_negatives
                ],
                "user_id": record["user_id"],
                "user_role": record["user_role"],
            }
        )
    return pairs


def main() -> None:
    """Write ``data/eval/rerank_pairs.jsonl``."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--negatives", type=int, default=2)
    args = parser.parse_args()
    settings = get_settings()
    pairs = build_pairs(seed=args.seed or settings.random_seed, negatives_per_query=args.negatives)
    output = settings.eval_dir / "rerank_pairs.jsonl"
    output.write_text(
        "\n".join(json.dumps(pair, ensure_ascii=False) for pair in pairs) + "\n",
        encoding="utf-8",
    )
    print(f"Generated {len(pairs)} reranker pairs: {output}")


if __name__ == "__main__":
    main()
