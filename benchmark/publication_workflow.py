from __future__ import annotations

import csv
import json
import os
from pathlib import Path

from benchmark.extra_hard import (
    EXTRA_HARD_DEFAULT_COUNT,
    EXTRA_HARD_DIFFICULTY,
    EXTRA_HARD_PROFILES,
    append_extra_hard_cases,
)
from benchmark.full_workflow import (
    _artifact_paths,
    _build_pair_dataset,
    _dataset_root,
    _load_config,
    _measure_robustness,
    _now_run_id,
    _pair_key,
    _pair_supported,
    _resolve_seeds,
    _run_variant,
    _write_error_tables,
)
from benchmark.report import write_report
from benchmark.scenarios import CANONICAL_SCENARIOS
from benchmark.validate_dataset import validate_or_generate


def _read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _dataset_metadata(pair_dir: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for row in _read_jsonl(pair_dir / "dataset.jsonl"):
        sample = Path(str(row.get("source_path") or "")).name
        if sample:
            out[sample] = row
    return out


def _llm_invocation_map(result_dir: Path) -> dict[str, bool]:
    out: dict[str, bool] = {}
    for row in _read_jsonl(result_dir / "predictions" / "llm_trace.jsonl"):
        sample = str(row.get("sample") or "")
        invoked = bool(row.get("llm_prompt") or row.get("llm_output"))
        if sample:
            out[sample] = invoked
    return out


def _sample_result_map(result_dir: Path) -> dict[str, dict]:
    return {
        str(row.get("sample")): row
        for row in _read_jsonl(result_dir / "predictions" / "sample_results.jsonl")
        if str(row.get("sample") or "")
    }


def _summarize_comparisons(records: list[dict]) -> dict:
    total = len(records)
    crasm_correct = sum(1 for row in records if row["crasm_correct"])
    gate_correct = sum(1 for row in records if row["gate_correct"])
    invoked = sum(1 for row in records if row["llm_invoked"])
    rescue_opportunities = sum(1 for row in records if not row["crasm_correct"])
    rescued = sum(1 for row in records if not row["crasm_correct"] and row["gate_correct"])
    harm_opportunities = sum(1 for row in records if row["crasm_correct"])
    harmed = sum(1 for row in records if row["crasm_correct"] and not row["gate_correct"])
    invoked_records = [row for row in records if row["llm_invoked"]]
    not_invoked_records = [row for row in records if not row["llm_invoked"]]

    return {
        "samples": total,
        "crasm_accuracy": crasm_correct / total if total else 0.0,
        "crasm_gate_accuracy": gate_correct / total if total else 0.0,
        "net_correct_gain": gate_correct - crasm_correct,
        "llm_invocations": invoked,
        "llm_invocation_rate": invoked / total if total else 0.0,
        "rescue_opportunities": rescue_opportunities,
        "rescued": rescued,
        "rescue_rate": rescued / rescue_opportunities if rescue_opportunities else 0.0,
        "harm_opportunities": harm_opportunities,
        "harmed": harmed,
        "harm_rate": harmed / harm_opportunities if harm_opportunities else 0.0,
        "gate_accuracy_when_invoked": (
            sum(1 for row in invoked_records if row["gate_correct"]) / len(invoked_records)
            if invoked_records
            else 0.0
        ),
        "gate_accuracy_without_invocation": (
            sum(1 for row in not_invoked_records if row["gate_correct"]) / len(not_invoked_records)
            if not_invoked_records
            else 0.0
        ),
    }


def _selective_assistance_analysis(
    artifacts_dir: Path,
    pairs: list[tuple[str, str]],
    seeds: list[int],
) -> dict:
    records: list[dict] = []
    for source_standard, target_standard in pairs:
        pair_dir = artifacts_dir / "pairs" / _pair_key(source_standard, target_standard)
        metadata = _dataset_metadata(pair_dir)
        for seed in seeds:
            gate_dir = pair_dir / "results" / "full_framework" / f"seed{seed}"
            crasm_dir = pair_dir / "results" / "agentic_interpreter" / f"seed{seed}"
            if not gate_dir.exists() or not crasm_dir.exists():
                continue

            gate_results = _sample_result_map(gate_dir)
            crasm_results = _sample_result_map(crasm_dir)
            llm_invocations = _llm_invocation_map(gate_dir)
            for sample in sorted(set(gate_results) & set(crasm_results)):
                meta = metadata.get(sample, {})
                records.append(
                    {
                        "pair": f"{source_standard}->{target_standard}",
                        "seed": seed,
                        "sample": sample,
                        "difficulty": str(meta.get("difficulty") or gate_results[sample].get("difficulty") or "unknown"),
                        "challenge_profile": str(meta.get("challenge_profile") or "base"),
                        "crasm_correct": bool(crasm_results[sample].get("matched")),
                        "gate_correct": bool(gate_results[sample].get("matched")),
                        "llm_invoked": bool(llm_invocations.get(sample, False)),
                    }
                )

    by_difficulty: dict[str, dict] = {}
    difficulties = sorted({str(row["difficulty"]) for row in records})
    for difficulty in difficulties:
        by_difficulty[difficulty] = _summarize_comparisons(
            [row for row in records if row["difficulty"] == difficulty]
        )

    by_profile: dict[str, dict] = {}
    profiles = sorted({str(row["challenge_profile"]) for row in records if row["challenge_profile"] != "base"})
    for profile in profiles:
        by_profile[profile] = _summarize_comparisons(
            [row for row in records if row["challenge_profile"] == profile]
        )

    extra_hard = [row for row in records if row["difficulty"] == EXTRA_HARD_DIFFICULTY]
    payload = {
        "overall": _summarize_comparisons(records),
        "extra_hard": _summarize_comparisons(extra_hard),
        "by_difficulty": by_difficulty,
        "by_extra_hard_profile": by_profile,
        "definitions": {
            "rescue_rate": "P(CRASM-Gate correct | CRASM incorrect/refused)",
            "harm_rate": "P(CRASM-Gate incorrect | CRASM correct)",
            "llm_invocation_rate": "fraction of CRASM-Gate samples with an actual non-empty LLM prompt/output trace",
            "net_correct_gain": "CRASM-Gate correct count minus CRASM correct count",
        },
    }

    metrics_dir = artifacts_dir / "metrics"
    tables_dir = artifacts_dir / "tables"
    metrics_dir.mkdir(exist_ok=True)
    tables_dir.mkdir(exist_ok=True)
    (metrics_dir / "selective_assistance.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    with (tables_dir / "selective_assistance_profiles.csv").open("w", newline="", encoding="utf-8") as fp:
        fieldnames = [
            "challenge_profile",
            "samples",
            "crasm_accuracy",
            "crasm_gate_accuracy",
            "llm_invocation_rate",
            "rescue_rate",
            "harm_rate",
            "net_correct_gain",
        ]
        writer = csv.DictWriter(fp, fieldnames=fieldnames)
        writer.writeheader()
        for profile, summary in by_profile.items():
            writer.writerow({"challenge_profile": profile, **{k: summary[k] for k in fieldnames if k != "challenge_profile"}})

    with (tables_dir / "selective_assistance_samples.csv").open("w", newline="", encoding="utf-8") as fp:
        fieldnames = [
            "pair",
            "seed",
            "sample",
            "difficulty",
            "challenge_profile",
            "crasm_correct",
            "gate_correct",
            "llm_invoked",
        ]
        writer = csv.DictWriter(fp, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)

    return payload


def _publication_protocol(
    *,
    base_items: int,
    extra_hard_items: int,
    pairs: list[tuple[str, str]],
    variants: list[str],
    seeds: list[int],
) -> dict:
    per_pair = base_items + extra_hard_items
    return {
        "base_items_per_pair": base_items,
        "extra_hard_items_per_pair": extra_hard_items,
        "total_items_per_pair": per_pair,
        "directed_pairs": len(pairs),
        "unique_mapping_cases_per_variant_per_seed": per_pair * len(pairs),
        "variants": variants,
        "seed_count": len(seeds),
        "seeds": seeds,
        "extra_hard_profiles": list(EXTRA_HARD_PROFILES),
        "planned_decisions": per_pair * len(pairs) * len(variants) * len(seeds),
        "publication_note": (
            "These are newly generated publication cases. Do not merge their results with frozen-artifact numbers "
            "until this workflow has been executed and the exported metrics are cited from the resulting RUN_ID."
        ),
    }


def run_publication_workflow() -> int:
    cfg = _load_config(Path(os.getenv("BENCHMARK_CONFIG", "benchmark/benchmark_publication.json")))
    seeds = _resolve_seeds(cfg)
    run_id = os.getenv("RUN_ID", _now_run_id(cfg.get("run_id_prefix", "crasm_publication")))
    artifacts_dir, compat_dir = _artifact_paths(run_id)
    logs_dir = artifacts_dir / "logs"
    logs_dir.mkdir(exist_ok=True)

    try:
        dataset_root = _dataset_root()
        validate_or_generate(dataset_root)
        pairs = [tuple(pair) for pair in cfg.get("pairs", [])]
        variants = [variant["name"] for variant in cfg["variants"] if variant["name"] in CANONICAL_SCENARIOS]
        base_items = int(cfg.get("base_items_per_pair", 240))
        extra_hard_items = int(cfg.get("extra_hard_items_per_pair", EXTRA_HARD_DEFAULT_COUNT))

        if os.getenv("PROFILE", "").strip().lower() == "fast":
            pairs = pairs[:1]
            base_items = int(os.getenv("FAST_BASE_ITEMS", "6"))
            extra_hard_items = int(os.getenv("FAST_EXTRA_HARD_ITEMS", "8"))
            variants = [variant for variant in variants if variant in {"full_framework", "agentic_interpreter"}]
            seeds = seeds[:1]

        protocol = _publication_protocol(
            base_items=base_items,
            extra_hard_items=extra_hard_items,
            pairs=pairs,
            variants=variants,
            seeds=seeds,
        )
        (artifacts_dir / "publication_protocol.json").write_text(json.dumps(protocol, indent=2), encoding="utf-8")

        rows: list[dict] = []
        skipped_pairs: list[dict[str, str]] = []
        manifests: dict[str, dict] = {}

        for source_standard, target_standard in pairs:
            supported, reason = _pair_supported(source_standard, target_standard)
            if not supported:
                skipped_pairs.append({"pair": f"{source_standard}->{target_standard}", "reason": reason})
                print(f"[SKIP] {source_standard}->{target_standard}: {reason}", flush=True)
                continue

            pair_dir = _build_pair_dataset(
                artifacts_dir,
                source_standard,
                target_standard,
                base_items,
                dataset_root,
            )
            manifest = append_extra_hard_cases(
                pair_dir,
                source_standard,
                target_standard,
                count=extra_hard_items,
                start_index=base_items,
            )
            manifests[f"{source_standard}->{target_standard}"] = manifest

            for variant in variants:
                for seed in seeds:
                    metrics, _ = _run_variant(
                        variant,
                        pair_dir,
                        Path("benchmark/config.json"),
                        logs_dir,
                        seed,
                        source_standard,
                        target_standard,
                    )
                    rows.append(metrics)

        (artifacts_dir / "metrics.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
        (artifacts_dir / "skipped_pairs.json").write_text(json.dumps(skipped_pairs, indent=2), encoding="utf-8")
        (artifacts_dir / "extra_hard_manifests.json").write_text(json.dumps(manifests, indent=2), encoding="utf-8")

        (artifacts_dir / "metrics").mkdir(exist_ok=True)
        robustness = _measure_robustness(rows)
        (artifacts_dir / "metrics" / "advanced_analysis.json").write_text(
            json.dumps(
                {
                    "robustness": robustness,
                    "limitations": [
                        "The extra-hard tier is controlled and synthetic; external validity requires expert-authored and vendor-specific cases.",
                        "Unsupported standard pairs are skipped and recorded in skipped_pairs.json.",
                        "Selective-assistance rescue/harm metrics are counterfactual only between CRASM and CRASM-Gate on identical generated cases; they do not imply field performance.",
                    ],
                    "runtime_dependencies": {"model": os.getenv("MODEL_NAME", "gemma4:e2b")},
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        _write_error_tables(artifacts_dir, rows)
        write_report(artifacts_dir, rows)

        if {"full_framework", "agentic_interpreter"}.issubset(set(variants)):
            _selective_assistance_analysis(artifacts_dir, pairs, seeds)

        if compat_dir.exists() and not compat_dir.is_symlink():
            for path in artifacts_dir.iterdir():
                target = compat_dir / path.name
                if path.is_file() and not target.exists():
                    target.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")

        print(f"RUN_ID={run_id}")
        return 0
    except Exception as exc:
        (logs_dir / "error.log").write_text(f"failed: {exc}\n", encoding="utf-8")
        print(f"publication_workflow_failed: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(run_publication_workflow())
