# Scientific Scope and Claim Boundaries

This document defines exactly what Agentic-ISynKGR evaluates and what it does **not** claim. It is intentionally reviewer-facing.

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

## 3. Deterministic and predictive components

The implementation separates responsibilities:

| Component | Type | Main responsibility |
|---|---|---|
| Standard adapters | deterministic | parse source models to canonical nodes/edges |
| Task normalization | deterministic | canonical paths and metadata |
| Candidate generation in benchmark harness | deterministic | controlled target set |
| Retrieval | deterministic | bounded evidence/ranking |
| Rule engine | deterministic | standard-specific constraints/support |
| Semantic graph calibrator | deterministic | confidence-calibrated semantic features |
| Agentic mapping interpreter | deterministic | destination/origin context and role interpretation |
| LLM | predictive, gated | uncertainty/disagreement resolution among bounded candidates |
| Validation | deterministic | contract/path/type/unit/ambiguity checks |
| Final selection | deterministic | valid mapping or `no_match` |

The LLM is therefore not the owner of the mapping lifecycle and is not permitted to freely create new target paths.

## 4. Meaning of the deterministic `agentic_interpreter`

`agentic_interpreter` is the main scientific control for the question: **Does high benchmark performance require a generative LLM?**

It uses no LLM call. It interprets explicit destination/origin context and combines this with signal family, datatype, unit, measurement role, retrieval, rules, ambiguity checks, and feedback repair.

The current benchmark result is approximately 0.993 F1 for `agentic_interpreter` versus 0.994 for the full framework. This supports a narrower and more defensible conclusion: the difficult cases require a semantic interpretation mechanism and structural control, while a generative LLM is optional rather than universally required.

`ablation_no_llm` is not the same control: by design it disables the LLM-related behavior **and** agentic interpretation/feedback repair.

## 5. AAS ↔ OPC UA scope

AAS and OPC UA are generic information-modeling frameworks. The current benchmark checks mapping/path-level properties such as:

- measurement/property role preservation;
- parent/context compatibility;
- datatype compatibility;
- engineering-unit compatibility;
- target-path admissibility under implemented constraints.

It does **not** yet synthesize and validate a complete executable AAS-to-OPC-UA transformation containing all objects, references, namespaces, semantic identifiers, companion-specification rules, or complete AAS submodel-template semantics.

A future structural-transformation benchmark should instantiate target models and validate them against concrete OPC UA NodeSets and AAS templates.

## 6. ISO 15926 scope

The repository adapter in `isynkgr/adapters/iso15926.py` is a lightweight JSON class/relation projection. It creates `ClassOfIndividual`-style canonical nodes and typed relations.

It does **not** implement normative ingestion/conformance for ISO 15926-2, nor does it load/evaluate the ISO 15926-4 Reference Data Library. Results involving this adapter must therefore be described as **ISO 15926-style benchmark mappings**, not ISO 15926 conformance results.

## 7. Meaning of validity = 1.000

`validity_pass_rate` reports compliance with the validators implemented in this repository. It does not imply universal engineering adequacy, full standards conformance, or correctness for every industrial deployment.

## 8. Data and external-validity limitations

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
