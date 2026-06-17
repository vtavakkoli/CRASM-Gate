from __future__ import annotations

from dataclasses import dataclass

import pytest

from isynkgr.canonical.model import CanonicalModel, CanonicalNode
from isynkgr.canonical.schemas import EvidenceItem, Mapping
from isynkgr.pipeline import adaptive_candidate_ranker as ranker_mod
from isynkgr.pipeline.adaptive_candidate_ranker import (
    AdaptiveCandidateRankerPipeline,
    TranslatorConfig,
    _has_conflicting_instance_ids,
    _instance_alignment,
    _same_signal_family,
    _semantic_instance_ids,
)


@dataclass
class _Adapter:
    standard: str
    node_id: str
    label: str
    unit: str

    def parse(self, _raw):
        return CanonicalModel(
            standard=self.standard,
            nodes=[
                CanonicalNode(
                    id=self.node_id,
                    type="property",
                    label=self.label,
                    attributes={"datatype": "FLOAT", "unit": self.unit},
                )
            ],
            edges=[],
        )

    def serialize(self, _model, mappings):
        return {"mappings": mappings}

    def validate(self, _artifact):
        return {"valid": True, "violations": []}


class _LLM:
    def complete_json(self, *_args, **_kwargs):
        return {"mappings": []}


class _Rules:
    def __init__(self, source_path: str, wrong_target: str):
        self.source_path = source_path
        self.wrong_target = wrong_target

    def apply_rules(self, *_args, **_kwargs):
        return [
            Mapping(
                source_path=self.source_path,
                target_path=self.wrong_target,
                mapping_type="label_match",
                confidence=0.90,
                rationale="lexically attractive but contextually wrong rule candidate",
                evidence=["rule:test_wrong_instance"],
            )
        ]


class _Retriever:
    def __init__(self, source_path: str, wrong_target: str, correct_target: str, unit: str):
        self.source_path = source_path
        self.wrong_target = wrong_target
        self.correct_target = correct_target
        self.unit = unit

    def retrieve(self, *_args, **_kwargs):
        return [
            EvidenceItem(
                id="wrong",
                kind="target_candidate",
                text=self.wrong_target,
                score=0.72,
                payload={
                    "source_node": self.source_path,
                    "candidate_path": self.wrong_target,
                    "datatype": "FLOAT",
                    "unit": self.unit,
                    "score_breakdown": {"lexical": 0.86, "instance_match": 0.5},
                },
            ),
            EvidenceItem(
                id="correct",
                kind="target_candidate",
                text=self.correct_target,
                score=0.58,
                payload={
                    "source_node": self.source_path,
                    "candidate_path": self.correct_target,
                    "datatype": "FLOAT",
                    "unit": self.unit,
                    "score_breakdown": {"lexical": 0.70, "instance_match": 1.0},
                },
            ),
        ]


@pytest.mark.parametrize(
    ("signal", "unit", "source_path", "wrong_target", "correct_target"),
    [
        (
            "current",
            "A",
            "aas://sm-37/submodel/default/element/current",
            "opcua://ns=2;s=Current5",
            "opcua://ns=2;s=Current37",
        ),
        (
            "voltage",
            "V",
            "aas://sm-38/submodel/default/element/voltage",
            "opcua://ns=2;s=Voltage6",
            "opcua://ns=2;s=Voltage38",
        ),
    ],
)
def test_full_ranker_prefers_context_aligned_electrical_candidate(
    monkeypatch, signal, unit, source_path, wrong_target, correct_target
):
    monkeypatch.setattr(
        ranker_mod,
        "ADAPTERS",
        {
            "aas": _Adapter("aas", source_path, signal, unit),
            "opcua": _Adapter("opcua", correct_target, signal, unit),
        },
    )
    pipeline = AdaptiveCandidateRankerPipeline(
        llm=_LLM(),
        retriever=_Retriever(source_path, wrong_target, correct_target, unit),
        rules=_Rules(source_path, wrong_target),
    )
    result = pipeline.run(
        source_standard="aas",
        target_standard="opcua",
        source_raw="x",
        mode="adaptive_candidate_ranker",
        config=TranslatorConfig(component_flags={"llm": False, "uncertainty_threshold": 0.0}),
        target_candidates=[wrong_target, correct_target],
    )

    assert result.mappings[0].target_path == correct_target


def test_iso15926_role_suffix_instance_ids_are_extracted():
    assert _semantic_instance_ids("iso15926://class/StateIndicator151") == {"151"}
    assert _semantic_instance_ids("iso15926://class/VoltageMeasurement238Value") == {"238"}


