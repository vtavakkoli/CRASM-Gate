# Baselines and Comparison Methods

The benchmark separates the **proposed methods** from comparison baselines.

## Proposed methods

- **CRASM** — deterministic Constraint- and Role-Aware Semantic Mapping.
- **CRASM-Gate** — complete selectively model-assisted framework built on CRASM.

## Internal baselines

- **LLM-only** — bounded model baseline without CRASM retrieval/rules/role interpretation;
- **RAG-only** — retrieval-only baseline;
- **Rules-only** — standard-specific rule baseline;
- **Embedding Similarity** — similarity/retrieval baseline;
- **Semantic Graph Calibrated** — deterministic calibrated semantic-graph comparison model.

## External baselines

The research pipeline supports:

- AgreementMakerLight (AML);
- LogMap.

External matchers are invoked only when explicitly configured. Missing binaries are reported as unavailable/skipped rather than silently replaced.

Historical implementation strategy IDs such as `adaptive_candidate_ranker`, `agentic_interpreter`, and `graph_only` are not publication-facing baseline names. See [`NOMENCLATURE.md`](NOMENCLATURE.md).
