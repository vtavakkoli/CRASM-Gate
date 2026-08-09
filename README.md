# Agentic-ISynKGR

**Constraint-aware agentic semantic integration across industrial standards**

Agentic-ISynKGR is a Python framework and reproducible research benchmark for **candidate-constrained cross-standard industrial semantic mapping**. It combines canonical parsing, bounded evidence retrieval, deterministic semantic/context interpretation, standard-specific rules, validation, feedback repair, and optional LLM disambiguation.

The repository is organized around two explicit surfaces:

- **Delivery/runtime:** a small public Python API and `isynkgr-translate` CLI for embedding the framework in applications and services.
- **Scientific research:** the existing benchmark, datasets, ablations, experiment orchestration, metrics, and scientific-contract tests are preserved for reproducible evaluation.

> The current benchmark evaluates selection and validation within an explicit target-candidate set. It does not claim unrestricted target-schema discovery, full executable AAS↔OPC UA transformation, or normative ISO 15926 conformance. See [`docs/SCIENTIFIC_SCOPE.md`](docs/SCIENTIFIC_SCOPE.md).

## Highlights

- Canonical adapters for **OPC UA, AAS, IEC 61499, IEEE 1451, and an ISO 15926-style class/relation projection**.
- Deterministic semantic/context interpreter for destination/origin and role disambiguation.
- Bounded retrieval and rule-based structural support.
- Optional Ollama-backed LLM path, gated by uncertainty/disagreement rather than invoked for every mapping.
- Deterministic validation for path, candidate, datatype, unit, ambiguity, and mapping-contract checks.
- Traceable outputs including evidence, ranked candidates, decision logs, validation results, and provenance.
- Dependency-injectable `Translator` facade for unit testing and service integration.
- Delivery CLI with plain-text or JSONL candidate files.
- Minimal non-root runtime container separate from the research Docker workflows.
- Separate delivery and research CI gates.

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
 semantic/context    rule engine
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

## Supported standard identifiers

| Human name | Canonical identifier |
|---|---|
| OPC UA | `opcua` |
| Asset Administration Shell | `aas` |
| IEC 61499 | `iec61499` |
| IEEE 1451 | `ieee1451` |
| ISO 15926-style projection | `iso15926` |

The public facade also accepts common aliases such as `OPC UA`, `IEC 61499`, `IEEE-1451`, and `ISO 15926`.

## Quick start

### Runtime installation

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -e .
```

For development and scientific benchmarking:

```bash
pip install -e ".[dev]"
```

### Python API

```python
from isynkgr import Translator, TranslatorConfig

translator = Translator(TranslatorConfig(seed=42))
result = translator.translate(
    "OPC UA",
    "AAS",
    "datasets/v1/opcua/synthetic/opcua_000.xml",
    mode="agentic_interpreter",
    target_candidates=[
        "aas://asset-a/submodel/default/element/temperature",
        "aas://asset-a/submodel/default/element/pressure",
    ],
)

print(result.model_dump_json(indent=2))
```

`Translator` accepts a file path, bytes, textual source payload, or parsed dictionary. The facade normalizes standard names and can be constructed with an injected pipeline for application-level testing.

### CLI

```bash
isynkgr-translate opcua aas datasets/v1/opcua/synthetic/opcua_000.xml \
  --mode agentic_interpreter \
  --candidate-file candidates.jsonl \
  --output result.json
```

Candidate files support either one target path per line or JSONL objects containing `target_path` or `path`.

```bash
isynkgr-translate --help
python -m isynkgr --help
```

### Runtime container

The delivery image is intentionally separate from the benchmark-oriented Docker Compose setup.

```bash
docker build -f docker/runtime/Dockerfile -t agentic-isynkgr .
docker run --rm agentic-isynkgr --help
```

Mount source/candidate files read-only when using the CLI in a container.

## Execution modes

```text
adaptive_candidate_ranker
agentic_interpreter
semantic_graph_calibrated
llm_only
rag_only
rule_only
graph_only
embedding_only
```

The deterministic `agentic_interpreter`, rule, retrieval, graph, embedding, and semantic-graph modes can run without generative LLM inference. LLM-enabled modes require a reachable Ollama endpoint and configured model.

The research benchmark additionally defines the canonical configurations and ablations used in scientific experiments:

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

## Result contract

A translation returns a `TranslationResult` containing:

- target artifact or serialized target representation;
- selected mappings;
- retrieved evidence;
- provenance and execution metadata;
- validation report;
- repair-iteration count.

Mappings use canonical protocol-qualified paths and may explicitly return `no_match` when evidence or structural admissibility is insufficient.

## Research benchmark

The existing scientific benchmark is intentionally preserved. The canonical workflow covers:

- **6 directed mapping pairs**;
- **240 samples per pair/configuration**;
- **80 easy + 80 medium + 80 hard cases per pair**;
- **10 configurations**;
- **14,400 sample-level evaluations**.

Candidate sets are difficulty-dependent: 5 candidates for easy, 9 for medium, and 13 for hard cases. Medium/hard cases include same-signal distractors; hard cases additionally include an origin-context decoy. Candidate order is deterministically shuffled and the gold target is not used as a positional hint.

### Current aggregate benchmark snapshot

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

The deterministic `agentic_interpreter` is the key no-generative-LLM control. It reaches nearly the same F1 as the full framework while avoiding generative LLM calls.

### Run research workflows

```bash
PYTHONPATH=. python -m benchmark.run \
  --scenario agentic_interpreter \
  --out results/agentic_interpreter

PYTHONPATH=. python -m benchmark.orchestrate
```

The existing research Docker workflows are preserved:

```bash
make docker-sample-validate
make docker-full-run
```

## Quality and tests

Delivery-focused quality gate:

```bash
make lint-delivery
make unit-test
python -m build
```

Scientific-contract test:

```bash
make research-test
```

Complete existing test suite:

```bash
make test
```

The delivery CI deliberately leaves historical research/experiment code unchanged while enforcing the public API, CLI, package build, runtime container, and new unit-test surface.

## Repository structure

```text
benchmark/      scientific benchmark generation, orchestration, metrics and reporting
benchmarks/     benchmark configuration files
data/           demo source models
datasets/       generated benchmark data and manifests
docker/runtime/ minimal delivery container; existing docker/sut remains research-focused
docs/           delivery guidance and scientific scope
examples/       translation examples
isynkgr/        runtime adapters, canonical model, retrieval, rules, ranker and public translator
tests/          existing research/integration tests plus delivery-focused unit tests
```

Important runtime files:

```text
isynkgr/translator.py
isynkgr/cli.py
isynkgr/pipeline/adaptive_candidate_ranker.py
isynkgr/adapters/
docker/runtime/Dockerfile
```

Important research files:

```text
benchmark/scenarios.py
benchmark/full_workflow.py
benchmark/run_sut.py
tests/test_scientific_contract.py
```

## Delivery guidance

See [`docs/DELIVERY.md`](docs/DELIVERY.md) for the supported runtime surface, operational notes, quality gates, and release checklist.

## Limitations

The benchmark uses controlled synthetic/semi-synthetic challenge cases. A validity score of 1.000 means the output satisfies the **implemented validators**; it does not prove universal engineering correctness or complete standards conformance. Real deployments should additionally test vendor-specific models, companion specifications, incomplete metadata, multilingual descriptions, legacy naming, and human expert agreement.

## License

See [`LICENSE`](LICENSE).
