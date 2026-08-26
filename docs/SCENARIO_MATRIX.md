# CRASM Scenario Matrix

CRASM uses publication-facing method names while retaining stable internal scenario IDs for compatibility with historical benchmark artifacts.

## Publication-facing configurations

| Public configuration | Runtime alias | Stable internal ID | Rules | Retrieval | Role interpreter | Model | Purpose |
|---|---|---|---:|---:|---:|---:|---|
| **CRASM-Gate** | `crasm_gate` | `full_framework` | ✅ | ✅ | ✅ | ✅, gated | complete selectively model-assisted framework |
| **CRASM** | `crasm` | `agentic_interpreter` | ✅ | ✅ | ✅ | ❌ | deterministic proposed method |
| **CRASM w/o Role Interpreter** | `crasm_no_role` | `ablation_no_llm` | ✅ | ✅ | ❌ | ❌ | isolate role-aware interpretation |
| **CRASM w/o Rules** | `crasm_no_rules` | `ablation_no_rules` | ❌ | ✅ | ✅ | ❌ | isolate rule contribution |
| **CRASM w/o Retrieval** | `crasm_no_retrieval` | `ablation_no_retrieval` | ✅ | ❌ | ✅ | ❌ | isolate retrieval contribution |
| **LLM-only** | `llm_only` | `llm_only` | ❌ | ❌ | ❌ | ✅ | bounded generative baseline |
| **RAG-only** | `rag_only` | `rag_only` | ❌ | ✅ | ❌ | ❌ | retrieval baseline |
| **Embedding Similarity** | `embedding_only` | `embedding_similarity` | ❌ | ✅ | ❌ | ❌ | similarity baseline |
| **Semantic Graph Calibrated** | `semantic_graph_calibrated` | `semantic_graph_calibrated` | ✅ | ✅ | ❌ | ❌ | calibrated semantic baseline |
| **Rules-only** | `rule_only` | `rule_based_only` | ✅ | ❌ | ❌ | ❌ | deterministic rule baseline |

## CRASM-Gate is not “CRASM plus an always-on LLM”

The model branch is selective. The deterministic CRASM stack first constructs and ranks candidates. A model call is permitted only when the confidence/margin policy indicates uncertainty or when deterministic evidence sources disagree. The returned decision remains candidate-constrained and must pass deterministic validation.

For paper tables, report **model invocation rate** and **latency** alongside mapping quality so the effect of the gate is visible.

## Clean ablation contract

Previously, `ablation_no_rules` and `ablation_no_retrieval` did not explicitly retain the role-aware interpreter. That meant those configurations could remove more than the component named by the ablation.

The CRASM experiment contract now keeps the role interpreter enabled in both ablations and disables the model, so the comparison is against the deterministic CRASM core. Only **CRASM w/o Role Interpreter** removes destination/origin interpretation and feedback repair.

This change improves component attribution, but it also means historical ablation numbers are not directly comparable with results generated after this refactor. Re-run the canonical benchmark before updating paper tables.

## Public aliases

Preferred aliases accepted by the single-scenario runner:

- `crasm` → `agentic_interpreter`
- `crasm_gate` or `crasm-gate` → `full_framework`
- `crasm_no_role` → `ablation_no_llm`
- `crasm_no_rules` → `ablation_no_rules`
- `crasm_no_retrieval` → `ablation_no_retrieval`

## Deprecated aliases

The following names remain accepted for reproducibility but should not appear in new commands, figures, or paper text:

- `crasm_llm` → `crasm_gate`
- `crasm+llm` → `crasm_gate`
- `baseline` → `rule_based_only`
- `ablation_no_graphrag` → `ablation_no_retrieval`
- `ablation_no_parallel` → `rag_only`
- `ablation_no_community` → `embedding_similarity`

Stable historical IDs such as `full_framework` and `agentic_interpreter` remain in the compatibility layer and frozen artifacts.

See [`NOMENCLATURE.md`](NOMENCLATURE.md) for the complete naming contract.
