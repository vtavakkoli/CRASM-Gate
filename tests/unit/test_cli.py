from __future__ import annotations

import json
from pathlib import Path

import pytest

from isynkgr.cli import _load_candidate_file, build_translate_parser


def test_candidate_file_supports_plain_text_and_jsonl(tmp_path: Path) -> None:
    path = tmp_path / "candidates.txt"
    path.write_text(
        "\n".join(
            [
                "aas://asset-a/submodel/default/element/temperature",
                json.dumps({"target_path": "aas://asset-b/submodel/default/element/pressure"}),
                json.dumps({"path": "aas://asset-c/submodel/default/element/flow"}),
                "aas://asset-a/submodel/default/element/temperature",
                "",
            ]
        ),
        encoding="utf-8",
    )

    assert _load_candidate_file(str(path)) == [
        "aas://asset-a/submodel/default/element/temperature",
        "aas://asset-b/submodel/default/element/pressure",
        "aas://asset-c/submodel/default/element/flow",
    ]


def test_candidate_file_missing_path_is_explicit(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="Candidate file not found"):
        _load_candidate_file(str(tmp_path / "missing.txt"))


def test_translate_parser_has_crasm_delivery_defaults() -> None:
    parser = build_translate_parser()
    args = parser.parse_args(["opcua", "aas", "source.xml"])

    assert args.mode == "crasm"
    assert args.seed == 42
    assert args.model == "gemma4:e2b"
    assert args.candidate == []


def test_translate_parser_accepts_crasm_gate() -> None:
    parser = build_translate_parser()
    args = parser.parse_args(["opcua", "aas", "source.xml", "--mode", "crasm_gate"])
    assert args.mode == "crasm_gate"
