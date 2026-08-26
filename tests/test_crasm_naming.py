from __future__ import annotations

from benchmark.scenarios import COMPONENT_FLAGS, resolve_scenario_name, scenario_label
from crasm import CRASM_GATE_MODE, CRASM_MODE, PUBLIC_MODES
from isynkgr.pipeline.adaptive_candidate_ranker import TranslatorConfig
from isynkgr.translator import Translator


def test_public_crasm_scenario_names_resolve_to_stable_internal_ids():
    assert resolve_scenario_name("crasm") == ("agentic_interpreter", False)
    assert resolve_scenario_name("crasm_gate") == ("full_framework", False)
    assert resolve_scenario_name("crasm-gate") == ("full_framework", False)
    assert resolve_scenario_name("crasm_no_role") == ("ablation_no_llm", False)
    assert resolve_scenario_name("crasm_no_rules") == ("ablation_no_rules", False)
    assert resolve_scenario_name("crasm_no_retrieval") == ("ablation_no_retrieval", False)


def test_old_crasm_llm_aliases_are_deprecated():
    assert resolve_scenario_name("crasm_llm") == ("full_framework", True)
    assert resolve_scenario_name("crasm+llm") == ("full_framework", True)


def test_publication_labels_use_crasm_gate_terminology():
    assert scenario_label("full_framework") == "CRASM-Gate"
    assert scenario_label("crasm_gate") == "CRASM-Gate"
    assert scenario_label("agentic_interpreter") == "CRASM"
    assert scenario_label("ablation_no_llm") == "CRASM w/o Role Interpreter"


def test_public_mode_constants_are_stable():
    assert CRASM_MODE == "crasm"
    assert CRASM_GATE_MODE == "crasm_gate"
    assert PUBLIC_MODES == ("crasm", "crasm_gate")


def test_clean_crasm_ablations_retain_role_interpreter():
    no_rules = COMPONENT_FLAGS["ablation_no_rules"]
    assert no_rules["rules"] is False
    assert no_rules["retrieval"] is True
    assert no_rules["llm"] is False
    assert no_rules["agentic_interpreter"] is True
    assert no_rules["feedback_repair"] is True

    no_retrieval = COMPONENT_FLAGS["ablation_no_retrieval"]
    assert no_retrieval["rules"] is True
    assert no_retrieval["retrieval"] is False
    assert no_retrieval["llm"] is False
    assert no_retrieval["agentic_interpreter"] is True
    assert no_retrieval["feedback_repair"] is True


def test_role_interpreter_ablation_removes_only_interpretation_stack_from_crasm_core():
    no_role = COMPONENT_FLAGS["ablation_no_llm"]
    assert no_role["rules"] is True
    assert no_role["retrieval"] is True
    assert no_role["llm"] is False
    assert no_role["agentic_interpreter"] is False
    assert no_role["feedback_repair"] is False


def test_translator_exposes_crasm_as_deterministic_public_mode():
    cfg = TranslatorConfig()
    mode, resolved_cfg = Translator._resolve_mode("crasm", cfg)
    assert mode == "agentic_interpreter"
    assert resolved_cfg is cfg


def test_translator_exposes_crasm_gate_with_interpreter_enabled():
    cfg = TranslatorConfig(component_flags={})
    mode, resolved_cfg = Translator._resolve_mode("crasm_gate", cfg)
    assert mode == "adaptive_candidate_ranker"
    assert resolved_cfg.component_flags["agentic_interpreter"] is True
    assert resolved_cfg.component_flags["feedback_repair"] is True
    assert resolved_cfg.component_flags["llm"] is True
