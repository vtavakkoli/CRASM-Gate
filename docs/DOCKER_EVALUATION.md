# One-command Docker evaluation

The `evaluation` Docker Compose profile is the repository's single automated evaluation entry point for CRASM and CRASM-Gate.

## Default evaluation

With Ollama running on the host and the configured model available:

```bash
docker compose --profile evaluation up --build \
  --abort-on-container-exit \
  --exit-code-from evaluation
```

or use the Makefile wrapper:

```bash
make evaluation
```

The current Compose default is **`single` mode**: one complete benchmark generation. This is intentional for routine development because a publication run is substantially more expensive.

## Publication evaluation

A paper-grade run must be requested explicitly:

```bash
EVALUATION_MODE=publication \
EVALUATION_REPLICATES=30 \
docker compose --profile evaluation up --build \
  --abort-on-container-exit \
  --exit-code-from evaluation
```

On PowerShell:

```powershell
$env:EVALUATION_MODE="publication"
$env:EVALUATION_REPLICATES="30"
docker compose --profile evaluation up --build --abort-on-container-exit --exit-code-from evaluation
```

Publication mode enforces 20–30 independent benchmark generations and reports replicate-level uncertainty.

## Evaluation filesystem isolation

The evaluation image contains its own copy of the repository code and `datasets/`. The profile deliberately does **not** bind-mount the host checkout over `/app` and does not mount `datasets/` read-only. Dataset validation may regenerate stale fixtures, so it requires a writable container-local dataset tree.

Only persistent outputs are mounted back to the host:

```text
./artifacts        -> /app/artifacts
./results          -> /app/results
./.cache/isynkgr  -> /app/.cache/isynkgr
./external_tools  -> /external_tools (read-only)
```

The `.cache/isynkgr` path is retained as an implementation-compatibility cache location; it is not the public project name.

## What the profile executes

The evaluation container performs the following stages in order and stops on failure of a required stage:

1. full Python test suite;
2. Python package build;
3. model capability preflight when the selected mode requires it;
4. pinned official OPC UA/AAS source download, Git-blob verification, and normalization;
5. leakage-resistant unseen-template split over official records;
6. AgreementMakerLight and LogMap when configured;
7. independent-replicate benchmark;
8. explicit expert-gold availability gate for real-world accuracy.

The benchmark includes both **CRASM** and **CRASM-Gate** together with the configured ablations and baselines.

## CRASM-Gate interpretation

CRASM-Gate is the complete model-assisted framework, but its model branch is selective. Model preflight verifies that the configured endpoint is usable; it does not imply that every benchmark row will trigger a model call.

Paper reports should include the model invocation rate in addition to F1, validity, and latency.

## External baselines

AML and LogMap are optional by default. Their absence is written as `skipped`, not silently replaced.

To require them:

```bash
EVALUATION_REQUIRE_EXTERNAL_BASELINES=1 docker compose --profile evaluation up
```

On PowerShell:

```powershell
$env:EVALUATION_REQUIRE_EXTERNAL_BASELINES="1"
docker compose --profile evaluation up
```

## Fast smoke mode

Smoke mode uses two independently generated fast-profile replicates and skips the external model preflight:

```bash
EVALUATION_MODE=smoke docker compose --profile evaluation up --build
```

or:

```bash
make evaluation-smoke
```

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `EVALUATION_MODE` | `single` | `single`, `publication`, or `smoke` |
| `EVALUATION_REPLICATES` | mode-specific | 1 in single, 30 in publication, 2 in smoke |
| `EVALUATION_MASTER_SEED` | `2026` | master seed for independent streams |
| `EVALUATION_BATCH_ID` | `complete_evaluation` | result batch directory name |
| `MODEL_NAME` | `gemma4:e2b` | model used by CRASM-Gate / LLM baselines |
| `OLLAMA_BASE_URL` | `http://host.docker.internal:11434` | host model endpoint |
| `EVALUATION_REAL_WORLD_OFFLINE` | `0` | use only already cached official artifacts |
| `AML_COMMAND` | empty | installed AML command template |
| `LOGMAP_COMMAND` | empty | installed LogMap command template |
| `EVALUATION_REQUIRE_EXTERNAL_BASELINES` | `0` | fail if AML/LogMap are unavailable |
| `EVALUATION_GOLD_FILE` | `artifacts/real_world/official_pinned/expert_gold.jsonl` | expert-gold presence check |

External matcher command templates must contain `{source}`, `{target}`, and `{output}`.

## Outputs

Unified evaluation dashboard:

```text
artifacts/evaluation/<batch-id>/REPORT.html
```

Machine-readable execution state and logs:

```text
artifacts/evaluation/<batch-id>/manifest.json
artifacts/evaluation/<batch-id>/logs/
```

Independent benchmark results:

```text
artifacts/research/<batch-id>/
```

Official-source artifacts:

```text
artifacts/real_world/official_pinned/
```

## Troubleshooting

If an old image produced a read-only filesystem error while regenerating `datasets/v1`, rebuild without cache once:

```bash
git pull
docker compose --profile evaluation build --no-cache evaluation
docker compose --profile evaluation up
```

If the build reports a missing `iso15926` adapter, the local checkout is stale or incomplete. The evaluation image validates the required adapters during image construction so this is detected before a long experiment begins.

## Scientific boundary

The automated pipeline deliberately does not manufacture expert gold mappings. Official OPC UA/AAS ingestion, normalization, and candidate preparation are automated, but real-world accuracy/F1 must only be reported after independent expert annotation is completed and frozen.

See [`SCIENTIFIC_SCOPE.md`](SCIENTIFIC_SCOPE.md) and [`NOMENCLATURE.md`](NOMENCLATURE.md).
