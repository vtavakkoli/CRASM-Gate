# CRASM Delivery and Operations Guide

This guide describes the supported delivery surface of **CRASM** and **CRASM-Gate**. The scientific benchmark and experiment harness live under `benchmark/`, `datasets/`, and the research tests.

## 1. Runtime installation

For library/CLI use without research plotting dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e .
```

For development and benchmark work:

```bash
pip install -e ".[dev]"
```

## 2. Public Python API

New code should use the `crasm` facade and stable mode constants:

```python
from crasm import CRASM_GATE_MODE, CRASM_MODE, Translator, TranslatorConfig

translator = Translator(TranslatorConfig(seed=42))

result = translator.translate(
    "opcua",
    "aas",
    "datasets/v1/opcua/synthetic/opcua_000.xml",
    mode=CRASM_MODE,
    target_candidates=[
        "aas://asset-a/submodel/default/element/temperature",
        "aas://asset-a/submodel/default/element/pressure",
    ],
)

gated_result = translator.translate(
    "opcua",
    "aas",
    "datasets/v1/opcua/synthetic/opcua_000.xml",
    mode=CRASM_GATE_MODE,
    target_candidates=[
        "aas://asset-a/submodel/default/element/temperature",
        "aas://asset-a/submodel/default/element/pressure",
    ],
)
```

The public facade normalizes common standard names such as `OPC UA`, `IEC 61499`, `IEEE 1451`, and `ISO 15926` to canonical internal identifiers. The historical `isynkgr` import namespace remains a compatibility surface for existing scripts and frozen research artifacts.

## 3. Command-line interface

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

Candidate files may contain either one target path per line or JSONL objects with a `target_path` or `path` field. Use `crasm-translate --help` for the complete CLI contract. Legacy `isynkgr-*` commands remain compatibility aliases, but all benchmark and sample-generation commands now delegate to the canonical top-level benchmark stack.

## 4. Execution modes

### CRASM

`crasm` is deterministic and does not require a generative model endpoint.

### CRASM-Gate

`crasm_gate` retains the deterministic CRASM path and enables selective, candidate-constrained model assistance. A model call is made only when the confidence/disagreement gate requests escalation. The result still passes deterministic validation.

Before operational use of CRASM-Gate:

1. pin the selected model and runtime version;
2. verify endpoint connectivity;
3. capture model name, seed, thresholds, and component flags;
4. record model invocation rate and latency;
5. test behavior when the model endpoint is unavailable or returns unusable output.

The old modes `crasm_llm` and `crasm+llm` are deprecated aliases for `crasm_gate`.

## 5. Quality gates

```bash
make lint-delivery
make unit-test
make research-test
make test
python -m build
```

## 6. Benchmark and Docker workflows

The supported local benchmark entry points are:

```bash
make benchmark-crasm
make benchmark-gate
make research-smoke
make research-publication
```

The repository uses one shared SUT image at `docker/sut/Dockerfile`, a production-style runtime image at `docker/runtime/Dockerfile`, and a self-contained scientific evaluation image at `docker/evaluation/Dockerfile`.

Useful Docker commands are:

```bash
make docker-sample-validate
make docker-full-run
make docker-run-scenario
make evaluation-smoke
make evaluation
```

The single-scenario Docker service defaults to CRASM. Override it with:

```bash
CRASM_SCENARIO=crasm_gate docker compose --profile scenario up --build run-scenario
```

## 7. Release checklist

Before tagging a delivery release:

1. run `make check`;
2. confirm GitHub Actions workflows are green;
3. verify `crasm-translate --help` from a clean virtual environment;
4. run one deterministic CRASM translation smoke test;
5. run one CRASM-Gate smoke test against the pinned model endpoint;
6. verify the legacy `isynkgr-translate --help` alias if compatibility is part of the release;
7. review `docs/SCIENTIFIC_SCOPE.md` so release notes do not overstate standards conformance;
8. review `docs/NOMENCLATURE.md` so public naming is consistent;
9. build the source/wheel artifacts with `python -m build`.

## 8. Stability boundary

The preferred public delivery surface is:

- `crasm.Translator`;
- `crasm.TranslatorConfig`;
- `crasm.CRASM_MODE`;
- `crasm.CRASM_GATE_MODE`;
- `crasm-translate`;
- `crasm-benchmark`;
- `crasm-gen-samples`;
- canonical mapping/result contracts returned by the translator.

The `isynkgr` namespace and historical strategy identifiers are compatibility surfaces. Modules under `benchmark/` and experiment-specific helpers are research interfaces and may evolve independently of the public runtime API.
