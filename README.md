# Agentic-ISynKGR

**Constraint-aware deterministic semantic interpretation with selectively gated LLM reasoning across industrial standards**

Agentic-ISynKGR is a research framework for **candidate-constrained semantic mapping across industrial standards**. Its scientific core is deliberately deterministic: canonical parsing, bounded evidence retrieval, semantic-role/context interpretation, standard-specific rules, structural validation, confidence gating, and feedback-driven revision. A generative LLM is an **optional uncertainty resolver**, not the owner of the mapping loop.

Supported representations include **OPC UA, Asset Administration Shell (AAS), IEC 61499, IEEE 1451**, and an **ISO 15926-style** class/relation projection.

> **Scientific scope.** The benchmark evaluates candidate selection, interpretation, and structural admissibility. It does not claim unrestricted schema discovery, complete executable AAS↔OPC UA transformation, or normative ISO 15926 conformance. See [`docs/SCIENTIFIC_SCOPE.md`](docs/SCIENTIFIC_SCOPE.md).

## Why this repository is different

The main research question is not “can an LLM guess a mapping?” It is:

> **How much cross-standard semantic interoperability can be achieved with explicit semantic interpretation and deterministic structural control, and when does a gated LLM add value?**

The canonical paper artifact already shows the central result: the deterministic `agentic_interpreter` is nearly tied with the full framework while operating on a sub-second path. The new research protocol in this repository is designed to test whether that conclusion survives **independent benchmark generations, hard-negative changes, LLM seeds, held-out templates/standards, external ontology matchers, and official standards artifacts**.

## Architecture

```text
source artifact + bounded target candidate universe
                         │
                         ▼
                canonical task builder
                         │
                         ▼
                  evidence retrieval
                         │
              ┌──────────┴──────────┐
              ▼                     ▼
  deterministic semantic         rule engine
  role/context interpreter          │
              └──────────┬──────────┘
                         ▼
                    candidate ranker
                         │
              confidence / disagreement gate
                    │              │
                  clear          uncertain
                    │              ▼
                    │        optional LLM
                    │       candidate-only
                    └───────┬──────┘
                            ▼
                 deterministic validation
                            │
                   invalid / ambiguous
                            │
                            └──► revise / retry
                            ▼
                      mapping / no_match
```

The LLM cannot invent arbitrary target paths: its output is normalized to the bounded candidate vocabulary and every final decision still passes deterministic validation.

## Research-grade evaluation

### 1. 20–30 independent benchmark generations

`benchmark.research.multiseed` creates independent seed streams for:

- benchmark/candidate generation;
- hard-negative selection and ordering;
- LLM inference;
- generalization splits.

Publication mode enforces **20–30 independent replicates** and reports **two-sided 95% Student-t confidence intervals over replicate-level means**. Individual rows inside one generated benchmark are intentionally **not** treated as independent observations.

```bash
# Fast smoke test; no external LLM is required by the existing fast profile.
PYTHONPATH=. python -m benchmark.research.multiseed \
  --replicates 2 --profile fast --batch-id smoke

# Publication protocol: full benchmark, 30 independent generations.
PYTHONPATH=. python -m benchmark.research.multiseed \
  --replicates 30 --publication --batch-id paper_30seed
```

Outputs are written to `artifacts/research/<batch-id>/`:

```text
manifest.json             exact seed plan and run status
replicate_metrics.csv     pair-level metrics for every replicate
summary.json              full CI objects
summary.csv               paper-friendly aggregate table
REPORT.md                 human-readable result summary
```

### 2. Official OPC UA + AAS artifacts

The real-world preparation workflow downloads **immutable, commit-pinned and Git-blob-verified** upstream artifacts:

- OPC Foundation `UA-Nodeset`: `DI/Opc.Ua.Di.NodeSet2.xml`;
- IDTA/AAS official Contact Information 1.0 template;
- IDTA/AAS official Carbon Footprint 1.0 template.

The repository does not vendor these upstream files. They are cached under `.cache/isynkgr/standards/`, integrity-checked, parsed into normalized records, and converted into an expert-annotation queue.

```bash
PYTHONPATH=. python -m benchmark.real_world.run
```

The workflow **does not fabricate real-world accuracy**. `expert_annotation_queue.jsonl` intentionally leaves `gold_target_id` empty until a domain expert labels it. This keeps the publication boundary explicit: source-backed evidence is real; accuracy is reported only after independent gold annotation.

See [`docs/REAL_WORLD_EVALUATION.md`](docs/REAL_WORLD_EVALUATION.md).

### 3. LogMap and AgreementMakerLight baselines

External ontology matchers are supported without embedding or redistributing their binaries. Normalized records are exported as minimal OWL vocabularies; external tools return Alignment API RDF, which is normalized back to the same mapping format.

Configure the command used by the locally installed matcher version:

