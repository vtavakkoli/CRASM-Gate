# Agentic-ISynKGR

**Constraint-aware agentic semantic integration across industrial standards**

Agentic-ISynKGR is a research framework and reproducible benchmark for **candidate-constrained cross-standard industrial mapping** across OPC UA, Asset Administration Shell (AAS), IEEE 1451, IEC 61499, and an ISO 15926-style class/relation projection.

The central design goal is to separate semantic interpretation from structural control. The framework combines bounded retrieval, semantic/context scoring, standard-specific rules, deterministic validation, feedback repair, and an optional LLM disambiguation path. The LLM is **not** allowed to invent arbitrary target paths and is not required for every mapping decision.

> **Scientific scope:** the current benchmark evaluates selection and validation within an explicit target-candidate set. It does not claim unrestricted target-schema discovery, full AAS↔OPC UA executable transformation, or normative ISO 15926-2 / ISO 15926-4 conformance. See [`docs/SCIENTIFIC_SCOPE.md`](docs/SCIENTIFIC_SCOPE.md).

## Why this revision matters

The repository was revised after external review to make the scientific claims more auditable:

- deterministic stages and predictive LLM behavior are documented separately;
- candidate-set provenance is explicit;
- the feedback/revision loop is described and traced;
- a **deterministic `agentic_interpreter`** configuration isolates the value of semantic-role/context interpretation from generative LLM calls;
- AAS/OPC UA results are framed as path/role structural admissibility, not complete model transformation;
- ISO 15926 coverage is explicitly limited to the repository's lightweight class/relation adapter;
- benchmark limitations and leakage controls are documented;
- an IEEE-formatted paper is included under [`paper/`](paper/).

A review-to-change matrix is available in [`docs/REVIEW_RESPONSE.md`](docs/REVIEW_RESPONSE.md).

## Architecture

```text
source artifact + target candidate universe
              │
              ▼
      canonical task builder
              │
              ▼
      bounded evidence layer
              │
      ┌───────┴────────┐
      ▼                ▼
 deterministic      rule engine
 semantic/context      │
 interpreter            │
      └───────┬────────┘
              ▼
       adaptive ranker
              │
      uncertain/disagree?
          │          │
         no         yes
          │          ▼
          │     gated LLM
          │   candidate-only
          └──────┬────┘
                 ▼
        deterministic validation
                 │
       invalid / low confidence
                 │
                 └──► revise / retry
                 ▼
          mapping or no_match
```

The implementation records component execution, ranked candidates, evidence, decision traces, validation results, and latency so the decision path can be inspected after each run.

## Deterministic vs predictive responsibilities

| Stage | Responsibility | Deterministic? |
|---|---|---:|
| Parsing / normalization | canonical paths, labels, types, units, context | Yes |
| Candidate-set construction | controlled candidate universe and distractors | Yes |
| Retrieval | bounded target evidence | Yes |
| Rule engine | standard-specific admissibility signals | Yes |
| Agentic interpreter | destination/origin context, role and compatibility reasoning | Yes |
| LLM disambiguation | optional structured choice among provided candidates | No, gated |
| Validation | candidate existence, path contract, datatype/unit and ambiguity checks | Yes |
| Final selection | highest valid candidate or `no_match` | Yes |

The default adaptive path calls the LLM only when the deterministic scores are uncertain or rules and retrieval disagree. The `agentic_interpreter` scenario performs interpretation and feedback repair **without LLM calls**.

## Benchmark

The canonical benchmark covers:

- **6 directed mapping pairs**
- **240 samples per pair/configuration**
- **80 easy + 80 medium + 80 hard cases per pair**
- **10 configurations**
- **14,400 sample-level evaluations**

Candidate sets are intentionally difficulty-dependent: 5 candidates for easy, 9 for medium, and 13 for hard cases. Medium/hard cases include same-signal distractors; hard cases additionally include an origin-context decoy. Candidate order is deterministically shuffled and the gold target is not used as a positional hint.

### Current aggregate results

