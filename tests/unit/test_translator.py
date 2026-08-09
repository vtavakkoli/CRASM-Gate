from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from isynkgr.pipeline.adaptive_candidate_ranker import TranslatorConfig
from isynkgr.translator import Translator


class FakePipeline:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []
        self.result = object()

    def run(
        self,
        source_standard: str,
        target_standard: str,
        raw: str | bytes | dict[str, Any],
        *,
        mode: str,
        config: TranslatorConfig,
        target_candidates: list[str] | None,
    ) -> object:
        self.calls.append(
            {
                "source_standard": source_standard,
                "target_standard": target_standard,
                "raw": raw,
                "mode": mode,
                "config": config,
                "target_candidates": target_candidates,
            }
        )
        return self.result


def _translator(pipeline: FakePipeline) -> Translator:
    return Translator(TranslatorConfig(seed=7), pipeline=pipeline)  # type: ignore[arg-type]


def test_supported_standards_are_stable() -> None:
    assert Translator.supported_standards() == ("aas", "iec61499", "ieee1451", "iso15926", "opcua")


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("OPC UA", "opcua"),
        ("opc-ua", "opcua"),
        ("Asset Administration Shell", "aas"),
        ("IEC 61499", "iec61499"),
        ("IEEE-1451", "ieee1451"),
        ("ISO 15926", "iso15926"),
    ],
)
def test_standard_aliases_are_normalized(value: str, expected: str) -> None:
    assert Translator.normalize_standard(value) == expected


def test_unknown_standard_has_actionable_error() -> None:
    with pytest.raises(ValueError, match="Unsupported standard"):
        Translator.normalize_standard("unknown-standard")


def test_translate_reads_file_and_forwards_runtime_options(tmp_path: Path) -> None:
    source = tmp_path / "source.json"
    source.write_bytes(b'{"classes": []}')
    pipeline = FakePipeline()
    translator = _translator(pipeline)
    candidates = ["aas://asset-a/submodel/default/element/temperature"]

    result = translator.translate(
        "ISO 15926",
        "AAS",
        str(source),
        mode="agentic_interpreter",
        target_candidates=candidates,
    )

    assert result is pipeline.result
    assert len(pipeline.calls) == 1
    call = pipeline.calls[0]
    assert call["source_standard"] == "iso15926"
    assert call["target_standard"] == "aas"
    assert call["raw"] == b'{"classes": []}'
    assert call["mode"] == "agentic_interpreter"
    assert call["target_candidates"] == candidates
    assert call["config"].seed == 7


def test_translate_preserves_in_memory_payload() -> None:
    pipeline = FakePipeline()
    translator = _translator(pipeline)
    payload = {"classes": [{"id": "temperature"}], "relations": []}

    translator.translate("iso15926", "aas", payload, mode="rule_only")

    assert pipeline.calls[0]["raw"] is payload


def test_long_text_payload_is_not_treated_as_a_filesystem_path() -> None:
    pipeline = FakePipeline()
    translator = _translator(pipeline)
    payload = "<UANodeSet>" + ("x" * 5000) + "</UANodeSet>"

    translator.translate("opcua", "aas", payload, mode="rule_only")

    assert pipeline.calls[0]["raw"] == payload
