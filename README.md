# Agentic-ISynKGR: Agentic Semantic Interpretation for Industrial Knowledge Mapping

Agentic-ISynKGR is a research benchmark and prototype framework for **cross-standard industrial schema/path mapping**. It evaluates how different mapping strategies translate semantic paths between standards such as OPC UA, AAS, IEC 61499, IEEE 1451, and ISO 15926.

The repository started from ISynKGR and was extended with two research contributions:

1. **Semantic Graph-Calibrated Ranking** (`semantic_graph_calibrated`) for confidence-aware candidate selection and conservative no-match rejection.
2. **Agentic Mapping Interpreter** (`agentic_interpreter`) for harder mapping cases that require interpreting source/target context rather than only retrieving similar labels.

The current recommended method is the **full framework**, which combines rule evidence, retrieval evidence, adaptive candidate ranking, the agentic interpreter, and feedback repair.

```text
source industrial path
+ candidate target paths
+ normalized semantic labels
+ graph / parent / destination context
+ datatype and unit compatibility
+ rule and retrieval evidence
+ signal-family interpretation
+ agentic feedback repair
→ ranked mapping decision
→ accepted mapping or no_match
```

## Why this repository exists

Industrial interoperability mappings are risky when labels are similar but the intended engineering meaning is different. A simple RAG or LLM-only approach can retrieve plausible candidates, but it may still fail when the correct decision depends on destination context, origin context, units, signal family, or ambiguity handling.

Agentic-ISynKGR therefore evaluates mapping systems under easy, medium, and hard challenge profiles. The goal is not only high F1, but also valid, explainable, and conservative mapping behavior.

## New method: `agentic_interpreter`

The `agentic_interpreter` scenario adds an interpretation layer on top of retrieval and rules. It is designed for hard cases where the system must decide between semantically close target paths.

It uses:

- destination and origin context interpretation,
- normalized engineering label tokens,
- signal-family matching,
- datatype and unit compatibility,
- rule and retrieval support,
- ambiguity-aware confidence checks,
- feedback repair when a first candidate is plausible but contextually wrong.

Unlike a pure LLM-only baseline, this method does **not** depend on a generative LLM call during the tested scenario. It uses deterministic semantic interpretation and conservative confidence thresholds.

Run it directly:

```bash
PYTHONPATH=. python -m benchmark.run \
  --scenario agentic_interpreter \
  --out results/agentic_interpreter
```

## Recommended method: `full_framework`

The full framework is the strongest configuration for paper experiments. It combines:

```text
rules + retrieval + adaptive ranking + agentic interpreter + feedback repair
```

Run the full framework directly:

```bash
PYTHONPATH=. python -m benchmark.run \
  --scenario full_framework \
  --out results/full_framework
```

Run all benchmark scenarios:

```bash
PYTHONPATH=. python -m benchmark.orchestrate
```

Or with Docker:

```bash
docker compose up --build full-run
```

## Latest benchmark summary

The latest benchmark covers **6 cross-standard mapping pairs**, **10 canonical scenarios**, and **14,400 sample-level evaluations**. Each pair/scenario configuration contains 240 samples split across easy, medium, and hard cases.

| Scenario | Samples | F1 mean ± SD | Validity mean ± SD | Mean latency / sample (s) |
|---|---:|---:|---:|---:|
| `full_framework` | 1440 | 0.994 ± 0.015 | 1.000 ± 0.000 | 19.579 |
| `agentic_interpreter` | 1440 | 0.993 ± 0.017 | 1.000 ± 0.000 | 0.082 |
| `llm_only` | 1440 | 0.526 ± 0.112 | 1.000 ± 0.000 | 30.740 |
| `ablation_no_rules` | 1440 | 0.493 ± 0.100 | 1.000 ± 0.000 | 18.749 |
| `ablation_no_retrieval` | 1440 | 0.459 ± 0.166 | 0.999 ± 0.003 | 6.290 |
| `semantic_graph_calibrated` | 1440 | 0.333 ± 0.000 | 1.000 ± 0.000 | 0.089 |
| `ablation_no_llm` | 1440 | 0.326 ± 0.017 | 1.000 ± 0.000 | 0.082 |
| `embedding_similarity` | 1440 | 0.326 ± 0.017 | 1.000 ± 0.000 | 0.068 |
| `rag_only` | 1440 | 0.326 ± 0.017 | 1.000 ± 0.000 | 0.080 |
| `rule_based_only` | 1440 | 0.312 ± 0.051 | 1.000 ± 0.000 | 0.040 |


