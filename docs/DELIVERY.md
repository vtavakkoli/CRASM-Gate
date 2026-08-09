# Delivery and Operations Guide

This guide describes the supported delivery surface of Agentic-ISynKGR. The scientific benchmark and experiment harness remain available under `benchmark/`, `benchmarks/`, `datasets/`, and the existing research tests.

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

```python
from isynkgr import Translator, TranslatorConfig

translator = Translator(TranslatorConfig(seed=42))
result = translator.translate(
    "opcua",
    "aas",
    "datasets/v1/opcua/synthetic/opcua_000.xml",
    mode="agentic_interpreter",
    target_candidates=[
        "aas://asset-a/submodel/default/element/temperature",
        "aas://asset-a/submodel/default/element/pressure",
    ],
)
print(result.model_dump_json(indent=2))
```

The public facade normalizes common names such as `OPC UA`, `IEC 61499`, `IEEE 1451`, and `ISO 15926` to the canonical internal identifiers.

## 3. Command-line interface

```bash
isynkgr-translate opcua aas datasets/v1/opcua/synthetic/opcua_000.xml \
  --mode agentic_interpreter \
  --candidate-file candidates.jsonl \
  --output result.json
```

Candidate files may contain either one target path per line or JSONL objects with a `target_path` or `path` field.

Use `isynkgr-translate --help` for the complete CLI contract.

## 4. LLM-enabled modes

The deterministic `agentic_interpreter`, rule, retrieval, embedding, and semantic-graph modes do not require a generative LLM. LLM-enabled modes use the configured Ollama endpoint and model.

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

The delivery CI intentionally does not rewrite or lint-gate historical research/benchmark code. This keeps experiment artifacts stable while enforcing a clean public API and CLI surface.

## 6. Docker and reproducible research

The existing Docker Compose services and research workflows are preserved. Typical commands include:

```bash
make docker-sample-validate
make docker-full-run
make benchmark-small
make benchmark-full
```

These are research/benchmark workflows rather than the minimal runtime delivery path.

## 7. Release checklist

Before tagging a delivery release:

1. run `make check`;
2. confirm both GitHub Actions workflows are green;
3. verify `isynkgr-translate --help` from a clean virtual environment;
4. run one deterministic translation smoke test;
5. if an LLM-enabled mode is shipped, verify the pinned Ollama model and endpoint configuration;
6. review `docs/SCIENTIFIC_SCOPE.md` so release notes do not overstate standards conformance;
7. build the source/wheel artifacts with `python -m build`.

## 8. Stability boundary

The supported delivery surface is:

- `isynkgr.Translator`;
- `isynkgr.TranslatorConfig`;
- `isynkgr-translate`;
- canonical mapping/result contracts returned by the translator.

Modules under `benchmark/`, `benchmarks/`, and experiment-specific helpers are research interfaces and may evolve independently of the public runtime API.
