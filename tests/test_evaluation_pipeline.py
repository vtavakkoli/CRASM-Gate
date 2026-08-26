from __future__ import annotations

import json
from pathlib import Path

from benchmark.evaluation_pipeline import EvaluationConfig, StageResult, _write_report, load_config


def test_single_mode_is_default_and_runs_one_replicate(monkeypatch) -> None:
    monkeypatch.delenv("EVALUATION_MODE", raising=False)
    monkeypatch.delenv("EVALUATION_REPLICATES", raising=False)
    config = load_config()
    assert config.mode == "single"
    assert config.replicates == 1


def test_single_mode_rejects_multiple_replicates(monkeypatch) -> None:
    monkeypatch.setenv("EVALUATION_MODE", "single")
    monkeypatch.setenv("EVALUATION_REPLICATES", "2")
    try:
        load_config()
    except ValueError as exc:
        assert "EVALUATION_REPLICATES=1" in str(exc)
    else:
        raise AssertionError("single mode accepted more than one replicate")


def test_smoke_mode_defaults_to_two_replicates(monkeypatch) -> None:
    monkeypatch.setenv("EVALUATION_MODE", "smoke")
    monkeypatch.delenv("EVALUATION_REPLICATES", raising=False)
    config = load_config()
    assert config.mode == "smoke"
    assert config.replicates == 2


def test_publication_mode_rejects_too_few_replicates(monkeypatch) -> None:
    monkeypatch.setenv("EVALUATION_MODE", "publication")
    monkeypatch.setenv("EVALUATION_REPLICATES", "3")
    try:
        load_config()
    except ValueError as exc:
        assert "20 and 30" in str(exc)
    else:
        raise AssertionError("publication mode accepted an invalid replicate count")


def test_report_is_written_with_machine_readable_manifest(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    config = EvaluationConfig(
        mode="smoke",
        replicates=2,
        master_seed=2026,
        batch_id="smoke",
        model_name="test-model",
        ollama_base_url="http://localhost:11434",
        real_world_offline=True,
        require_external_baselines=False,
    )
    stage = StageResult(
        name="tests",
        status="passed",
        started_at="2026-01-01T00:00:00+00:00",
        finished_at="2026-01-01T00:00:01+00:00",
        duration_s=1.0,
        command=["python", "-m", "pytest", "-q"],
        log="logs/tests.log",
        return_code=0,
    )
    output_dir = Path("artifacts/evaluation/smoke")
    output_dir.mkdir(parents=True)

    _write_report(output_dir, config, [stage])

    report_text = (output_dir / "REPORT.html").read_text(encoding="utf-8")
    assert "CRASM / CRASM-Gate complete evaluation" in report_text
    assert "Agentic-ISynKGR" not in report_text

    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["overall_status"] == "passed"
    assert manifest["evaluation"] == "crasm-complete-evaluation-v2"
    assert manifest["methods"] == {
        "deterministic": "CRASM",
        "model_assisted": "CRASM-Gate",
    }
    assert manifest["config"]["replicates"] == 2
    assert manifest["stages"][0]["name"] == "tests"
