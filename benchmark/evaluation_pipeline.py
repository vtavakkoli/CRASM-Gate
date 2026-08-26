from __future__ import annotations

import html
import json
import os
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from benchmark.scenarios import scenario_label


@dataclass(frozen=True)
class EvaluationConfig:
    mode: str
    replicates: int
    master_seed: int
    batch_id: str
    model_name: str
    ollama_base_url: str
    real_world_offline: bool
    require_external_baselines: bool


@dataclass
class StageResult:
    name: str
    status: str
    started_at: str
    finished_at: str
    duration_s: float
    command: list[str] | None
    log: str | None
    note: str = ""
    return_code: int | None = None


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def load_config() -> EvaluationConfig:
    mode = os.getenv("EVALUATION_MODE", "single").strip().lower()
    if mode not in {"single", "publication", "smoke"}:
        raise ValueError("EVALUATION_MODE must be 'single', 'publication', or 'smoke'")

    default_replicates = {"single": 1, "publication": 30, "smoke": 2}[mode]
    replicate_value = os.getenv("EVALUATION_REPLICATES", "").strip()
    replicates = int(replicate_value) if replicate_value else default_replicates
    if mode == "single" and replicates != 1:
        raise ValueError("single evaluation requires EVALUATION_REPLICATES=1")
    if mode == "publication" and not 20 <= replicates <= 30:
        raise ValueError("publication evaluation requires EVALUATION_REPLICATES between 20 and 30")
    if replicates < 1:
        raise ValueError("EVALUATION_REPLICATES must be positive")

    return EvaluationConfig(
        mode=mode,
        replicates=replicates,
        master_seed=int(os.getenv("EVALUATION_MASTER_SEED", "2026")),
        batch_id=os.getenv("EVALUATION_BATCH_ID", "complete_evaluation").strip() or "complete_evaluation",
        model_name=os.getenv("MODEL_NAME", "gemma4:e2b").strip() or "gemma4:e2b",
        ollama_base_url=os.getenv(
            "OLLAMA_BASE_URL",
            os.getenv("OLLAMA_HOST", "http://host.docker.internal:11434"),
        ),
        real_world_offline=_env_bool("EVALUATION_REAL_WORLD_OFFLINE", False),
        require_external_baselines=_env_bool("EVALUATION_REQUIRE_EXTERNAL_BASELINES", False),
    )


def _iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _run_stage(
    name: str,
    command: list[str],
    output_dir: Path,
    env: dict[str, str] | None = None,
) -> StageResult:
    logs_dir = output_dir / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_path = logs_dir / f"{name}.log"
    started_at = _iso_now()
    start = time.monotonic()
    print(f"\n[evaluation] START {name}: {' '.join(command)}", flush=True)
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    with log_path.open("w", encoding="utf-8") as handle:
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            env=merged_env,
            bufsize=1,
        )
        assert process.stdout is not None
        for line in process.stdout:
            print(line, end="", flush=True)
            handle.write(line)
        return_code = process.wait()
    duration_s = time.monotonic() - start
    finished_at = _iso_now()
    status = "passed" if return_code == 0 else "failed"
    print(f"[evaluation] {status.upper()} {name} ({duration_s:.1f}s)", flush=True)
    return StageResult(
        name=name,
        status=status,
        started_at=started_at,
        finished_at=finished_at,
        duration_s=round(duration_s, 3),
        command=command,
        log=str(log_path),
        return_code=return_code,
    )


def _skipped(name: str, note: str) -> StageResult:
    now = _iso_now()
    print(f"[evaluation] SKIPPED {name}: {note}", flush=True)
    return StageResult(
        name=name,
        status="skipped",
        started_at=now,
        finished_at=now,
        duration_s=0.0,
        command=None,
        log=None,
        note=note,
    )


def _research_summary(config: EvaluationConfig) -> list[dict]:
    path = Path("artifacts") / "research" / config.batch_id / "summary.json"
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    return data if isinstance(data, list) else []


def _real_world_manifest() -> dict:
    path = Path("artifacts/real_world/official_pinned/manifest.json")
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _safe_scenario_label(variant: str) -> str:
    try:
        return scenario_label(variant)
    except ValueError:
        return variant


