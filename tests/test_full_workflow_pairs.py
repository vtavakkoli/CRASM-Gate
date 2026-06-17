from pathlib import Path
import json

from benchmark.full_workflow import _build_pair_dataset, _pair_supported, _synthetic_id_for_standard
from isynkgr.icr.path_validation import is_valid_protocol_path


def test_pair_dataset_loader_creates_pair_specific_files(tmp_path: Path):
    pair_dir = _build_pair_dataset(tmp_path, "OPCUA", "AAS", max_rows=3)
    assert (pair_dir / "dataset.jsonl").exists()
    assert (pair_dir / "ground_truth.jsonl").exists()
    rows = (pair_dir / "dataset.jsonl").read_text().strip().splitlines()
    assert len(rows) == 3


def test_unsupported_pair_reporting():
    ok, reason = _pair_supported("UNKNOWN_SRC", "AAS")
    assert ok is False
    assert "source adapter" in reason


def test_synthetic_ids_remain_protocol_valid():
    assert is_valid_protocol_path(_synthetic_id_for_standard("AAS", 3, ""))
    assert is_valid_protocol_path(_synthetic_id_for_standard("OPCUA", 3, ""))
    assert is_valid_protocol_path(_synthetic_id_for_standard("IEEE1451", 3, ""))
    assert is_valid_protocol_path(_synthetic_id_for_standard("IEC61499", 3, ""))


def test_pair_dataset_uses_hard_negatives_without_gold_position_leak(tmp_path: Path):
    pair_dir = _build_pair_dataset(tmp_path, "OPCUA", "AAS", max_rows=12)
    rows = [json.loads(line) for line in (pair_dir / "dataset.jsonl").read_text().splitlines() if line.strip()]

    assert {row["difficulty"] for row in rows} == {"easy", "medium", "hard"}
    assert all(row["target_path"] in row["target_candidates"] for row in rows)
    assert all(row["target_candidates"][0] != row["target_path"] for row in rows)
    assert all(row["candidate_count"] == len(row["target_candidates"]) for row in rows)
    assert min(row["candidate_count"] for row in rows if row["difficulty"] == "hard") > max(
        row["candidate_count"] for row in rows if row["difficulty"] == "easy"
    )
    assert all(row["gold_candidate_rank"] > 1 for row in rows)
