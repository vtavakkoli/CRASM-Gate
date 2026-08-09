# Review Response Matrix

This document maps the main external-review concerns to concrete changes in the revised repository and IEEE manuscript.

## Reviewer concern 1: “The LLM appears to own the core mapping loop”

**Change:** The architecture and paper now separate deterministic and predictive ownership explicitly. Parsing, candidate construction, retrieval, rules, semantic/context scoring, validation, and final selection are deterministic. The LLM is a gated disambiguation stage invoked only for low confidence, small top-two margin, or rules/retrieval disagreement.

**Evidence in repository:**

- `benchmark/scenarios.py`
- `isynkgr/pipeline/adaptive_candidate_ranker.py`
- `docs/SCIENTIFIC_SCOPE.md`
- IEEE paper: “Deterministic Versus Predictive Responsibilities”

## Reviewer concern 2: “Who produces the candidates/evidence?”

**Change:** Candidate provenance is now described as part of the task definition. The canonical benchmark harness builds an opaque target universe and controlled per-sample candidate sets. Retrieval ranks evidence within this universe. The paper no longer implies unrestricted target-schema discovery.

**Evidence in repository:**

- `benchmark/full_workflow.py::_select_challenge_candidates`
- `benchmark/full_workflow.py::_build_pair_dataset`
- `docs/SCIENTIFIC_SCOPE.md`

## Reviewer concern 3: “What is feedback and how does it improve the next iteration?”

**Change:** The revision loop is documented as a concrete control mechanism. Invalid, weak, ambiguous, or origin-only candidates can be rejected. The deterministic agentic interpreter produces explicit feedback such as destination-context match and origin-context rejection; validation feedback can trigger re-ranking/revision rather than unconditional acceptance.

**Evidence in repository:**

- `AgenticMappingInterpreter`
- `agentic_trace` and `decision_log` metadata
- revised architecture/loop figures in `paper/figures/`

## Reviewer concern 4: “Results are opaque; deterministic vs predictive execution is unclear”

**Change:** A 10-configuration benchmark now includes `agentic_interpreter`, a no-generative-LLM interpretation configuration. It reaches almost the same aggregate F1 as the full framework, making component attribution substantially clearer.

Current headline comparison:

| Configuration | F1 | Mean latency |
|---|---:|---:|
| full framework | 0.994 | 19.579 s/sample |
| deterministic agentic interpreter | 0.993 | 0.082 s/sample |
| LLM only | 0.526 | 30.740 s/sample |

The revised conclusion is deliberately narrower: strong performance requires explicit interpretation + structural validation; a generative LLM is optional and insufficient in isolation.

## Reviewer concern 5: “AAS and OPC UA are generic data schemas; transformation matters”

**Change:** The paper now states that the current benchmark evaluates role/path-level structural admissibility, not complete executable schema transformation. The limitation is explicit and a concrete future experiment is proposed: instantiate target object/reference structures and validate them against NodeSets/AAS submodel templates.

**Evidence:** `docs/SCIENTIFIC_SCOPE.md`, section “AAS ↔ OPC UA scope”.

## Reviewer concern 6: “Which parts of ISO 15926 are used?”

**Change:** The repository and paper now state the exact limitation. `isynkgr/adapters/iso15926.py` is a lightweight class/relation projection. It is not normative ISO 15926-2 ingestion and does not use the ISO 15926-4 RDL. The paper labels the direction `ISO15926-style → AAS` to avoid overstating standards coverage.

## Reviewer concern 7: page-limit / venue format

**Change:** A new IEEEtran manuscript is provided under `paper/`. The current compiled draft is seven IEEE conference pages, leaving room for venue-specific metadata or a limited additional experiment depending on the target venue.

## Additional scientific corrections

- Results are updated from 9 to **10 configurations** and from 12,960 to **14,400 sample-level evaluations**.
- The deterministic `agentic_interpreter` is now reported separately.
- Current difficulty-level results are regenerated from the supplied CSV artifacts.
- The manuscript clarifies that reported SD is across pair-level F1 values in the supplied aggregate artifact, not repeated-seed statistical uncertainty.
- Threats to validity now explicitly discuss synthetic/semi-synthetic data, candidate-constrained evaluation, standards-scope limitations, and the meaning of structural validity.
