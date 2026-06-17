from __future__ import annotations

from isynkgr.adapters.aas import AASAdapter
from isynkgr.adapters.iec61499 import IEC61499Adapter
from isynkgr.adapters.ieee1451 import IEEE1451Adapter
from isynkgr.adapters.iso15926 import ISO15926Adapter
from isynkgr.adapters.opcua import OPCUAAdapter
import isynkgr.pipeline.adaptive_candidate_ranker as ranker_mod
from isynkgr.pipeline.adaptive_candidate_ranker import AdaptiveCandidateRankerPipeline, TranslatorConfig
from isynkgr.retrieval.graphrag import GraphRAGRetriever
from isynkgr.rules.engine import RuleEngine


class _NoLLM:
    def complete_json(self, *_args, **_kwargs):
        return {"mappings": []}


def _pipeline() -> AdaptiveCandidateRankerPipeline:
    # Some legacy tests monkeypatch the module-level adapter registry through
    # the hybrid facade; reset it here so these regression tests stay isolated.
    ranker_mod.ADAPTERS = {
        "opcua": OPCUAAdapter(),
        "aas": AASAdapter(),
        "iec61499": IEC61499Adapter(),
        "ieee1451": IEEE1451Adapter(),
        "iso15926": ISO15926Adapter(),
    }
    return AdaptiveCandidateRankerPipeline(llm=_NoLLM(), retriever=GraphRAGRetriever(top_k=5), rules=RuleEngine())


def test_iso15926_adapter_uses_class_namespace_expected_by_benchmark():
    model = ISO15926Adapter().parse({"classes": [{"id": "Class0", "label": "Class0"}], "relations": []})

    assert model.nodes[0].id == "iso15926://class/Class0"


def test_rag_only_gives_high_logical_rank_to_single_iso15926_candidate():
    result = _pipeline().run(
        source_standard="iso15926",
        target_standard="aas",
        source_raw={"classes": [{"id": "Class0", "label": "Class0"}], "relations": []},
        mode="rag_only",
        config=TranslatorConfig(component_flags={"rules": False, "llm": False}),
        target_candidates=["aas://asset-0/submodel/default/element/signal0/value"],
    )

    assert result.mappings[0].source_path == "iso15926://class/Class0"
    assert result.mappings[0].target_path == "aas://asset-0/submodel/default/element/signal0/value"
    assert result.mappings[0].mapping_type.value == "equivalent"
    assert result.mappings[0].confidence >= 0.5


def test_rag_only_uses_instance_alignment_for_generic_ieee1451_channel():
    source = {
        "devices": [
            {
                "id": "Device0",
                "name": "Device0",
                "resources": [
                    {
                        "id": "Res1",
                        "name": "Res1",
                        "function_blocks": [
                            {
                                "id": "FB1",
                                "name": "FB1",
                                "inputs": [{"id": "SetPoint", "name": "SetPoint", "dtype": "FLOAT"}],
                                "outputs": [
                                    {"id": "Pressure0", "name": "Pressure0", "dtype": "FLOAT", "unit": "bar"},
                                    {"id": "PumpState", "name": "PumpState", "dtype": "STRING"},
                                ],
                            }
                        ],
                    }
                ],
            }
        ]
    }
    result = _pipeline().run(
        source_standard="iec61499",
        target_standard="ieee1451",
        source_raw=source,
        mode="rag_only",
        config=TranslatorConfig(component_flags={"rules": False, "llm": False}),
        target_candidates=["ieee1451://teds0/Channel0/value"],
    )

    matched = [m for m in result.mappings if m.target_path == "ieee1451://teds0/Channel0/value"]
    assert len(matched) == 1
    assert matched[0].source_path == "iec61499://Device0/Res1/FB1/Pressure0"
    assert matched[0].confidence >= 0.5


def test_ieee1451_channel_is_not_treated_as_teds_equipment_label():
    source = {
        "teds": [
            {
                "id": "teds0",
                "name": "TEDS0",
                "channels": [
                    {"id": "Channel0", "name": "Measurement", "dtype": "FLOAT", "unit": "bar", "range": {"min": 0, "max": 10}},
                    {"id": "Channel1", "name": "PumpState", "dtype": "STRING"},
                ],
            }
        ]
    }
    result = _pipeline().run(
        source_standard="ieee1451",
        target_standard="iec61499",
        source_raw=source,
        mode="rag_only",
        config=TranslatorConfig(component_flags={"rules": False, "llm": False}),
        target_candidates=["iec61499://Device0/Res1/FB1/Pressure0"],
    )

    matched = [m for m in result.mappings if m.target_path == "iec61499://Device0/Res1/FB1/Pressure0"]
    assert len(matched) == 1
    assert matched[0].source_path == "ieee1451://teds0/Channel0/value"
    assert matched[0].confidence >= 0.5


def test_llm_only_fallback_ranks_aas_instance_against_matching_opcua_instance():
    source = {
        "assetAdministrationShells": [
            {"id": "asset-1", "idShort": "Asset1", "submodels": [{"keys": [{"value": "sm-1"}]}]},
        ],
        "submodels": [
            {
                "id": "sm-1",
                "idShort": "SM1",
                "submodelElements": [
                    {"idShort": "pressure", "modelType": "Property", "valueType": "FLOAT", "value": 1.0},
                ],
            }
        ],
    }
    result = _pipeline().run(
        source_standard="aas",
        target_standard="opcua",
        source_raw=source,
        mode="llm_only",
        config=TranslatorConfig(component_flags={"rules": False, "retrieval": False}),
        target_candidates=["opcua://ns=2;s=Pressure0", "opcua://ns=2;s=Pressure1"],
    )

    matched = [m for m in result.mappings if m.source_path == "aas://sm-1/submodel/default/element/pressure"]
    assert len(matched) == 1
    assert matched[0].target_path == "opcua://ns=2;s=Pressure1"
    assert matched[0].confidence >= 0.5