def _write_report(output_dir: Path, config: EvaluationConfig, stages: list[StageResult]) -> None:
    required = [stage for stage in stages if stage.status != "skipped"]
    failed = [stage for stage in required if stage.status == "failed"]
    overall = "FAILED" if failed else "PASSED"
    summary = _research_summary(config)
    real_world = _real_world_manifest()

    stage_rows = []
    for stage in stages:
        command = "" if not stage.command else " ".join(stage.command)
        stage_rows.append(
            "<tr>"
            f"<td>{html.escape(stage.name)}</td>"
            f"<td><strong>{html.escape(stage.status.upper())}</strong></td>"
            f"<td>{stage.duration_s:.1f}</td>"
            f"<td><code>{html.escape(command)}</code></td>"
            f"<td>{html.escape(stage.note)}</td>"
            "</tr>"
        )

    metric_rows = []
    for item in summary:
        f1 = item.get("f1", {})
        validity = item.get("validity_rate", {})
        latency = item.get("latency_s", {})
        low, high = f1.get("lower"), f1.get("upper")
        ci = "n/a" if low is None or high is None else f"[{float(low):.4f}, {float(high):.4f}]"
        internal_variant = str(item.get("variant", ""))
        public_variant = str(item.get("variant_label") or _safe_scenario_label(internal_variant))
        metric_rows.append(
            "<tr>"
            f"<td>{html.escape(public_variant)}</td>"
            f"<td><code>{html.escape(internal_variant)}</code></td>"
            f"<td>{html.escape(str(item.get('replicates', '')))}</td>"
            f"<td>{float(f1.get('mean', 0.0)):.4f}</td>"
            f"<td>{html.escape(ci)}</td>"
            f"<td>{float(validity.get('mean', 0.0)):.4f}</td>"
            f"<td>{float(latency.get('mean', 0.0)):.4f}</td>"
            "</tr>"
        )

    stage_html = "".join(stage_rows)
    metric_html = "".join(metric_rows) or '<tr><td colspan="7">No aggregate benchmark summary available.</td></tr>'
    report = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CRASM / CRASM-Gate Evaluation</title>
