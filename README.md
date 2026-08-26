# CRASM

**Constraint- and Role-Aware Semantic Mapping across heterogeneous industrial standards**

CRASM is a research framework for **candidate-constrained semantic mapping across industrial standards**. Its scientific core is deterministic: standard-specific canonicalization, bounded evidence retrieval, rules, role-aware destination/origin interpretation, semantic/context scoring, structural validation, ambiguity handling, and feedback-driven repair.

A generative LLM is optional. The model-assisted variant, **CRASM+LLM**, uses a selectively gated and schema-constrained LLM only as an uncertainty/disagreement resolver; the LLM does not own the mapping loop and cannot freely invent target paths.

Supported representations currently include **OPC UA, Asset Administration Shell (AAS), IEC 61499, IEEE 1451**, and an **ISO 15926-style** class/relation projection.

> **Scientific scope.** The benchmark evaluates candidate selection, contextual-role interpretation, and implemented structural admissibility. It does not claim unrestricted schema discovery, complete executable AAS↔OPC UA transformation, or normative ISO 15926 conformance. See [`docs/SCIENTIFIC_SCOPE.md`](docs/SCIENTIFIC_SCOPE.md).

## Why CRASM

The main research question is:

> **How much cross-standard semantic interoperability can be achieved with explicit role-aware interpretation and deterministic structural control, and when does a gated LLM add value?**

The key distinction is between **semantic similarity** and **semantic admissibility**. Several targets may describe the same signal family, datatype, or unit, yet only one may satisfy the required destination context, instance identity, and target-standard structure. CRASM therefore separates source/origin context from required destination context and can refuse ambiguous mappings instead of forcing a guess.

## Public method names

| Public name | Meaning | LLM |
|---|---|---:|
| **CRASM** | deterministic constraint- and role-aware semantic mapping | No |
| **CRASM+LLM** | CRASM plus selectively gated schema-constrained LLM assistance | Yes, gated |
| **CRASM w/o Role Interpreter** | deterministic CRASM stack without destination/origin role interpretation | No |
| **CRASM w/o Rules** | CRASM with the role interpreter retained but rules removed | No |
| **CRASM w/o Retrieval** | CRASM with the role interpreter retained but retrieval removed | No |
| **LLM-only** | bounded LLM baseline | Yes |
| **RAG-only** | retrieval baseline | No |
| **Rules-only** | rule baseline | No |
| **Embedding Similarity** | similarity baseline | No |
| **Semantic Graph Calibrated** | calibrated semantic-graph baseline | No |

### Historical internal scenario IDs

The repository previously published benchmark artifacts using internal identifiers such as `full_framework` and `agentic_interpreter`. Those IDs are intentionally retained inside the benchmark compatibility layer so frozen result directories remain reproducible.

Publication-facing terminology is now:

- `full_framework` → **CRASM+LLM**
- `agentic_interpreter` → **CRASM**
- `ablation_no_llm` → **CRASM w/o Role Interpreter**
- `ablation_no_rules` → **CRASM w/o Rules**
- `ablation_no_retrieval` → **CRASM w/o Retrieval**

The single-scenario runner also accepts the public aliases `crasm`, `crasm_llm`, `crasm_no_role`, `crasm_no_rules`, and `crasm_no_retrieval`.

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
       role-aware semantic        rule engine
          interpretation              │
              └──────────┬──────────┘
                         ▼
                    candidate ranker
                         │
              confidence / disagreement gate
                    │              │
                  clear          uncertain
                    │              ▼
                    │       optional LLM
                    │      candidate-only
                    └───────┬──────┘
                            ▼
                 deterministic validation
                            │
                   invalid / ambiguous
                            │
                            └──► revise / no_match
                            ▼
                       valid mapping
```

The LLM is constrained to the bounded candidate vocabulary and its output is passed through the same deterministic validation contract as every other decision path.

## Clean ablation policy

Ablations must remove **one named mechanism at a time**. In particular, `CRASM w/o Rules` and `CRASM w/o Retrieval` retain the role-aware interpreter. This prevents a no-rules or no-retrieval experiment from silently removing the strongest deterministic interpretation mechanism at the same time.

The historical internal ID `ablation_no_llm` is retained only for artifact compatibility; scientifically it now represents **CRASM w/o Role Interpreter**, because CRASM itself is already the clean no-generative-LLM configuration.

Because these ablation semantics were corrected, **new paper claims must be generated from a fresh benchmark run**. Historical ablation numbers should not be mixed with results produced after this refactor.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
make test
```

