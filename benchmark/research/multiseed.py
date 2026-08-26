from __future__ import annotations

import argparse
import csv
import json
import os
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from benchmark import full_workflow as workflow
from benchmark.research.seeding import SeedBundle, fingerprint_files, make_seed_plan
from benchmark.research.statistics import mean_ci
from benchmark.scenarios import scenario_label

_ENV_KEYS = ("BENCHMARK_SEEDS", "PROFILE", "RUN_ID", "MAX_ITEMS")
_HARD_NEGATIVE_PREFIXES = ("easy:", "same:", "dtype:", "other:")


@contextmanager
def _replicate_environment(bundle: SeedBundle, run_id: str, profile: str, max_items: int | None) -> Iterator[None]:
    """Apply one independent generation/hard-negative/model seed bundle.

    The historical generator derives candidate shuffles from stable strings. For
    research replicates we salt every shuffle with the generation stream and
    additionally salt distractor-pool shuffles with the hard-negative stream.
    The original helper is restored after every replicate, leaving the canonical
    historical workflow unchanged outside this research runner.
    """

    previous = {key: os.environ.get(key) for key in _ENV_KEYS}
    original_shuffle = workflow._stable_shuffle

    def seeded_shuffle(values: list[dict], seed_text: str) -> list[dict]:
        if seed_text.startswith(_HARD_NEGATIVE_PREFIXES):
            salt = f"generation={bundle.generation_seed};hard-negative={bundle.hard_negative_seed};{seed_text}"
        else:
            salt = f"generation={bundle.generation_seed};{seed_text}"
        return original_shuffle(values, salt)

    workflow._stable_shuffle = seeded_shuffle
    os.environ["BENCHMARK_SEEDS"] = str(bundle.llm_seed)
    os.environ["RUN_ID"] = run_id
    if profile:
        os.environ["PROFILE"] = profile
    else:
        os.environ.pop("PROFILE", None)
    if max_items is not None:
        os.environ["MAX_ITEMS"] = str(max_items)
    else:
        os.environ.pop("MAX_ITEMS", None)

    try:
        yield
    finally:
        workflow._stable_shuffle = original_shuffle
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def _dataset_fingerprint(run_dir: Path) -> str:
    paths = list(run_dir.glob("pairs/*/dataset.jsonl")) + list(run_dir.glob("pairs/*/target_candidates.jsonl"))
    return fingerprint_files(paths) if paths else ""


def _safe_scenario_label(variant: str) -> str:
    try:
        return scenario_label(variant)
    except ValueError:
        return variant


def _replicate_rows(run_dir: Path, bundle: SeedBundle, run_id: str) -> list[dict]:
    metrics_path = run_dir / "metrics.json"
    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    rows: list[dict] = []
    for metric in metrics:
        variant = str(metric.get("baseline", ""))
        rows.append(
            {
                "replicate": bundle.replicate,
                "run_id": run_id,
                "generation_seed": bundle.generation_seed,
                "hard_negative_seed": bundle.hard_negative_seed,
                "llm_seed": bundle.llm_seed,
                "split_seed": bundle.split_seed,
                "pair": metric.get("pair", ""),
                "variant": variant,
                "variant_label": _safe_scenario_label(variant),
                "f1": float(metric.get("f1", 0.0)),
                "precision": float(metric.get("precision", 0.0)),
                "recall": float(metric.get("recall", 0.0)),
                "validity_rate": float(metric.get("validity_pass_rate", metric.get("path_validity_rate", 0.0))),
                "latency_s": float(metric.get("latency_per_sample_s", 0.0)),
            }
        )
    return rows


def _aggregate_replicates(rows: list[dict]) -> list[dict]:
    # First average pairs inside each independent benchmark replicate. Only those
    # replicate-level values are fed to the confidence-interval estimator.
    per_rep: dict[tuple[int, str], list[dict]] = {}
    for row in rows:
        per_rep.setdefault((int(row["replicate"]), str(row["variant"])), []).append(row)

    replicate_means: dict[str, list[dict]] = {}
    for (replicate, variant), group in sorted(per_rep.items()):
        record = {
            "replicate": replicate,
            "variant": variant,
            "f1": sum(r["f1"] for r in group) / len(group),
            "precision": sum(r["precision"] for r in group) / len(group),
            "recall": sum(r["recall"] for r in group) / len(group),
            "validity_rate": sum(r["validity_rate"] for r in group) / len(group),
            "latency_s": sum(r["latency_s"] for r in group) / len(group),
            "pairs": len(group),
        }
        replicate_means.setdefault(variant, []).append(record)

    summaries: list[dict] = []
    for variant, records in sorted(replicate_means.items()):
        summary: dict = {
            "variant": variant,
            "variant_label": _safe_scenario_label(variant),
            "replicates": len(records),
        }
        for metric in ("f1", "precision", "recall", "validity_rate", "latency_s"):
            summary[metric] = mean_ci(record[metric] for record in records).to_dict()
        summaries.append(summary)
    return summaries


