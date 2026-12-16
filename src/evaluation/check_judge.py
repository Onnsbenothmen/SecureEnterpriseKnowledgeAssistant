"""Check the LLM judge against human labels with Cohen's kappa.

    python -m src.evaluation.check_judge export   # creates results/human_labels.csv
    (fill the "human" column with 1 = correct, 0 = wrong)
    python -m src.evaluation.check_judge score
"""

from __future__ import annotations

import csv
import json
import sys

from src.config import get_settings


def cohen_kappa(human: list[int], judge: list[int]) -> float:
    n = len(human)
    observed = sum(h == j for h, j in zip(human, judge, strict=True)) / n
    p_h, p_j = sum(human) / n, sum(judge) / n
    expected = p_h * p_j + (1 - p_h) * (1 - p_j)
    return 1.0 if expected == 1 else (observed - expected) / (1 - expected)


def main():
    results = get_settings().results_dir
    path = results / "human_labels.csv"
    cases = json.loads((results / "llm_evaluation.json").read_text(encoding="utf-8"))["cases"]
    judged = {c["id"]: c for c in cases if c.get("correctness") is not None}
    if sys.argv[1:] == ["export"]:
        if path.exists():
            raise SystemExit(f"{path} already exists; delete it to export again.")
        with path.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(["id", "question", "answer", "human"])
            for case in list(judged.values())[:40]:
                writer.writerow([case["id"], case["question"], case["answer"], ""])
        print("Fill the 'human' column in", path)
    elif sys.argv[1:] == ["score"]:
        with path.open(encoding="utf-8-sig") as f:
            rows = [r for r in csv.DictReader(f, delimiter=";") if r["human"].strip() in ("0", "1")]
        rows = [r for r in rows if r["id"] in judged]
        if not rows:
            raise SystemExit("No labelled rows found.")
        kappa = cohen_kappa([int(r["human"]) for r in rows],
                            [int(judged[r["id"]]["correctness"]) for r in rows])
        print(f"{len(rows)} answers, Cohen's kappa = {kappa:.2f}")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
