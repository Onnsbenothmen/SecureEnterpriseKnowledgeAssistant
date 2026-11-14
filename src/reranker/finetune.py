"""Fine-tune a small CrossEncoder on ``rerank_pairs.jsonl``."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.config import get_settings


def train(
    pairs_path: Path,
    output_dir: Path,
    base_model: str,
    epochs: int = 1,
    batch_size: int = 8,
) -> None:
    """Train and save a CrossEncoder; requires the optional ML dependencies."""
    from sentence_transformers import CrossEncoder, InputExample
    from torch.utils.data import DataLoader

    examples: list[InputExample] = []
    for line in pairs_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        positive = record["positive"]["text"]
        examples.append(InputExample(texts=[record["query"], positive], label=1.0))
        for negative in record.get("hard_negatives", []):
            examples.append(InputExample(texts=[record["query"], negative["text"]], label=0.0))
    if not examples:
        raise ValueError(f"No training examples found in {pairs_path}")
    model = CrossEncoder(base_model, num_labels=1)
    loader = DataLoader(examples, shuffle=True, batch_size=batch_size)
    model.fit(train_dataloader=loader, epochs=epochs, output_path=str(output_dir))
    print(f"Saved fine-tuned reranker to {output_dir}")


def main() -> None:
    """CLI entry point for optional fine-tuning."""
    settings = get_settings()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", type=Path, default=settings.eval_dir / "rerank_pairs.jsonl")
    parser.add_argument("--output", type=Path, default=settings.reranker_finetuned_dir)
    parser.add_argument("--model", default=settings.reranker_model)
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--batch-size", type=int, default=settings.reranker_batch_size)
    args = parser.parse_args()
    train(args.pairs, args.output, args.model, args.epochs, args.batch_size)


if __name__ == "__main__":
    main()
