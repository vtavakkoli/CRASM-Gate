from __future__ import annotations

from benchmark.full_workflow import _select_challenge_candidates
from benchmark.scenarios import COMPONENT_FLAGS, SCENARIO_RUNTIME, scenario_label


def _record(
    *,
    index: int,
    target_id: str,
    signal: str = "temperature",
    difficulty: str = "hard",
    destination: str = "zoneaaa",
    origin: str = "zonebbb",
) -> dict:
    return {
        "index": index,
        "record": {},
        "signal": signal,
        "dtype": "FLOAT",
        "unit": "C",
        "difficulty": difficulty,
        "destination_context": destination,
        "origin_context": origin,
        "target_id": target_id,
    }


def test_crasm_is_deterministic_no_model_control() -> None:
    # Stable internal ID retained for artifact compatibility.
    flags = COMPONENT_FLAGS["agentic_interpreter"]
    assert scenario_label("agentic_interpreter") == "CRASM"
    assert flags["llm"] is False
    assert flags["agentic_interpreter"] is True
    assert flags["feedback_repair"] is True
    assert SCENARIO_RUNTIME["agentic_interpreter"].mode == "agentic_interpreter"


def test_crasm_without_role_interpreter_is_distinct_from_crasm() -> None:
    # Stable historical ID `ablation_no_llm` now labels the no-role CRASM ablation.
    flags = COMPONENT_FLAGS["ablation_no_llm"]
    assert scenario_label("ablation_no_llm") == "CRASM w/o Role Interpreter"
    assert flags["llm"] is False
    assert flags["agentic_interpreter"] is False
    assert flags["feedback_repair"] is False


def test_crasm_gate_keeps_role_interpretation_and_gated_model_assistance() -> None:
    flags = COMPONENT_FLAGS["full_framework"]
    assert scenario_label("full_framework") == "CRASM-Gate"
    assert flags["llm"] is True
    assert flags["agentic_interpreter"] is True
    assert flags["feedback_repair"] is True


def test_candidate_order_does_not_put_gold_first() -> None:
    gold = _record(index=0, target_id="opcua://gold", difficulty="easy")
    prepared = [
        gold,
        _record(index=1, target_id="opcua://d1", signal="pressure", difficulty="easy", destination="zoneaac"),
        _record(index=2, target_id="opcua://d2", signal="flow", difficulty="easy", destination="zoneaad"),
        _record(index=3, target_id="opcua://d3", signal="speed", difficulty="easy", destination="zoneaae"),
        _record(index=4, target_id="opcua://d4", signal="state", difficulty="easy", destination="zoneaaf"),
        _record(index=5, target_id="opcua://d5", signal="vibration", difficulty="easy", destination="zoneaag"),
    ]
    candidates = _select_challenge_candidates(gold, prepared)
    assert "opcua://gold" in candidates
    assert candidates[0] != "opcua://gold"
    assert len(candidates) == 5


def test_hard_candidates_include_origin_context_decoy() -> None:
    gold = _record(index=0, target_id="opcua://gold", difficulty="hard", destination="zoneaaa", origin="zonebbb")
    origin_decoy = _record(
        index=1,
        target_id="opcua://origin-decoy",
        difficulty="hard",
        destination="zonebbb",
        origin="zoneccc",
    )
    distractors = [
        _record(index=i, target_id=f"opcua://d{i}", difficulty="hard", destination=f"zone{i:03d}", origin="zonezzz")
        for i in range(2, 20)
    ]
    candidates = _select_challenge_candidates(gold, [gold, origin_decoy, *distractors])
    assert "opcua://gold" in candidates
    assert "opcua://origin-decoy" in candidates
    assert candidates[0] != "opcua://gold"
    assert len(candidates) == 13
