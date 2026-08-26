# CRASM Scenario Matrix

CRASM uses publication-facing method names while retaining stable internal scenario IDs for compatibility with historical benchmark artifacts.

## Publication-facing configurations

| Public configuration | Stable internal ID | Rules | Retrieval | Role interpreter | LLM | Purpose |
|---|---|---:|---:|---:|---:|---|
| **CRASM+LLM** | `full_framework` | ✅ | ✅ | ✅ | ✅, gated | complete proposed framework |
| **CRASM** | `agentic_interpreter` | ✅ | ✅ | ✅ | ❌ | deterministic proposed method |
| **CRASM w/o Role Interpreter** | `ablation_no_llm` | ✅ | ✅ | ❌ | ❌ | isolate role-aware interpretation |
| **CRASM w/o Rules** | `ablation_no_rules` | ❌ | ✅ | ✅ | ❌ | isolate rule contribution |
| **CRASM w/o Retrieval** | `ablation_no_retrieval` | ✅ | ❌ | ✅ | ❌ | isolate retrieval contribution |
| **LLM-only** | `llm_only` | ❌ | ❌ | ❌ | ✅ | bounded generative baseline |
| **RAG-only** | `rag_only` | ❌ | ✅ | ❌ | ❌ | retrieval baseline |
| **Embedding Similarity** | `embedding_similarity` | ❌ | ✅ | ❌ | ❌ | similarity baseline |
| **Semantic Graph Calibrated** | `semantic_graph_calibrated` | ✅ | ✅ | ❌ | ❌ | calibrated semantic baseline |
| **Rules-only** | `rule_based_only` | ✅ | ❌ | ❌ | ❌ | deterministic rule baseline |

## Why the ablations changed

Previously, `ablation_no_rules` and `ablation_no_retrieval` did not explicitly enable the role-aware interpreter. That meant those configurations could remove more than the component named by the ablation.

The CRASM experiment contract now keeps the role interpreter enabled in both ablations and disables the LLM, so the comparison is against the deterministic CRASM core. Only **CRASM w/o Role Interpreter** removes destination/origin interpretation and feedback repair.

This change improves component attribution, but it also means historical ablation numbers are not directly comparable with results generated after this refactor. Re-run the canonical benchmark before updating paper tables.

## Public aliases

The single-scenario runner accepts:

- `crasm` → `agentic_interpreter`
- `crasm_llm` or `crasm+llm` → `full_framework`
- `crasm_no_role` → `ablation_no_llm`
- `crasm_no_rules` → `ablation_no_rules`
- `crasm_no_retrieval` → `ablation_no_retrieval`

The stable internal IDs remain available so frozen result paths and previous scripts continue to resolve.

## Older deprecated aliases

Additional historical aliases are still accepted by `benchmark.run` with a deprecation warning, including `baseline`, `ablation_no_graphrag`, `ablation_no_parallel`, and `ablation_no_community`.
