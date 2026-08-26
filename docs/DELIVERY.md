# CRASM Delivery and Operations Guide

This guide describes the supported delivery surface of **CRASM — Constraint- and Role-Aware Semantic Mapping**. The scientific benchmark and experiment harness remain available under `benchmark/`, `datasets/`, and the research tests.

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

New code should use the CRASM facade:

```python
from crasm import Translator, TranslatorConfig

translator = Translator(TranslatorConfig(seed=42))
result = translator.translate(
    "opcua",
    "aas",
    "datasets/v1/opcua/synthetic/opcua_000.xml",
    mode="crasm",
    target_candidates=[
        "aas://asset-a/submodel/default/element/temperature",
        "aas://asset-a/submodel/default/element/pressure",
    ],
)
print(result.model_dump_json(indent=2))
```

Use `mode="crasm_llm"` for CRASM+LLM. The public facade normalizes common names such as `OPC UA`, `IEC 61499`, `IEEE 1451`, and `ISO 15926` to the canonical internal identifiers.

The historical `isynkgr` import namespace remains supported for compatibility with existing scripts and frozen research artifacts.

## 3. Command-line interface

```bash
crasm-translate opcua aas datasets/v1/opcua/synthetic/opcua_000.xml \
  --mode crasm \
  --candidate-file candidates.jsonl \
  --output result.json
```

Candidate files may contain either one target path per line or JSONL objects with a `target_path` or `path` field.

Use `crasm-translate --help` for the complete CLI contract. Legacy `isynkgr-*` commands remain installed as compatibility aliases.

## 4. CRASM and LLM-enabled modes

`crasm` is the deterministic proposed method and does not require a generative LLM. `crasm_llm` adds a selectively gated, schema-constrained LLM path while retaining the same deterministic role interpretation and validation stack.

Before production use, pin the selected model and runtime configuration, verify endpoint connectivity, and capture the model name, seed, and component flags in deployment configuration.

## 5. Quality gates

Delivery-focused checks:

```bash
make lint-delivery
make unit-test
python -m build
```

Scientific-contract check:

```bash
make research-test
```

Full repository tests remain available with:

```bash
make test
```

## 6. Docker and reproducible research

Typical commands include:

```bash
make docker-sample-validate
make docker-full-run
make docker-run-scenario
make benchmark-small
make benchmark-full
```

The scenario service defaults to CRASM. Override it with `CRASM_SCENARIO=crasm_llm` or another supported public scenario alias.

## 7. Release checklist

Before tagging a delivery release:

1. run `make check`;
2. confirm both GitHub Actions workflows are green;
3. verify `crasm-translate --help` from a clean virtual environment;
4. verify the legacy `isynkgr-translate --help` alias if backward compatibility is part of the release;
5. run one deterministic CRASM translation smoke test;
6. if CRASM+LLM is shipped, verify the pinned Ollama model and endpoint configuration;
7. review `docs/SCIENTIFIC_SCOPE.md` so release notes do not overstate standards conformance;
8. build the source/wheel artifacts with `python -m build`.

## 8. Stability boundary

The preferred public delivery surface is:

- `crasm.Translator`;
- `crasm.TranslatorConfig`;
- `crasm-translate`;
- `crasm-benchmark`;
- canonical mapping/result contracts returned by the translator.

The `isynkgr` namespace and `isynkgr-*` commands are compatibility surfaces. Modules under `benchmark/` and experiment-specific helpers are research interfaces and may evolve independently of the public runtime API.
