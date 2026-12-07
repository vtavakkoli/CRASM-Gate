# CRASM-Gate

[![Zenodo DOI](https://zenodo.org/badge/github/1261508901.svg)](https://doi.org/10.5281/zenodo.24938965)
[![Latest release](https://img.shields.io/github/v/release/vtavakkoli/CRASM-Gate?label=release&color=0366d6)](https://github.com/vtavakkoli/CRASM-Gate/releases)
[![CI](https://github.com/vtavakkoli/CRASM-Gate/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/vtavakkoli/CRASM-Gate/actions/workflows/ci.yml)
[![Scientific contract](https://github.com/vtavakkoli/CRASM-Gate/actions/workflows/scientific-contract.yml/badge.svg?branch=main)](https://github.com/vtavakkoli/CRASM-Gate/actions/workflows/scientific-contract.yml)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](#quick-start)
[![License](https://img.shields.io/github/license/vtavakkoli/CRASM-Gate)](LICENSE)
[![Docker](https://img.shields.io/badge/Docker-supported-2496ED?logo=docker&logoColor=white)](#benchmarking)

[![Core mapper](https://img.shields.io/badge/core%20mapper-0.3.0-59636e)](pyproject.toml)
[![Analysis companion](https://img.shields.io/badge/analysis%20companion-0.5.0-087f8c)](research/marginal-value-analysis/README.md)
[![Versioned archive](https://img.shields.io/badge/Zenodo-0.5.0-1682D4)](https://doi.org/10.5281/zenodo.24938966)

**Deterministic-first, constraint- and role-aware semantic mapping across heterogeneous industrial standards**

[Quick start](#quick-start) · [Architecture](#architecture) · [Benchmarking](#benchmarking) · [Research companion](#marginal-value-analysis-companion-v050) · [Citation](#citation) · [Documentation](docs/)

CRASM is a research and evaluation framework for **candidate-constrained cross-standard semantic mapping**. It targets cases in which lexical or embedding similarity is not enough: several target elements may look semantically plausible, while only one satisfies the required destination context, instance identity, datatype/unit constraints, and target-standard structure.

The repository now exposes two clearly separated proposed methods:

- **CRASM** — the deterministic semantic-mapping method.
- **CRASM-Gate** — the complete selectively model-assisted framework built on CRASM.

CRASM-Gate does **not** hand control of the mapping lifecycle to an LLM. It invokes a candidate-constrained model only when deterministic evidence is uncertain or disagrees, then subjects the returned decision to the same deterministic validation contract used by CRASM.

Supported representations currently include **OPC UA, Asset Administration Shell (AAS), IEC 61499, IEEE 1451**, and an **ISO 15926-style** class/relation projection.

> **Scientific scope:** the current benchmark evaluates candidate selection, contextual-role interpretation, and implemented structural admissibility. It does not claim unrestricted schema discovery, complete executable AAS↔OPC UA transformation, or normative ISO 15926 conformance. See [`docs/SCIENTIFIC_SCOPE.md`](docs/SCIENTIFIC_SCOPE.md).

## Research artifacts at a glance

| Component | Purpose | Version / access |
| --- | --- | --- |
| CRASM | Deterministic role-aware mapping and validation | Core package 0.3.0 |
| CRASM-Gate | Selective candidate-constrained language model assistance | Core package 0.3.0 |
| Marginal Value Analysis | Reproducible secondary analysis of archived benchmark aggregates | [Companion 0.5.0](research/marginal-value-analysis/README.md) |
| Archival snapshot | Immutable software and data citation | [Zenodo 0.5.0](https://doi.org/10.5281/zenodo.24938966) |

## Archived benchmark results

The following values are from the previously reported controlled benchmark (1,440 cases, six mapping directions, one seed). They are historical observations, **not** a fresh evaluation of the current code.

| Configuration | Correct targets | Top-choice accuracy |
| --- | ---: | ---: |
| Deterministic CRASM | 1,430 / 1,440 | 99.31% |
| CRASM-Gate | 1,431 / 1,440 | 99.38% |
| Model only | 770 / 1,440 | 53.47% |

The analysis companion bounds the possible correction and regression counts and quantifies the retrospective cost–quality trade-off. Structural validity is not semantic correctness; aggregate results do not establish prospective routing performance or real-plant generalization.

## Method identity

### CRASM — deterministic core

CRASM combines:

1. standard-specific canonicalization;
2. bounded evidence retrieval;
3. deterministic mapping rules;
4. destination/origin **role-aware interpretation**;
5. semantic, structural, datatype, unit, signal-family, and instance scoring;
6. ambiguity-aware candidate ranking;
7. deterministic structural validation;
8. feedback-driven repair or explicit `no_match`.

The key design principle is that **semantic similarity proposes candidates; constraints and contextual roles decide admissibility**.

### CRASM-Gate — complete framework

**CRASM-Gate** adds a selective model-assistance gate around the deterministic CRASM core.

The LLM is invoked only when, for example:

- top candidates have insufficient confidence separation;
- deterministic evidence sources disagree;
- a candidate decision remains structurally or semantically uncertain.

The model is restricted to the bounded candidate vocabulary. It cannot freely invent target paths, and its result does not bypass deterministic validation.

A concise definition suitable for a paper is:

> **CRASM-Gate is a selectively model-assisted semantic interoperability framework in which deterministic constraint- and role-aware mapping handles normal cases, while a bounded LLM is gated to unresolved cases and every output remains subject to deterministic validation.**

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
             confidence / disagreement
                       gate
                 ┌───────┴────────┐
                 │                │
               clear          unresolved
                 │                │
                 │                ▼
                 │       bounded model assist
                 │        candidate-only
                 └────────┬───────┘
                          ▼
               deterministic validation
                          │
                  valid / repair / no_match
```

This separation makes the role of the model measurable rather than implicit.

## Public method names

| Public name | Purpose | Generative model |
|---|---|---:|
| **CRASM** | Proposed deterministic method | No |
| **CRASM-Gate** | Complete selectively model-assisted framework | Gated only |
| **CRASM w/o Role Interpreter** | Role-interpretation ablation | No |
| **CRASM w/o Rules** | Rules ablation; role interpreter retained | No |
| **CRASM w/o Retrieval** | Retrieval ablation; role interpreter retained | No |
| **LLM-only** | Bounded model baseline | Yes |
| **RAG-only** | Retrieval baseline | No |
| **Rules-only** | Rule baseline | No |
| **Embedding Similarity** | Similarity baseline | No |
| **Semantic Graph Calibrated** | Calibrated semantic-graph baseline | No |

For code and benchmark commands, use `crasm` and `crasm_gate`.

## Why the role-aware interpreter matters

Hard mapping cases can contain two different kinds of context in the same source metadata:

- **origin/source context** — where a value came from;
- **required destination context** — where the mapping is intended to land.

Treating both as one bag of context tokens can reward an origin decoy. CRASM explicitly separates those roles, rewards destination agreement, penalizes origin-only agreement, and refuses a decision when the interpretation is not sufficiently unambiguous.

In the implementation this mechanism still has historical internal identifiers for reproducibility, but the publication-facing terminology is simply **CRASM role-aware interpretation**.

## Clean ablation contract

Ablations must remove **one named mechanism at a time**.

| Experiment | Rules | Retrieval | Role interpreter | Gated model |
|---|:---:|:---:|:---:|:---:|
| **CRASM-Gate** | ✓ | ✓ | ✓ | ✓ |
| **CRASM** | ✓ | ✓ | ✓ | — |
| **CRASM w/o Role Interpreter** | ✓ | ✓ | — | — |
| **CRASM w/o Rules** | — | ✓ | ✓ | — |
| **CRASM w/o Retrieval** | ✓ | — | ✓ | — |

The no-rules and no-retrieval experiments therefore retain role-aware interpretation. This avoids confounding the contribution of the removed component with the contribution of the interpreter.

Because these semantics differ from older benchmark snapshots, **paper tables must be regenerated from a fresh run before quoting the new CRASM ablations**.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
make test
```

## Python API

Use the public `crasm` package:

```python
from crasm import CRASM_GATE_MODE, CRASM_MODE, Translator, TranslatorConfig

translator = Translator(TranslatorConfig(seed=42))

# Deterministic proposed method.
result = translator.translate(
    "OPC UA",
    "AAS",
    "datasets/v1/opcua/synthetic/opcua_000.xml",
    mode=CRASM_MODE,
    target_candidates=[
        "aas://asset-a/submodel/default/element/temperature",
        "aas://asset-a/submodel/default/element/pressure",
    ],
)

# Complete selectively model-assisted framework.
gated_result = translator.translate(
    "OPC UA",
    "AAS",
    "datasets/v1/opcua/synthetic/opcua_000.xml",
    mode=CRASM_GATE_MODE,
    target_candidates=[
        "aas://asset-a/submodel/default/element/temperature",
        "aas://asset-a/submodel/default/element/pressure",
    ],
)
```

The historical `isynkgr` namespace remains available as a compatibility layer for older artifacts and scripts; new code should use `crasm`.

## CLI

Deterministic CRASM:

```bash
crasm-translate opcua aas datasets/v1/opcua/synthetic/opcua_000.xml \
  --mode crasm \
  --candidate-file candidates.jsonl \
  --output result.json
```

CRASM-Gate:

```bash
crasm-translate opcua aas datasets/v1/opcua/synthetic/opcua_000.xml \
  --mode crasm_gate \
  --candidate-file candidates.jsonl \
  --model gemma4:e2b \
  --output result.json
```

Legacy `isynkgr-*` console commands and earlier mode names remain accepted only for backward compatibility.

## Benchmarking

Run the deterministic proposed method:

```bash
PYTHONPATH=. python -m benchmark.run \
  --scenario crasm \
  --out artifacts/crasm
```

Run the complete framework:

```bash
PYTHONPATH=. python -m benchmark.run \
  --scenario crasm_gate \
  --out artifacts/crasm_gate
```

Run the complete benchmark suite with Docker:

```bash
docker compose --profile evaluation up --build \
  --abort-on-container-exit \
  --exit-code-from evaluation
```

## Publication-grade evaluation

The research runner creates independent seed streams for benchmark generation, hard-negative construction, model inference, and held-out split generation.

```bash
PYTHONPATH=. python -m benchmark.research.multiseed \
  --replicates 30 \
  --publication \
  --batch-id paper_30seed
```

Publication claims should use replicate-level confidence intervals. Rows inside a single generated benchmark are not independent experimental replications.

Expected research artifacts include:

```text
manifest.json
replicate_metrics.csv
summary.json
summary.csv
REPORT.md
```

## Official-source evaluation

The real-world preparation workflow supports commit-pinned upstream OPC UA and AAS artifacts and produces an expert-annotation queue:

```bash
PYTHONPATH=. python -m benchmark.real_world.run
```

The workflow intentionally does **not** fabricate real-world accuracy. Accuracy is reported only after independent expert gold mappings are available.

## External baselines

AgreementMakerLight and LogMap adapters are supported through explicit local commands. Missing external matchers are reported as unavailable/skipped; the repository does not silently substitute another algorithm.

See [`docs/RESEARCH_EVALUATION.md`](docs/RESEARCH_EVALUATION.md).

## Naming and compatibility

The public nomenclature is now stable:

- **CRASM** — deterministic method;
- **CRASM-Gate** — complete selectively model-assisted framework;
- `crasm` — deterministic runtime mode;
- `crasm_gate` — model-assisted runtime mode.

Older names such as `CRASM+LLM`, `crasm_llm`, `full_framework`, and `agentic_interpreter` may still appear in frozen artifacts or the compatibility implementation. They are **not** the preferred names for new code, reports, figures, or papers.

See [`docs/NOMENCLATURE.md`](docs/NOMENCLATURE.md) for the complete mapping.

## Repository layout

```text
crasm/              public CRASM API, mode names, and CLI facade
isynkgr/            compatibility implementation namespace
benchmark/          benchmark runners, ablations, reports, research protocols
datasets/           controlled benchmark fixtures and manifests
docs/               architecture, scientific scope, evaluation, nomenclature
tests/              unit and scientific-contract tests
docker/             reproducible runtime and research containers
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
2. Use **CRASM-Gate** for the complete selectively model-assisted framework.
3. Describe the model as **gated, candidate-constrained assistance**, not as the owner of the mapping loop.
4. Keep candidate-constrained claims separate from unrestricted schema discovery.
5. Report clean component ablations that retain the role interpreter unless role interpretation itself is removed.
6. Report model invocation rate and latency in addition to mapping quality for CRASM-Gate.
7. Re-run the benchmark after ablation-definition changes before reusing paper tables.
8. Treat official AAS/OPC UA source preparation as real-world evidence, not real-world accuracy, until expert gold mappings exist.
9. Treat the ISO 15926 adapter as an ISO-15926-style projection unless normative Part 2/Part 4 data is actually used.

## Name

**CRASM** = **C**onstraint- and **R**ole-**A**ware **S**emantic **M**apping.

**CRASM-Gate** = the gated model-assistance framework built on CRASM.

## Marginal value analysis companion (v0.5.0)

The [research companion](research/marginal-value-analysis/README.md) reproduces the secondary analysis of the archived 1,440-case benchmark: correction and regression bounds, retrospective routing, retrieval-prefix bounds and cost–quality trade-offs. It uses aggregate data, not a new inference experiment. The core mapper version remains unchanged.

## Citation

- [Release 0.5.0](https://github.com/vtavakkoli/CRASM-Gate/releases/tag/0.5.0): [10.5281/zenodo.24938966](https://doi.org/10.5281/zenodo.24938966) (version-specific software archive).
- [Latest-version DOI](https://doi.org/10.5281/zenodo.24938965): 10.5281/zenodo.24938965.

For reproducible research, cite the version-specific archive rather than the moving latest-version DOI.


```bibtex
@misc{crasm2026software,
  author = {Mohsenzadegan, Kabeh and Tavakkoli, Vahid and Kyamakya, Kyandoghere},
  title = {{CRASM-Gate}: Industrial Semantic Mapping and Marginal Value Analysis},
  year = {2026},
  publisher = {Zenodo},
  howpublished = {Software, version 0.5.0},
  doi = {10.5281/zenodo.24938966},
  url = {https://doi.org/10.5281/zenodo.24938966}
}
```

Also cite the [original CRASM-Gate study](https://doi.org/10.48550/arXiv.2609.37458) when discussing the architecture or historical benchmark.

## Reproduce the secondary analysis

```bash
cd research/marginal-value-analysis
python -m unittest discover -s tests -v
python analysis.py --output results/summary.json
python -m pip install -r requirements.txt
python make_figures.py
```

The companion uses aggregate transcriptions and requires no access to the original language model endpoint. See its [data provenance notes](research/marginal-value-analysis/data/README.md) for limitations.

## License and contributing

The repository is distributed under the [MIT license](LICENSE). Report implementation issues or reproducibility questions via [GitHub Issues](https://github.com/vtavakkoli/CRASM-Gate/issues). Include the software version, command, configuration, and relevant logs when reporting an issue.