def _write_outputs(batch_dir: Path, rows: list[dict], summaries: list[dict], manifest: dict) -> None:
    batch_dir.mkdir(parents=True, exist_ok=True)
    (batch_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (batch_dir / "summary.json").write_text(json.dumps(summaries, indent=2), encoding="utf-8")

    if rows:
        with (batch_dir / "replicate_metrics.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    with (batch_dir / "summary.csv").open("w", newline="", encoding="utf-8") as handle:
        fieldnames = [
            "variant",
            "variant_label",
            "replicates",
            "f1_mean",
            "f1_ci95_low",
            "f1_ci95_high",
            "validity_mean",
            "latency_mean_s",
        ]
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for item in summaries:
            writer.writerow(
                {
                    "variant": item["variant"],
                    "variant_label": item["variant_label"],
                    "replicates": item["replicates"],
                    "f1_mean": item["f1"]["mean"],
                    "f1_ci95_low": item["f1"]["lower"],
                    "f1_ci95_high": item["f1"]["upper"],
                    "validity_mean": item["validity_rate"]["mean"],
                    "latency_mean_s": item["latency_s"]["mean"],
                }
            )

    lines = [
        "# CRASM independent-replicate benchmark summary",
        "",
        "Confidence intervals are two-sided 95% Student-t intervals over independent benchmark-replicate means.",
        "Rows/samples inside one generated benchmark are not treated as independent replicates.",
        "",
        "| Method | Internal ID | Replicates | F1 mean | 95% CI | Validity | Mean latency (s) |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for item in summaries:
        f1 = item["f1"]
        interval = "n/a" if f1["lower"] is None else f"[{f1['lower']:.4f}, {f1['upper']:.4f}]"
        lines.append(
            f"| {item['variant_label']} | `{item['variant']}` | {item['replicates']} | {f1['mean']:.4f} | "
            f"{interval} | {item['validity_rate']['mean']:.4f} | {item['latency_s']['mean']:.4f} |"
        )
    (batch_dir / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_replicates(
    replicates: int,
    master_seed: int,
    profile: str,
    publication: bool,
    batch_id: str,
    max_items: int | None,
) -> int:
    if publication and not 20 <= replicates <= 30:
        raise ValueError("publication mode requires 20-30 independent replicates")

    plan = make_seed_plan(master_seed=master_seed, replicates=replicates)
    batch_dir = Path("artifacts") / "research" / batch_id
    all_rows: list[dict] = []
    manifest = {
        "protocol": "crasm-independent-benchmark-generations-v2",
        "master_seed": master_seed,
        "replicates_requested": replicates,
        "profile": profile or "canonical",
        "publication_mode": publication,
        "seed_plan": [bundle.to_dict() for bundle in plan],
        "runs": [],
        "statistical_unit": "independently generated benchmark replicate",
        "confidence_interval": "two-sided 95% Student-t over replicate-level means",
        "method_names": {
            "deterministic": "CRASM",
            "model_assisted": "CRASM-Gate",
        },
    }

    failures = 0
    for bundle in plan:
        run_id = f"{batch_id}_r{bundle.replicate:02d}"
        run_dir = Path("artifacts") / run_id
        print(f"[research] replicate={bundle.replicate + 1}/{replicates} run_id={run_id}", flush=True)
        with _replicate_environment(bundle, run_id, profile, max_items):
            return_code = workflow.run_full_workflow()
        status = "ok" if return_code == 0 else "failed"
        run_record = bundle.to_dict() | {"run_id": run_id, "status": status}
        if return_code == 0:
            run_record["dataset_fingerprint"] = _dataset_fingerprint(run_dir)
            all_rows.extend(_replicate_rows(run_dir, bundle, run_id))
        else:
            failures += 1
        manifest["runs"].append(run_record)
        summaries = _aggregate_replicates(all_rows) if all_rows else []
        _write_outputs(batch_dir, all_rows, summaries, manifest)

    if publication and failures:
        print(f"[research] publication batch incomplete: {failures} replicate(s) failed", flush=True)
        return 2
    return 0 if not failures else 1


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run independent CRASM/CRASM-Gate benchmark generations with publication-grade CIs."
    )
    parser.add_argument(
        "--replicates",
        type=int,
        default=30,
        help="Number of independent benchmark generations (publication: 20-30).",
    )
    parser.add_argument("--master-seed", type=int, default=2026)
    parser.add_argument("--profile", choices=("", "fast"), default="", help="Use 'fast' only for development smoke tests.")
    parser.add_argument("--publication", action="store_true", help="Enforce the 20-30 replicate publication protocol.")
    parser.add_argument("--batch-id", default=None)
    parser.add_argument("--max-items", type=int, default=None, help="Optional development-only row cap per pair.")
    args = parser.parse_args()
    batch_id = args.batch_id or f"multiseed_m{args.master_seed}_n{args.replicates}"
    return run_replicates(args.replicates, args.master_seed, args.profile, args.publication, batch_id, args.max_items)


if __name__ == "__main__":
    raise SystemExit(main())
