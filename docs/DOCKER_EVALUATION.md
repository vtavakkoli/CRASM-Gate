# One-command Docker evaluation

The `evaluation` Docker Compose profile is the single entry point for the repository's automatable publication evaluation.

## Publication evaluation

With Ollama running on the host and the configured model available:

```bash
docker compose --profile evaluation up
```

The first run builds `docker/evaluation/Dockerfile` automatically if the image does not exist. After repository or dependency changes, force a rebuild with:

```bash
docker compose --profile evaluation up --build
```

For strict shell/CI exit-code propagation, the Makefile wrapper adds Compose's exit-code flags:

```bash
make evaluation
```

The default mode is `publication`. It runs 30 independent benchmark generations and enforces the publication protocol.

## Evaluation filesystem isolation

The evaluation image contains its own copy of the repository code and `datasets/`. The profile deliberately does **not** bind-mount the host checkout over `/app` and does not mount `datasets/` read-only. Dataset validation may detect an older fixture schema and regenerate synthetic/semi-real fixtures; it therefore requires a writable container-local dataset tree.

Only persistent outputs are mounted back to the host:

```text
./artifacts        -> /app/artifacts
./results          -> /app/results
./.cache/isynkgr  -> /app/.cache/isynkgr
./external_tools  -> /external_tools (read-only)
```

This prevents evaluation tests from mutating the checked-out host dataset while still preserving reports, metrics, official-source caches and optional matcher tools.

## What the profile executes

The evaluation container performs the following stages in order and stops on failure of a required stage:

1. full Python test suite;
2. Python package build;
3. LLM capability preflight against the configured Ollama endpoint;
4. pinned official OPC UA/AAS source download, Git-blob verification and normalization;
5. leakage-resistant unseen-template split over the official AAS records;
6. AgreementMakerLight and LogMap when `AML_COMMAND` / `LOGMAP_COMMAND` are configured;
7. independent-replicate benchmark with 95% Student-t confidence intervals;
8. explicit real-world expert-gold gate.

AML and LogMap are optional by default. Their absence is written as `skipped`, not silently replaced. To make them mandatory:

```bash
EVALUATION_REQUIRE_EXTERNAL_BASELINES=1 docker compose --profile evaluation up
```

On PowerShell:

```powershell
$env:EVALUATION_REQUIRE_EXTERNAL_BASELINES="1"
docker compose --profile evaluation up
```

## Fast end-to-end smoke mode

Smoke mode uses two independently generated fast-profile replicates and skips the external LLM preflight:

```bash
EVALUATION_MODE=smoke docker compose --profile evaluation up
```

or:

```bash
make evaluation-smoke
```

PowerShell:

```powershell
$env:EVALUATION_MODE="smoke"
docker compose --profile evaluation up
```

If `EVALUATION_REPLICATES` is unset, publication mode defaults to 30 and smoke mode defaults to 2.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `EVALUATION_MODE` | `publication` | `publication` or `smoke` |
| `EVALUATION_REPLICATES` | mode-specific | 30 in publication, 2 in smoke |
| `EVALUATION_MASTER_SEED` | `2026` | master seed for independent streams |
| `EVALUATION_BATCH_ID` | `complete_evaluation` | result batch directory name |
| `MODEL_NAME` | `gemma4:e2b` | Ollama model used by the LLM path |
| `OLLAMA_BASE_URL` | `http://host.docker.internal:11434` | host Ollama endpoint |
| `EVALUATION_REAL_WORLD_OFFLINE` | `0` | use only already cached official artifacts |
| `AML_COMMAND` | empty | installed AML command template |
| `LOGMAP_COMMAND` | empty | installed LogMap command template |
| `EVALUATION_REQUIRE_EXTERNAL_BASELINES` | `0` | fail if AML/LogMap are unavailable |
| `EVALUATION_GOLD_FILE` | `artifacts/real_world/official_pinned/expert_gold.jsonl` | expert-gold file presence check |

External matcher command templates must contain `{source}`, `{target}`, and `{output}`. Tools can be placed under the ignored local `external_tools/` directory, which is mounted read-only inside the container at `/external_tools`.

## Outputs

The unified dashboard is written to:

```text
artifacts/evaluation/<batch-id>/REPORT.html
```

Machine-readable execution state and per-stage logs are written to:

```text
artifacts/evaluation/<batch-id>/manifest.json
artifacts/evaluation/<batch-id>/logs/
```

The independent benchmark remains in:

```text
artifacts/research/<batch-id>/
```

The official standards artifacts remain in:

```text
artifacts/real_world/official_pinned/
```

## Troubleshooting after updating the evaluation profile

If a previous local checkout/image produced `Read-only file system` while regenerating `datasets/v1`, update the branch and rebuild without cache once:

```bash
git pull
docker compose --profile evaluation build --no-cache evaluation
docker compose --profile evaluation up
```

If the build reports a missing `iso15926` adapter, the local checkout is stale or incomplete. The evaluation image now validates the required `opcua`, `aas`, `iec61499`, `ieee1451`, and `iso15926` adapters during image construction, so this is detected before the long experiment begins.

## Scientific boundary

The automated pipeline deliberately does not manufacture expert gold mappings. Official OPC UA/AAS ingestion, normalization and candidate preparation are automated, but real-world accuracy/F1 must only be reported after independent expert annotation is completed and frozen. The HTML report therefore shows this as an explicit gate rather than a false pass.
