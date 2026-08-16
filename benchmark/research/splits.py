from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Iterable


def _stable_rank(value: str, seed: int) -> str:
    return hashlib.sha256(f"{seed}:{value}".encode("utf-8")).hexdigest()


def grouped_unseen_template_split(
    records: list[dict],
    group_key: str = "template_id",
    holdout_fraction: float = 0.2,
    seed: int = 2026,
) -> tuple[list[dict], list[dict]]:
    """Hold out complete template groups; no template may occur on both sides."""

    if not 0.0 < holdout_fraction < 1.0:
        raise ValueError("holdout_fraction must be between 0 and 1")
    groups = sorted({str(record.get(group_key, "")).strip() for record in records if str(record.get(group_key, "")).strip()})
    if len(groups) < 2:
        raise ValueError(f"at least two non-empty groups are required for {group_key!r}")
    groups.sort(key=lambda value: _stable_rank(value, seed))
    holdout_count = max(1, min(len(groups) - 1, round(len(groups) * holdout_fraction)))
    held_out = set(groups[:holdout_count])
    train = [record for record in records if str(record.get(group_key, "")).strip() not in held_out]
    test = [record for record in records if str(record.get(group_key, "")).strip() in held_out]
    verify_no_group_leakage(train, test, group_key)
    return train, test


def leave_one_standard_out(records: list[dict], standard_key: str = "source_standard") -> dict[str, tuple[list[dict], list[dict]]]:
    standards = sorted({str(record.get(standard_key, "")).strip() for record in records if str(record.get(standard_key, "")).strip()})
    if len(standards) < 2:
        raise ValueError(f"at least two standards are required for {standard_key!r}")
    folds: dict[str, tuple[list[dict], list[dict]]] = {}
    for held_out in standards:
        train = [record for record in records if str(record.get(standard_key, "")).strip() != held_out]
        test = [record for record in records if str(record.get(standard_key, "")).strip() == held_out]
        folds[held_out] = (train, test)
    return folds


def verify_no_group_leakage(train: Iterable[dict], test: Iterable[dict], group_key: str) -> None:
    train_groups = {str(record.get(group_key, "")).strip() for record in train}
    test_groups = {str(record.get(group_key, "")).strip() for record in test}
    overlap = (train_groups & test_groups) - {""}
    if overlap:
        raise AssertionError(f"split leakage detected for {group_key}: {sorted(overlap)}")


def _read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _write_jsonl(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(record, sort_keys=True) for record in records) + ("\n" if records else ""), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Create leakage-resistant unseen-template or leave-one-standard-out evaluation splits.")
    parser.add_argument("--input", type=Path, required=True, help="Input JSONL records.")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mode", choices=("unseen-template", "leave-one-standard-out"), required=True)
    parser.add_argument("--group-key", default="template_id")
    parser.add_argument("--standard-key", default="source_standard")
    parser.add_argument("--holdout-fraction", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()

    records = _read_jsonl(args.input)
    args.output.mkdir(parents=True, exist_ok=True)
    manifest: dict = {
        "mode": args.mode,
        "input": str(args.input),
        "records": len(records),
        "seed": args.seed,
        "note": "For this rule/ranking system, train means configuration/calibration material; held-out records are evaluation-only.",
    }

    if args.mode == "unseen-template":
        train, test = grouped_unseen_template_split(records, args.group_key, args.holdout_fraction, args.seed)
        _write_jsonl(args.output / "train.jsonl", train)
        _write_jsonl(args.output / "test.jsonl", test)
        manifest.update({"group_key": args.group_key, "train": len(train), "test": len(test)})
    else:
        folds = leave_one_standard_out(records, args.standard_key)
        manifest["standard_key"] = args.standard_key
        manifest["folds"] = {}
        for standard, (train, test) in folds.items():
            fold_name = standard.lower().replace(" ", "_").replace("/", "_")
            _write_jsonl(args.output / fold_name / "train.jsonl", train)
            _write_jsonl(args.output / fold_name / "test.jsonl", test)
            manifest["folds"][standard] = {"train": len(train), "test": len(test)}

    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