| Configuration | F1 mean ± SD | Validity | Mean latency / sample (s) |
|---|---:|---:|---:|
| `full_framework` | **0.994 ± 0.015** | **1.000** | 19.579 |
| `agentic_interpreter` | **0.993 ± 0.017** | **1.000** | **0.082** |
| `llm_only` | 0.526 ± 0.112 | 1.000 | 30.740 |
| `ablation_no_rules` | 0.493 ± 0.100 | 1.000 | 18.749 |
| `ablation_no_retrieval` | 0.459 ± 0.166 | 0.999 | 6.290 |
| `semantic_graph_calibrated` | 0.333 ± 0.000 | 1.000 | 0.089 |
| `rag_only` | 0.326 ± 0.017 | 1.000 | 0.080 |
| `embedding_similarity` | 0.326 ± 0.017 | 1.000 | 0.068 |
| `ablation_no_llm` | 0.326 ± 0.017 | 1.000 | 0.082 |
| `rule_based_only` | 0.313 ± 0.051 | 1.000 | 0.040 |

The key control is `agentic_interpreter`: it reaches nearly the same F1 as `full_framework` while avoiding generative LLM calls. This changes the scientific interpretation of the result: **high performance comes primarily from explicit semantic/context interpretation plus deterministic structural control, not from unconstrained prompting**.

`ablation_no_llm` should not be interpreted as the pure no-generative-LLM control: it disables the LLM-related behavior **and** the agentic interpreter/feedback repair. Use `agentic_interpreter` for that comparison.

## Supported directed pairs

```text
AAS       → OPC UA
IEC 61499 → IEEE 1451
IEEE 1451 → IEC 61499
ISO15926-style → AAS
OPC UA    → AAS
OPC UA    → IEEE 1451
```

## Reproducibility

### Install

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

### Run the deterministic agentic interpreter

```bash
PYTHONPATH=. python -m benchmark.run \
  --scenario agentic_interpreter \
  --out results/agentic_interpreter
```

### Run the full canonical workflow

```bash
PYTHONPATH=. python -m benchmark.orchestrate
```

### Docker

```bash
docker compose up --build full-run
```

LLM-enabled configurations require a reachable Ollama endpoint. Deterministic scenarios such as `agentic_interpreter`, `semantic_graph_calibrated`, retrieval, embedding, and rule baselines can run without external LLM inference.

## Canonical configurations

```text
full_framework
agentic_interpreter
llm_only
rag_only
embedding_similarity
semantic_graph_calibrated
rule_based_only
ablation_no_rules
ablation_no_retrieval
ablation_no_llm
```

## Repository structure

```text
benchmark/      benchmark generation, orchestration, metrics, reporting
benchmarks/     benchmark configuration files
data/           demo source models
datasets/       generated benchmark data and manifests
docs/           scientific scope, architecture, reviewer-response notes
examples/       translation examples
isynkgr/        adapters, canonical model, retrieval, rules, ranker, translator
tests/          unit, integration, scenario and scientific-contract tests
paper/          revised IEEE manuscript, bibliography and figures
```

Important implementation files:

```text
benchmark/scenarios.py
benchmark/full_workflow.py
benchmark/run_sut.py
isynkgr/pipeline/adaptive_candidate_ranker.py
isynkgr/adapters/iso15926.py
```

## Tests

```bash
PYTHONPATH=. pytest
```

For the reviewer-facing scientific contract:

```bash
PYTHONPATH=. pytest tests/test_scientific_contract.py
```

## Paper

The revised IEEE manuscript is in [`paper/Agentic_ISynKGR_IEEE.tex`](paper/Agentic_ISynKGR_IEEE.tex). It includes:

- deterministic-vs-LLM execution ownership;
- candidate-constrained problem definition;
- candidate provenance and gold-isolation discussion;
- 10-configuration / 14,400-evaluation results;
- deterministic `agentic_interpreter` control;
- AAS/OPC UA structural-scope clarification;
- explicit ISO 15926 limitation;
- threats to validity and reproducibility details.

See [`paper/README.md`](paper/README.md) for build instructions.

## Important limitations

The benchmark uses controlled synthetic/semi-synthetic challenge cases. A validity score of 1.000 means the output satisfies the **implemented validators**; it does not prove universal engineering correctness or standards conformance. Real deployments should additionally test vendor-specific models, companion specifications, incomplete metadata, multilingual descriptions, legacy naming, and human expert agreement.

## License

See [`LICENSE`](LICENSE).
