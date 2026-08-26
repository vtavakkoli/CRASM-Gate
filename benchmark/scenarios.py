from __future__ import annotations

from dataclasses import dataclass

# Internal scenario IDs are intentionally kept stable because historical benchmark
# artifacts, result directories, and paper snapshots use these names.  CRASM is the
# public/scientific naming introduced on top of those stable IDs.
CANONICAL_SCENARIOS: tuple[str, ...] = (
    "full_framework",
    "rule_based_only",
    "llm_only",
    "rag_only",
    "embedding_similarity",
    "semantic_graph_calibrated",
    "ablation_no_rules",
    "ablation_no_retrieval",
    "ablation_no_llm",
    "agentic_interpreter",
)

SCENARIO_LABELS: dict[str, str] = {
    "full_framework": "CRASM+LLM",
    "agentic_interpreter": "CRASM",
    "ablation_no_rules": "CRASM w/o Rules",
    "ablation_no_retrieval": "CRASM w/o Retrieval",
    "ablation_no_llm": "CRASM w/o Role Interpreter",
    "llm_only": "LLM-only",
    "rag_only": "RAG-only",
    "embedding_similarity": "Embedding Similarity",
    "semantic_graph_calibrated": "Semantic Graph Calibrated",
    "rule_based_only": "Rules-only",
}

# Public names accepted by the single-scenario runner.  They resolve to the stable
# internal IDs above so old artifacts remain reproducible.
PUBLIC_SCENARIO_ALIASES: dict[str, str] = {
    "crasm_llm": "full_framework",
    "crasm+llm": "full_framework",
    "crasm": "agentic_interpreter",
    "crasm_no_role": "ablation_no_llm",
    "crasm_no_rules": "ablation_no_rules",
    "crasm_no_retrieval": "ablation_no_retrieval",
}

DEPRECATED_SCENARIO_ALIASES: dict[str, str] = {
    "baseline": "rule_based_only",
    "ablation_no_graphrag": "ablation_no_retrieval",
    "ablation_no_parallel": "rag_only",
    "ablation_no_community": "embedding_similarity",
    "ablation_no_reasoning": "ablation_no_llm",
    "ablation_no_graph_expansion": "full_framework",
    "ablation_no_reasoning_prompt": "ablation_no_llm",
    "ablation_no_community_filter": "full_framework",
    "ablation_no_parallel_retrieval": "full_framework",
}

# IMPORTANT: CRASM ablations preserve the role-aware interpreter unless the
# ablation explicitly removes it.  This makes no-rules and no-retrieval comparisons
# attributable to the named component instead of silently removing the strongest
# deterministic interpretation mechanism at the same time.
COMPONENT_FLAGS: dict[str, dict[str, bool]] = {
    "full_framework": {
        "postprocess_snap": False,
        "agentic_interpreter": True,
        "feedback_repair": True,
        "llm": True,
    },
    "agentic_interpreter": {
        "llm": False,
        "agentic_interpreter": True,
        "feedback_repair": True,
    },
    "ablation_no_rules": {
        "rules": False,
        "retrieval": True,
        "llm": False,
        "agentic_interpreter": True,
        "feedback_repair": True,
    },
    "ablation_no_retrieval": {
        "rules": True,
        "retrieval": False,
        "llm": False,
        "agentic_interpreter": True,
        "feedback_repair": True,
    },
    "ablation_no_llm": {
        "rules": True,
        "retrieval": True,
        "llm": False,
        "agentic_interpreter": False,
        "feedback_repair": False,
    },
    "rule_based_only": {
        "retrieval": False,
        "llm": False,
        "adaptive_selection": False,
        "agentic_interpreter": False,
        "feedback_repair": False,
    },
    "llm_only": {
        "rules": False,
        "retrieval": False,
        "agentic_interpreter": False,
        "feedback_repair": False,
    },
    "rag_only": {
        "rules": False,
        "llm": False,
        "agentic_interpreter": False,
        "feedback_repair": False,
    },
    "embedding_similarity": {
        "rules": False,
        "llm": False,
        "adaptive_selection": False,
        "agentic_interpreter": False,
        "feedback_repair": False,
    },
    "semantic_graph_calibrated": {
        "rules": True,
        "retrieval": True,
        "llm": False,
        "adaptive_selection": True,
        "agentic_interpreter": False,
        "feedback_repair": False,
    },
}


@dataclass(frozen=True)
class ScenarioRuntime:
    name: str
    mode: str
    component_flags: dict[str, bool]


SCENARIO_RUNTIME: dict[str, ScenarioRuntime] = {
    "full_framework": ScenarioRuntime("full_framework", "adaptive_candidate_ranker", COMPONENT_FLAGS["full_framework"]),
    "rule_based_only": ScenarioRuntime("rule_based_only", "rule_only", COMPONENT_FLAGS["rule_based_only"]),
    "llm_only": ScenarioRuntime("llm_only", "llm_only", COMPONENT_FLAGS["llm_only"]),
    "rag_only": ScenarioRuntime("rag_only", "rag_only", COMPONENT_FLAGS["rag_only"]),
    "embedding_similarity": ScenarioRuntime("embedding_similarity", "embedding_only", COMPONENT_FLAGS["embedding_similarity"]),
    "semantic_graph_calibrated": ScenarioRuntime(
        "semantic_graph_calibrated", "semantic_graph_calibrated", COMPONENT_FLAGS["semantic_graph_calibrated"]
    ),
    "ablation_no_rules": ScenarioRuntime("ablation_no_rules", "adaptive_candidate_ranker", COMPONENT_FLAGS["ablation_no_rules"]),
    "ablation_no_retrieval": ScenarioRuntime(
        "ablation_no_retrieval", "adaptive_candidate_ranker", COMPONENT_FLAGS["ablation_no_retrieval"]
    ),
    "ablation_no_llm": ScenarioRuntime("ablation_no_llm", "adaptive_candidate_ranker", COMPONENT_FLAGS["ablation_no_llm"]),
    "agentic_interpreter": ScenarioRuntime("agentic_interpreter", "agentic_interpreter", COMPONENT_FLAGS["agentic_interpreter"]),
}


def scenario_label(name: str) -> str:
    """Return the publication-facing label for an internal or public scenario name."""

    internal = PUBLIC_SCENARIO_ALIASES.get(str(name).strip(), str(name).strip())
    internal = DEPRECATED_SCENARIO_ALIASES.get(internal, internal)
    return SCENARIO_LABELS.get(internal, internal)


def resolve_scenario_name(name: str) -> tuple[str, bool]:
    lowered = str(name).strip()
    if lowered in SCENARIO_RUNTIME:
        return lowered, False
    public = PUBLIC_SCENARIO_ALIASES.get(lowered)
    if public:
        return public, False
    mapped = DEPRECATED_SCENARIO_ALIASES.get(lowered)
    if mapped:
        return mapped, True
    valid = ", ".join((*PUBLIC_SCENARIO_ALIASES.keys(), *CANONICAL_SCENARIOS))
    raise ValueError(f"Unknown scenario '{name}'. Valid scenarios: {valid}")