def test_iso15926_camel_case_signal_and_asset_context_are_aligned():
    source = CanonicalNode(
        id="iso15926://class/StateIndicator151",
        type="class",
        label="StateIndicator151",
        attributes={"datatype": "STRING", "description": "state measurement"},
    )
    correct = CanonicalNode(
        id="aas://asset-151/submodel/default/element/state/value",
        type="candidate",
        label="state",
        attributes={"datatype": "STRING"},
    )
    wrong = CanonicalNode(
        id="aas://asset-15/submodel/default/element/state/value",
        type="candidate",
        label="state",
        attributes={"datatype": "STRING"},
    )

    assert _same_signal_family(source, correct) == 1.0
    assert _instance_alignment(source, correct, source.id, correct.id, "", "") == 1.0
    assert _has_conflicting_instance_ids(source, wrong, source.id, wrong.id, "", "") is True


def test_current_instance_alignment_and_conflict_detection():
    source = CanonicalNode(
        id="aas://sm-37/submodel/default/element/current",
        type="property",
        label="current",
        attributes={"datatype": "FLOAT", "unit": "A"},
    )
    correct = CanonicalNode(
        id="opcua://ns=2;s=Current37",
        type="candidate",
        label="Current37",
        attributes={"datatype": "FLOAT", "unit": "A"},
    )
    wrong = CanonicalNode(
        id="opcua://ns=2;s=Current5",
        type="candidate",
        label="Current5",
        attributes={"datatype": "FLOAT", "unit": "A"},
    )

    assert _instance_alignment(source, correct, source.id, correct.id, "", "") == 1.0
    assert _instance_alignment(source, wrong, source.id, wrong.id, "", "") == 0.0
    assert _has_conflicting_instance_ids(source, wrong, source.id, wrong.id, "", "") is True


def test_exact_instance_context_survives_conflicting_rule_and_llm(monkeypatch):
    source_path = "iso15926://class/StateIndicator151"
    wrong_target = "aas://asset-15/submodel/default/element/state/value"
    correct_target = "aas://asset-151/submodel/default/element/state/value"

    class _ISOAdapter:
        def parse(self, _raw):
            return CanonicalModel(
                standard="iso15926",
                nodes=[
                    CanonicalNode(
                        id=source_path,
                        type="class",
                        label="StateIndicator151",
                        attributes={"datatype": "STRING", "description": "state measurement"},
                    )
                ],
                edges=[],
            )

        def serialize(self, _model, mappings):
            return {"mappings": mappings}

        def validate(self, _artifact):
            return {"valid": True, "violations": []}

    class _EqualRetriever:
        def retrieve(self, *_args, **_kwargs):
            return [
                EvidenceItem(
                    id="wrong-state",
                    kind="target_candidate",
                    text="state",
                    score=0.54,
                    payload={
                        "source_node": source_path,
                        "candidate_path": wrong_target,
                        "datatype": "STRING",
                        "unit": "",
                        "score_breakdown": {"lexical": 0.45, "instance_match": 0.5},
                    },
                ),
                EvidenceItem(
                    id="correct-state",
                    kind="target_candidate",
                    text="state",
                    score=0.54,
                    payload={
                        "source_node": source_path,
                        "candidate_path": correct_target,
                        "datatype": "STRING",
                        "unit": "",
                        "score_breakdown": {"lexical": 0.45, "instance_match": 0.5},
                    },
                ),
            ]

    class _WrongRules:
        def apply_rules(self, *_args, **_kwargs):
            return [
                Mapping(
                    source_path=source_path,
                    target_path=wrong_target,
                    mapping_type="approximate",
                    confidence=0.60,
                    rationale="shorter wrong instance selected by rules",
                    evidence=["rule:wrong_instance"],
                )
            ]

    class _WrongLLM:
        def complete_json(self, *_args, **_kwargs):
            return {
                "mappings": [
                    {
                        "source_path": source_path,
                        "target_path": wrong_target,
                        "mapping_type": "equivalent",
                        "transform": None,
                        "confidence": 0.54,
                        "rationale": "plausible but contextually wrong duplicate",
                        "evidence": ["llm:wrong_instance"],
                    }
                ]
            }

    monkeypatch.setattr(
        ranker_mod,
        "ADAPTERS",
        {
            "iso15926": _ISOAdapter(),
            "aas": _Adapter("aas", correct_target, "state", ""),
        },
    )
    pipeline = AdaptiveCandidateRankerPipeline(
        llm=_WrongLLM(),
        retriever=_EqualRetriever(),
        rules=_WrongRules(),
    )
    result = pipeline.run(
        source_standard="iso15926",
        target_standard="aas",
        source_raw="x",
        mode="adaptive_candidate_ranker",
        config=TranslatorConfig(),
        target_candidates=[wrong_target, correct_target],
    )

    assert result.mappings[0].target_path == correct_target
