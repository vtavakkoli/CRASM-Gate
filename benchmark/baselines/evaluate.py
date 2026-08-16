from __future__ import annotations

import argparse
import json
from pathlib import Path


def _read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def evaluate_exact_mappings(gold_rows: list[dict], prediction_rows: list[dict]) -> dict:
    """Evaluate external matchers against a frozen expert-gold mapping set.

    Gold rows must contain `source_id` and `gold_target_id` (or `target_id`). A
    null/empty gold target denotes a legitimate no-match case. Predictions use
    `source_id` and `target_id`. Multiple predictions for one source are treated
    as separate proposed mappings, as they should be for ontology matchers.
    """

    gold_positive = {
        (str(row["source_id"]), str(row.get("gold_target_id") or row.get("target_id")))
        for row in gold_rows
        if row.get("gold_target_id") or row.get("target_id")
    }
    predicted = {
        (str(row["source_id"]), str(row["target_id"]))
        for row in prediction_rows
        if row.get("source_id") and row.get("target_id")
    }
    tp = len(gold_positive & predicted)
    fp = len(predicted - gold_positive)
    fn = len(gold_positive - predicted)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

    predicted_by_source: dict[str, set[str]] = {}
    for source_id, target_id in predicted:
        predicted_by_source.setdefault(source_id, set()).add(target_id)
    exact_source_hits = 0
    for row in gold_rows:
        source_id = str(row["source_id"])
        gold_target = row.get("gold_target_id") or row.get("target_id")
        choices = predicted_by_source.get(source_id, set())
        if gold_target:
            exact_source_hits += int(str(gold_target) in choices)
        else:
            exact_source_hits += int(not choices)

    return {
        "gold_rows": len(gold_rows),
        "gold_positive_mappings": len(gold_positive),
        "predicted_mappings": len(predicted),
        "true_positive": tp,
        "false_positive": fp,
        "false_negative": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "source_level_hit_rate": exact_source_hits / len(gold_rows) if gold_rows else 0.0,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate AML/LogMap normalized mappings against frozen expert gold.")
    parser.add_argument("--gold", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    metrics = evaluate_exact_mappings(_read_jsonl(args.gold), _read_jsonl(args.predictions))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