```bash
export AML_COMMAND='<your AML command using {source} {target} {output}>'
export LOGMAP_COMMAND='<your LogMap command using {source} {target} {output}>'

PYTHONPATH=. python -m benchmark.baselines.external_matchers \
  --matcher aml \
  --source-records artifacts/real_world/official_pinned/aas_records.jsonl \
  --target-records artifacts/real_world/official_pinned/opcua_records.jsonl \
  --work-dir artifacts/baselines/aml
```

If a matcher is not installed, the adapter reports `skipped`; it never silently substitutes another algorithm. See [`docs/RESEARCH_EVALUATION.md`](docs/RESEARCH_EVALUATION.md).

### 4. Unseen-template and unseen-standard splits

Generalization utilities keep entire template groups out of evaluation calibration and provide leave-one-standard-out folds.

```bash
PYTHONPATH=. python -m benchmark.research.splits \
  --input your_records.jsonl \
  --output artifacts/splits/unseen_template \
  --mode unseen-template \
  --group-key template_id \
  --holdout-fraction 0.20 \
  --seed 2026

PYTHONPATH=. python -m benchmark.research.splits \
  --input your_records.jsonl \
  --output artifacts/splits/loso \
  --mode leave-one-standard-out \
  --standard-key source_standard
```

For this rule/ranking framework, “train” means configuration/calibration material rather than end-to-end neural training. Leakage checks guarantee that a held-out template group is absent from the build/calibration side.

## Canonical paper benchmark

The historical benchmark remains reproducible and unchanged. It covers six directed pairs, 240 samples per pair, ten configurations, and therefore **14,400 configuration-level sample evaluations**. Candidate sets contain 5/9/13 alternatives for easy/medium/hard cases.

### Historical single-realization snapshot

| Configuration | F1 | Validity | Mean latency/sample (s) |
|---|---:|---:|---:|
| `full_framework` | **0.994** | **1.000** | 19.579 |
| `agentic_interpreter` | **0.993** | **1.000** | **0.082** |
| `llm_only` | 0.526 | 1.000 | 30.740 |
| `ablation_no_rules` | 0.493 | 1.000 | 18.749 |
| `ablation_no_retrieval` | 0.459 | 0.999 | 6.290 |
| `semantic_graph_calibrated` | 0.333 | 1.000 | 0.089 |
| `rag_only` | 0.326 | 1.000 | 0.080 |
| `embedding_similarity` | 0.326 | 1.000 | 0.068 |
| `ablation_no_llm` | 0.326 | 1.000 | 0.082 |
| `rule_based_only` | 0.312 | 1.000 | 0.040 |

**Important:** these are the existing canonical artifact numbers, not the new 30-replicate result. The previous ± values represented variation across mapping pairs, not repeated-seed uncertainty. New paper claims should use `artifacts/research/<batch>/summary.csv` after the publication protocol completes.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
make test
```

### Runtime API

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

### CLI

```bash
isynkgr-translate opcua aas datasets/v1/opcua/synthetic/opcua_000.xml \
  --mode agentic_interpreter \
  --candidate-file candidates.jsonl \
  --output result.json
```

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

Canonical research configurations additionally include `full_framework`, `embedding_similarity`, `rule_based_only`, and the no-rules/no-retrieval/no-interpretation-stack ablations.

## Repository layout

```text
benchmark/
  baselines/        external ontology/schema matcher adapters
  real_world/       pinned official-standard ingestion and annotation preparation
  research/         independent replicates, CIs, and leakage-resistant splits
  full_workflow.py  canonical historical benchmark workflow
isynkgr/             runtime adapters, interpreter, ranker, rules, validation, CLI
datasets/            controlled benchmark fixtures and manifests
docs/                scientific scope, delivery, and research protocols
tests/               unit, scientific-contract, parser, split, and CI tests
docker/              reproducible runtime/research containers
```

The obsolete duplicate `benchmarks/` runner/config surface has been removed; `benchmark/` is the single benchmark entry point.

## Quality gates

```bash
make lint-delivery
make unit-test
make research-test
make test
python -m build
```

Research-specific smoke tests are network-free. Official-source downloads are only performed by the explicit real-world command.

## Reporting rules for papers

1. State that the task is candidate-constrained unless an unrestricted-discovery experiment is explicitly run.
2. Report 95% CIs from independent replicate means, not rows from one generated benchmark.
3. Separate deterministic `agentic_interpreter` from the gated-LLM `full_framework`.
4. Treat `ablation_no_llm` carefully: historically it removes the interpretation/repair stack as well; `agentic_interpreter` is the clean no-generative-LLM control.
5. Do not call official AAS/OPC UA source preparation “real-world accuracy” until expert gold mappings exist.
6. Treat the ISO 15926 adapter as an ISO-15926-style projection unless normative Part 2/Part 4 data is actually used.

## License

See [`LICENSE`](LICENSE). Upstream standards artifacts retain their own licenses and are fetched from their original repositories rather than committed here.