<style>
body {{ font-family: system-ui, sans-serif; margin: 2rem auto; max-width: 1180px; padding: 0 1rem; line-height: 1.5; }}
h1, h2 {{ margin-top: 1.6rem; }}
code {{ white-space: pre-wrap; overflow-wrap: anywhere; }}
table {{ width: 100%; border-collapse: collapse; margin: 1rem 0 2rem; }}
th, td {{ border: 1px solid #d0d7de; padding: .55rem; text-align: left; vertical-align: top; }}
th {{ background: #f6f8fa; }}
.status {{ font-size: 1.25rem; font-weight: 700; }}
.small {{ color: #57606a; }}
</style>
</head>
<body>
<h1>CRASM / CRASM-Gate complete evaluation</h1>
<p class="status">Overall automated status: {overall}</p>
<p>Mode: <strong>{html.escape(config.mode)}</strong> · Replicates: <strong>{config.replicates}</strong> · Master seed: <strong>{config.master_seed}</strong> · Model: <strong>{html.escape(config.model_name)}</strong></p>
<p><strong>CRASM</strong> is the deterministic proposed method. <strong>CRASM-Gate</strong> is the complete selectively model-assisted framework built on CRASM.</p>
<h2>Pipeline stages</h2>
<table><thead><tr><th>Stage</th><th>Status</th><th>Seconds</th><th>Command</th><th>Note</th></tr></thead><tbody>{stage_html}</tbody></table>
<h2>Independent-replicate benchmark</h2>
<table><thead><tr><th>Method</th><th>Internal ID</th><th>Replicates</th><th>F1 mean</th><th>95% CI</th><th>Validity</th><th>Latency/sample (s)</th></tr></thead><tbody>{metric_html}</tbody></table>
<h2>Official-source preparation</h2>
<p>OPC UA nodes: <strong>{html.escape(str(real_world.get('opcua_nodes', 'n/a')))}</strong> · AAS elements: <strong>{html.escape(str(real_world.get('aas_elements', 'n/a')))}</strong> · Annotation tasks: <strong>{html.escape(str(real_world.get('annotation_tasks', 'n/a')))}</strong></p>
<h2>Scientific boundary</h2>
<p>The Docker evaluation automates tests, package build, model preflight, official-source ingestion, leakage-resistant template splitting, optional AML/LogMap execution, and the independent-replicate benchmark. It does not manufacture expert gold. Real-world accuracy/F1 remains blocked until the annotation queue is independently reviewed and frozen.</p>
<p class="small">Machine-readable details: <code>manifest.json</code>. Per-stage console logs: <code>logs/</code>.</p>
</body></html>
"""
    (output_dir / "REPORT.html").write_text(report, encoding="utf-8")
    _write_json(
        output_dir / "manifest.json",
        {
            "evaluation": "crasm-complete-evaluation-v2",
            "overall_status": overall.lower(),
            "config": asdict(config),
            "methods": {
                "deterministic": "CRASM",
                "model_assisted": "CRASM-Gate",
            },
            "stages": [asdict(stage) for stage in stages],
            "research_summary_path": str(Path("artifacts") / "research" / config.batch_id / "summary.json"),
            "real_world_manifest_path": "artifacts/real_world/official_pinned/manifest.json",
            "report": str(output_dir / "REPORT.html"),
        },
    )


def _run_optional_matcher(matcher: str, env_name: str, output_dir: Path) -> StageResult:
    if not os.getenv(env_name, "").strip():
        return _skipped(
            matcher,
            f"{env_name} is not configured; no external matcher result was fabricated",
        )
    return _run_stage(
        matcher,
        [
            sys.executable,
            "-m",
            "benchmark.baselines.external_matchers",
            "--matcher",
            matcher,
            "--source-records",
            "artifacts/real_world/official_pinned/aas_records.jsonl",
            "--target-records",
            "artifacts/real_world/official_pinned/opcua_records.jsonl",
            "--work-dir",
            f"artifacts/baselines/{matcher}",
            "--strict",
        ],
        output_dir,
    )


def run_complete_evaluation(config: EvaluationConfig) -> int:
    output_dir = Path("artifacts") / "evaluation" / config.batch_id
    output_dir.mkdir(parents=True, exist_ok=True)
    stages: list[StageResult] = []

    def required(name: str, command: list[str], env: dict[str, str] | None = None) -> bool:
        result = _run_stage(name, command, output_dir, env=env)
        stages.append(result)
        _write_report(output_dir, config, stages)
        return result.status == "passed"

    if not required("tests", [sys.executable, "-m", "pytest", "-q"]):
        return 1
    if not required("package_build", [sys.executable, "-m", "build"]):
        return 1

    if config.mode != "smoke":
        if not required(
            "model_preflight",
            [
                sys.executable,
                "-m",
                "benchmark.simple_llm_test",
                "--model",
                config.model_name,
                "--base-url",
                config.ollama_base_url,
            ],
        ):
            return 1
    else:
        stages.append(
            _skipped(
                "model_preflight",
                "smoke mode uses the benchmark fast profile and does not require the external model",
            )
        )
        _write_report(output_dir, config, stages)

    real_world_command = [sys.executable, "-m", "benchmark.real_world.run"]
    if config.real_world_offline:
        real_world_command.append("--offline")
    if not required("real_world", real_world_command):
        return 1

    if not required(
        "unseen_template_split",
        [
            sys.executable,
            "-m",
            "benchmark.research.splits",
            "--input",
            "artifacts/real_world/official_pinned/aas_records.jsonl",
            "--output",
            "artifacts/splits/official_aas_unseen_template",
            "--mode",
            "unseen-template",
            "--group-key",
            "template_id",
            "--holdout-fraction",
            "0.20",
            "--seed",
            str(config.master_seed),
        ],
    ):
        return 1

    for matcher, env_name in (("aml", "AML_COMMAND"), ("logmap", "LOGMAP_COMMAND")):
        result = _run_optional_matcher(matcher, env_name, output_dir)
        stages.append(result)
        _write_report(output_dir, config, stages)
        if config.require_external_baselines and result.status != "passed":
            print(f"[evaluation] required external baseline {matcher} did not pass", flush=True)
            return 1

    benchmark_command = [
        sys.executable,
        "-m",
        "benchmark.research.multiseed",
        "--replicates",
        str(config.replicates),
        "--master-seed",
        str(config.master_seed),
        "--batch-id",
        config.batch_id,
    ]
    if config.mode == "publication":
        benchmark_command.append("--publication")
    elif config.mode == "smoke":
        benchmark_command.extend(["--profile", "fast"])
    if not required("independent_replicates", benchmark_command):
        return 1

    gold = Path(
        os.getenv(
            "EVALUATION_GOLD_FILE",
            "artifacts/real_world/official_pinned/expert_gold.jsonl",
        )
    )
    if gold.exists():
        stages.append(
            _skipped(
                "real_world_accuracy",
                (
                    f"expert gold found at {gold}; scoring CRASM/CRASM-Gate on official-source records "
                    "still requires a dedicated real-world prediction runner"
                ),
            )
        )
    else:
        stages.append(
            _skipped(
                "real_world_accuracy",
                (
                    "expert gold is not present; annotate expert_annotation_queue.jsonl before "
                    "reporting real-world accuracy/F1"
                ),
            )
        )
    _write_report(output_dir, config, stages)

    print("\n[evaluation] COMPLETE", flush=True)
    print(f"[evaluation] HTML report: {output_dir / 'REPORT.html'}", flush=True)
    print(f"[evaluation] manifest: {output_dir / 'manifest.json'}", flush=True)
    return 0


def main() -> int:
    try:
        config = load_config()
    except (TypeError, ValueError) as exc:
        print(f"[evaluation] configuration error: {exc}", file=sys.stderr)
        return 2
    return run_complete_evaluation(config)


if __name__ == "__main__":
    raise SystemExit(main())