### Python API

New code should use the CRASM facade:

```python
from crasm import Translator, TranslatorConfig

translator = Translator(TranslatorConfig(seed=42))
result = translator.translate(
    "OPC UA",
    "AAS",
    "datasets/v1/opcua/synthetic/opcua_000.xml",
    mode="crasm",
    target_candidates=[
        "aas://asset-a/submodel/default/element/temperature",
        "aas://asset-a/submodel/default/element/pressure",
    ],
)
print(result.model_dump_json(indent=2))
```

Use `mode="crasm_llm"` to enable the gated LLM extension.

The historical `isynkgr` import namespace remains available for backward compatibility with existing artifacts and scripts.

### CLI

```bash
crasm-translate opcua aas datasets/v1/opcua/synthetic/opcua_000.xml \
  --mode crasm \
  --candidate-file candidates.jsonl \
  --output result.json
```

For the model-assisted path:

```bash
crasm-translate opcua aas datasets/v1/opcua/synthetic/opcua_000.xml \
  --mode crasm_llm \
  --candidate-file candidates.jsonl
```

Legacy `isynkgr-*` console commands remain installed as compatibility aliases.

## Benchmarking

Run one public CRASM scenario:

```bash
PYTHONPATH=. python -m benchmark.run \
  --scenario crasm \
  --out artifacts/crasm
```

Run CRASM+LLM:

```bash
PYTHONPATH=. python -m benchmark.run \
  --scenario crasm_llm \
  --out artifacts/crasm_llm
```

The canonical Docker evaluation still supports the historical artifact-compatible scenario IDs internally. See [`docs/SCENARIO_MATRIX.md`](docs/SCENARIO_MATRIX.md) and [`docs/DOCKER_EVALUATION.md`](docs/DOCKER_EVALUATION.md).

## Publication-grade evaluation

`benchmark.research.multiseed` creates independent seed streams for benchmark/candidate generation, LLM inference, and generalization splits.

```bash
PYTHONPATH=. python -m benchmark.research.multiseed \
  --replicates 30 --publication --batch-id paper_30seed
```

Publication mode reports replicate-level confidence intervals. Rows inside one generated benchmark are not treated as independent experimental replications.

Outputs are written under `artifacts/research/<batch-id>/` and include the seed manifest, replicate metrics, summary tables, and a human-readable report.

## Official-source evaluation

The real-world preparation workflow supports pinned upstream OPC UA and AAS artifacts and creates an expert-annotation queue.

```bash
PYTHONPATH=. python -m benchmark.real_world.run
```

The workflow does **not** fabricate real-world accuracy. Accuracy is reported only after independent expert gold mappings are available.

## External baselines

AgreementMakerLight and LogMap can be integrated through explicit local command adapters. The repository does not silently substitute another matcher when an external tool is unavailable.

See [`docs/RESEARCH_EVALUATION.md`](docs/RESEARCH_EVALUATION.md).

## Repository layout

```text
crasm/              public CRASM Python facade and CLI entry points
isynkgr/            historical implementation namespace retained for compatibility
benchmark/          benchmark runners, ablations, reports, research protocols
datasets/           controlled benchmark fixtures and manifests
docs/               architecture, scientific scope, evaluation and delivery docs
tests/              unit and scientific-contract tests
docker/             reproducible runtime/research containers
```

## Quality gates

```bash
make lint-delivery
make unit-test
make research-test
make test
python -m build
```

## Reporting rules for papers

1. Use **CRASM** for the deterministic proposed method.
2. Use **CRASM+LLM** for the complete gated model-assisted framework.
3. Do not describe the method as an autonomous agentic system; the LLM is bounded and optional.
4. Keep candidate-constrained claims separate from unrestricted schema discovery.
5. Report clean component ablations that retain the role interpreter unless role interpretation is the component being removed.
6. Re-run the benchmark after this ablation refactor before quoting new ablation results.
7. Treat official AAS/OPC UA source preparation as real-world evidence, not real-world accuracy, until expert gold mappings exist.
8. Treat the ISO 15926 adapter as an ISO-15926-style projection unless normative Part 2/Part 4 data is actually used.

## Name

**CRASM** = **C**onstraint- and **R**ole-**A**ware **S**emantic **M**apping.
