# Scientific Scope and Claim Boundaries

This document defines exactly what **CRASM** and **CRASM-Gate** evaluate and what they do **not** claim. It is intentionally reviewer-facing.

## 1. Task definition

The current benchmark is **candidate-constrained cross-standard mapping**.

For each source element, the system receives:

1. a source artifact parsed by the corresponding standard adapter;
2. a target standard;
3. an explicit candidate target set;
4. bounded evidence retrieved/ranked from that candidate universe.

The system must choose the best valid candidate or return `no_match`.

This is not the same as unrestricted ontology/schema discovery. Candidate-universe discovery from arbitrary repositories is a separate problem and is not part of the headline F1 result.

## 2. Where candidates come from

The canonical benchmark generator constructs an opaque target universe for each directed pair. Per-sample candidate sets are then formed with controlled hard negatives:

- easy: 5 candidates;
- medium: 9 candidates, including same-signal distractors;
- hard: 13 candidates, including same-signal distractors and an origin-context decoy.

Candidate order is deterministically shuffled. If the reference candidate lands in the first position, it is moved away from that position so first-candidate selection cannot solve the benchmark.

The canonical full workflow writes `target_candidates.jsonl` explicitly for each pair. `ALLOW_TARGET_HINTS` is disabled by default in reported runs.

## 3. Component responsibilities

| Component | Type | Main responsibility |
|---|---|---|
| Standard adapters | deterministic | parse source models to canonical nodes/edges |
| Task normalization | deterministic | canonical paths and metadata |
| Candidate generation in benchmark harness | deterministic | controlled target set |
| Retrieval | deterministic | bounded evidence/ranking |
| Rule engine | deterministic | standard-specific constraints/support |
| Semantic/context scoring | deterministic | combine lexical, datatype, unit, path, signal and instance evidence |
| Role-aware mapping interpreter | deterministic | distinguish required destination context from source/origin context |
| Confidence/disagreement gate | deterministic | decide whether model assistance is required |
| Model assistance | predictive, gated | optional uncertainty/disagreement resolution among bounded candidates |
| Validation | deterministic | contract/path/type/unit/ambiguity checks |
| Final selection | deterministic | valid mapping or `no_match` |

The language model is therefore not the owner of the mapping lifecycle and is not permitted to freely create target paths.

## 4. CRASM versus CRASM-Gate

**CRASM** is the deterministic proposed method. It combines retrieval, rules, semantic/context ranking, role-aware destination/origin interpretation, ambiguity handling, feedback repair, and deterministic validation without generative-model calls.

**CRASM-Gate** is the complete selectively model-assisted framework. It retains the same deterministic CRASM stack and invokes a candidate-constrained model only when confidence is insufficient or deterministic evidence sources disagree. Model output is subsequently normalized and deterministically validated.

Historical identifiers are retained only for artifact compatibility:

- `agentic_interpreter` = **CRASM**;
- `full_framework` = **CRASM-Gate**;
- `crasm_llm` / `crasm+llm` = deprecated aliases for `crasm_gate`.

The naming is deliberate: the system does not require an autonomous agent or an unconstrained generative controller. The central contribution is constraint- and role-aware semantic mapping, with selective model assistance as a separately measurable extension.

## 5. Ablation interpretation

Ablations should remove one mechanism at a time.

The CRASM ablation contract is:

- **CRASM w/o Role Interpreter**: rules + retrieval, but no role-aware destination/origin interpretation and no feedback repair;
- **CRASM w/o Rules**: retrieval + role interpreter, no rules, no model;
- **CRASM w/o Retrieval**: rules + role interpreter, no retrieval, no model.

The stable historical IDs remain `ablation_no_llm`, `ablation_no_rules`, and `ablation_no_retrieval`, respectively.

`ablation_no_llm` should not be described as the clean no-model control because **CRASM itself is already the clean deterministic/no-generative-model method**.

The no-rules and no-retrieval semantics were corrected to retain role interpretation. New ablation claims must therefore be generated from a fresh benchmark run rather than copied from older result snapshots.

## 6. What CRASM-Gate adds scientifically

CRASM-Gate should be evaluated as a **selective escalation policy**, not merely as “CRASM plus an LLM.” Relevant measurements therefore include:

- mapping precision/recall/F1;
- validity pass rate;
- model invocation rate;
- latency and token usage for invoked cases;
- quality on the subset routed through the gate;
- disagreement/error categories before and after model assistance.

A useful result may be that CRASM and CRASM-Gate have nearly identical mapping quality while CRASM-Gate resolves a small number of otherwise ambiguous cases. Such a result supports selective model use; it should not be inflated into a claim that the model is necessary for all mappings.

## 7. AAS ↔ OPC UA scope

AAS and OPC UA are generic information-modeling frameworks. The current benchmark checks mapping/path-level properties such as:

- measurement/property role preservation;
- parent/context compatibility;
- datatype compatibility;
- engineering-unit compatibility;
- target-path admissibility under implemented constraints.

It does **not** yet synthesize and validate a complete executable AAS-to-OPC-UA transformation containing all objects, references, namespaces, semantic identifiers, companion-specification rules, or complete AAS submodel-template semantics.

A future structural-transformation benchmark should instantiate target models and validate them against concrete OPC UA NodeSets and AAS templates.

## 8. ISO 15926 scope

The repository adapter in `isynkgr/adapters/iso15926.py` is a lightweight JSON class/relation projection. It creates `ClassOfIndividual`-style canonical nodes and typed relations.

It does **not** implement normative ingestion/conformance for ISO 15926-2, nor does it load/evaluate the ISO 15926-4 Reference Data Library. Results involving this adapter must therefore be described as **ISO 15926-style benchmark mappings**, not ISO 15926 conformance results.

## 9. Meaning of validity = 1.000

`validity_pass_rate` reports compliance with the validators implemented in this repository. It does not imply universal engineering adequacy, full standards conformance, or correctness for every industrial deployment.

## 10. Data and external-validity limitations

The current challenge set is controlled and synthetic/semi-synthetic. It is useful for component attribution and reproducibility, but real-world validation should add:

- vendor-specific companion specifications;
- large live engineering repositories;
- incomplete/inconsistent metadata;
- multilingual labels and descriptions;
- legacy naming conventions;
- independently created expert gold mappings;
- inter-annotator agreement;
- multiple independent random seeds.

These limitations are part of the research claim, not hidden assumptions.

See [`NOMENCLATURE.md`](NOMENCLATURE.md) for the publication-facing naming contract.
