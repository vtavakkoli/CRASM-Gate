from __future__ import annotations

import json
from pathlib import Path

from benchmark.extra_hard import (
    EXTRA_HARD_CANDIDATE_COUNT,
    EXTRA_HARD_PROFILES,
    append_extra_hard_cases,
    extra_hard_description,
)


def _write_base_pair(pair_dir: Path) -> None:
    pair_dir.mkdir(parents=True, exist_ok=True)
    (pair_dir / "sources").mkdir(exist_ok=True)
    (pair_dir / "dataset.jsonl").write_text("", encoding="utf-8")
    base_gt = {
        "source_path": "opcua://ns=2;s=Base",
        "target_path": "aas://asset-base/submodel/default/element/temperature/value",
        "mapping_type": "equivalent",
        "transform": None,
        "confidence": 1.0,
        "rationale": "base fixture",
        "evidence": [],
    }
    (pair_dir / "ground_truth.jsonl").write_text(json.dumps(base_gt) + "\n", encoding="utf-8")
    (pair_dir / "target_candidates.jsonl").write_text(
        json.dumps({"target_path": base_gt["target_path"]}) + "\n",
        encoding="utf-8",
    )


def _read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _portable_dataset_rows(path: Path) -> list[dict]:
    """Normalize location-dependent fixture paths before determinism comparison."""
    rows = _read_jsonl(path)
    portable: list[dict] = []
    for row in rows:
        normalized = dict(row)
        source_path = str(normalized.get("source_path") or "")
        if source_path:
            normalized["source_path"] = Path(source_path).name
        portable.append(normalized)
    return portable


def test_extra_hard_descriptions_avoid_literal_role_parser_phrases() -> None:
    for idx, profile in enumerate(EXTRA_HARD_PROFILES):
        text = extra_hard_description("temperature", profile, "zonebbb", "zoneaaa", idx).lower()
        assert "destination context" not in text
        assert "origin context" not in text
        assert "zonebbb" in text
        assert "zoneaaa" in text


def test_publication_extra_hard_generator_is_bounded_and_balanced(tmp_path: Path) -> None:
    pair_dir = tmp_path / "OPCUA__TO__AAS"
    _write_base_pair(pair_dir)

    manifest = append_extra_hard_cases(
        pair_dir,
        "OPCUA",
        "AAS",
        count=80,
        start_index=240,
    )

    rows = _read_jsonl(pair_dir / "dataset.jsonl")
    gt_rows = _read_jsonl(pair_dir / "ground_truth.jsonl")
    publication_rows = [row for row in rows if row.get("difficulty") == "extra_hard"]

    assert len(publication_rows) == 80
    assert len(gt_rows) == 81  # one base template plus the 80 appended rows
    assert manifest["count"] == 80
    assert set(manifest["profiles"]) == set(EXTRA_HARD_PROFILES)
    assert set(manifest["profiles"].values()) == {10}

    for row in publication_rows:
        candidates = row["target_candidates"]
        assert len(candidates) == EXTRA_HARD_CANDIDATE_COUNT
        assert row["target_path"] in candidates
        assert candidates[0] != row["target_path"]
        assert row["candidate_count"] == EXTRA_HARD_CANDIDATE_COUNT
        assert row["challenge_profile"] in EXTRA_HARD_PROFILES
        assert row["semantic_stressors"]
        assert row["llm_candidate_policy"] == "bounded_retrieval_candidates_only"

        producer = row["source_record"]["producer_context"]
        consumer = row["source_record"]["consumer_context"]
        description = row["source_record"]["description"].lower()
        assert producer in description
        assert consumer in description
        assert "destination context" not in description
        assert "origin context" not in description
        # Same-signal producer decoy is intentionally present in publication-sized sets.
        assert any(producer in candidate for candidate in candidates)


def test_extra_hard_generation_is_deterministic(tmp_path: Path) -> None:
    first = tmp_path / "first"
    second = tmp_path / "second"
    _write_base_pair(first)
    _write_base_pair(second)

    append_extra_hard_cases(first, "OPCUA", "AAS", count=16, start_index=240)
    append_extra_hard_cases(second, "OPCUA", "AAS", count=16, start_index=240)

    # Generated semantics, candidate order, profiles and ground truth must be identical.
    # The fixture file's parent directory is intentionally excluded because tmp_path
    # differs between the two independent generation locations.
    assert _portable_dataset_rows(first / "dataset.jsonl") == _portable_dataset_rows(
        second / "dataset.jsonl"
    )
    assert _read_jsonl(first / "ground_truth.jsonl") == _read_jsonl(second / "ground_truth.jsonl")
    assert _read_jsonl(first / "target_candidates.jsonl") == _read_jsonl(
        second / "target_candidates.jsonl"
    )
    assert (first / "extra_hard_manifest.json").read_text(encoding="utf-8") == (
        second / "extra_hard_manifest.json"
    ).read_text(encoding="utf-8")


def test_selective_assistance_summary_reports_rescue_and_harm() -> None:
    from benchmark.publication_workflow import _summarize_comparisons

    records = [
        {"crasm_correct": False, "gate_correct": True, "llm_invoked": True},
        {"crasm_correct": False, "gate_correct": False, "llm_invoked": True},
        {"crasm_correct": True, "gate_correct": True, "llm_invoked": False},
        {"crasm_correct": True, "gate_correct": False, "llm_invoked": True},
    ]
    summary = _summarize_comparisons(records)

    assert summary["samples"] == 4
    assert summary["rescued"] == 1
    assert summary["rescue_opportunities"] == 2
    assert summary["rescue_rate"] == 0.5
    assert summary["harmed"] == 1
    assert summary["harm_opportunities"] == 2
    assert summary["harm_rate"] == 0.5
    assert summary["llm_invocation_rate"] == 0.75
    assert summary["net_correct_gain"] == 0
