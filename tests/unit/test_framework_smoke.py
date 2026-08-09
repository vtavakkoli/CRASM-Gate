from __future__ import annotations

from isynkgr import Translator, TranslatorConfig


def test_public_translator_runs_deterministic_framework_end_to_end() -> None:
    translator = Translator(
        TranslatorConfig(
            seed=42,
            component_flags={"rules": False, "llm": False},
        )
    )
    source = {
        "classes": [{"id": "Class0", "label": "Class0"}],
        "relations": [],
    }
    candidate = "aas://asset-0/submodel/default/element/signal0/value"

    result = translator.translate(
        "ISO 15926",
        "AAS",
        source,
        mode="rag_only",
        target_candidates=[candidate],
    )

    assert result.validation_report is not None
    assert result.validation_report.valid is True
    assert len(result.mappings) == 1
    assert result.mappings[0].source_path == "iso15926://class/Class0"
    assert result.mappings[0].target_path == candidate
    assert result.mappings[0].confidence >= 0.5