Key observation: `full_framework` and `agentic_interpreter` are the only configurations that consistently solve the medium and hard interpretation cases across the benchmark. Retrieval-focused and rule-focused baselines remain useful controls, but they should not be presented as the final method.

Detailed reports are generated under `final/` or `results/`, including:

```text
report.html
report.md
report.json
tables/aggregated_per_scenario.csv
tables/difficulty_summary.csv
tables/main_comparison.csv
tables/scenario_type_summary.csv
plots/*.png
```

## Canonical scenario set

```text
full_framework
agentic_interpreter
rule_based_only
llm_only
rag_only
embedding_similarity
semantic_graph_calibrated
ablation_no_rules
ablation_no_retrieval
ablation_no_llm
```

### Scenario meaning

| Scenario | Purpose |
|---|---|
| `full_framework` | Complete proposed framework; recommended main method. |
| `agentic_interpreter` | New deterministic interpretation and feedback-repair method without LLM calls. |
| `semantic_graph_calibrated` | Confidence-calibrated semantic graph ranker; useful as an intermediate research component. |
| `rule_based_only` | Rule-only baseline. |
| `llm_only` | Prompt/LLM-only baseline. |
| `rag_only` | Retrieval-only baseline. |
| `embedding_similarity` | Embedding/retrieval similarity baseline. |
| `ablation_no_rules` | Full framework without rule evidence. |
| `ablation_no_retrieval` | Full framework without retrieval evidence. |
| `ablation_no_llm` | Full framework without LLM-related behavior and without agentic repair. |

## Repository structure

```text
benchmark/      Benchmark runner, orchestration, metrics, final reporting
benchmarks/     Benchmark configuration files
data/           Demo source models
datasets/       Dataset generators and manifests
docs/           Architecture and scenario documentation
examples/       Translation examples
isynkgr/        Translation core, adapters, retrieval, rules, ranking, pipelines
tests/          Unit tests and benchmark contract tests
```

Important implementation files:

```text
benchmark/scenarios.py
benchmark/run.py
benchmark/orchestrate.py
benchmark/final_report.py
isynkgr/pipeline/adaptive_candidate_ranker.py
isynkgr/translator.py
```

## Installation

```bash
python -m venv .venv
. .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate  # Windows PowerShell
pip install -e ".[dev]"
```

## Tests

Run the core tests:

```bash
PYTHONPATH=. pytest \
  tests/test_semantic_graph_calibrated.py \
  tests/test_hybrid_framework_upgrade.py \
  tests/test_scenario_separation.py \
  tests/test_full_workflow_pairs.py
```

Run all tests:

```bash
PYTHONPATH=. pytest
```

## Suggested repository name

Recommended final repository name:

```text
Agentic-ISynKGR
```

Recommended paper-style title:

```text
Agentic-ISynKGR: Agentic Semantic Interpretation for Cross-Standard Industrial Knowledge Mapping
```

Why this name is better than `SGC-ISynKGR`:

- The strongest new method is now `agentic_interpreter`, not only `semantic_graph_calibrated`.
- The name still keeps continuity with ISynKGR.
- It is clear for reviewers: the repository is about agentic semantic interoperability, not only graph calibration.
- It is short enough for GitHub, papers, and citations.

Alternative names:

```text
ISynKGR-Agentic
Agentic-SGC-ISynKGR
AISI-Map
Agentic Industrial Mapping Benchmark
```

## Notes

- LLM-based scenarios require a reachable Ollama endpoint.
- `agentic_interpreter` and `semantic_graph_calibrated` can run without external LLM calls.
- Benchmark outputs are generated under `results/`, `artifacts/`, or `final/`; large generated outputs should usually stay outside Git.
- The benchmark uses generated challenge cases, so results should be reported as benchmark evidence, not as proof of deployment-ready industrial accuracy.
