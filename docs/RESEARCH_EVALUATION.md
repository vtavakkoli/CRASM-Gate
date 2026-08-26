# CRASM Research Evaluation Protocol

This document defines the publication-grade evaluation contract for **CRASM (Constraint- and Role-Aware Semantic Mapping)**. The goal is to separate independent experimental replication from repeated measurements inside one generated benchmark and to keep component attribution scientifically clean.

## Primary scientific hypothesis

The central hypothesis is that **constraint-aware deterministic semantic interpretation, explicit destination/origin role reasoning, and structural validation provide the dominant performance gain**, while a selectively gated LLM is useful as an uncertainty/disagreement resolver rather than as the primary mapping engine.

The primary comparison is:

- **CRASM** — deterministic proposed method;
- **CRASM+LLM** — the same method with selectively gated schema-constrained LLM assistance.

Historical internal benchmark IDs are retained only for artifact compatibility: `agentic_interpreter` corresponds to CRASM and `full_framework` corresponds to CRASM+LLM.

## Clean ablation contract

Ablations must remove one named mechanism at a time. The publication-facing ablations are:

- **CRASM w/o Role Interpreter** — rules + retrieval, no role interpreter, no LLM;
- **CRASM w/o Rules** — retrieval + role interpreter, no rules, no LLM;
- **CRASM w/o Retrieval** — rules + role interpreter, no retrieval, no LLM.

This is intentionally different from the older benchmark semantics, where the no-rules and no-retrieval variants did not explicitly retain the role interpreter. Therefore, historical ablation values must not be reused as results for the corrected CRASM ablations. Re-run the benchmark and regenerate tables.

## Independent-replicate protocol

Use 20–30 independently generated benchmark replicates. The default publication command uses 30:

```bash
PYTHONPATH=. python -m benchmark.research.multiseed \
  --replicates 30 \
  --publication \
  --batch-id paper_30seed
```

Each replicate receives deterministic but independent seed streams for benchmark generation/hard-negative construction, LLM inference, and held-out split construction. The exact plan is written to `manifest.json` before results are interpreted.

### Statistical unit

The statistical unit is an **independently generated benchmark replicate**. Pair-level observations are averaged inside each replicate/configuration first. Two-sided 95% Student-t confidence intervals are then computed across those independent replicate means.

Do not calculate a narrow confidence interval by treating all 240 rows, all six pairs, or all configuration-level evaluations from one generated benchmark as independent replications.

### Required publication outputs

The runner writes:

- `manifest.json` — protocol, independent seed streams, status, and dataset fingerprints;
- `replicate_metrics.csv` — every pair/configuration/replicate metric;
- `summary.json` — complete confidence-interval objects;
- `summary.csv` — compact paper-ready aggregate table;
- `REPORT.md` — human-readable result summary.

A publication batch is considered complete only when every requested replicate succeeds. `--publication` therefore exits non-zero if any replicate fails.

## Generalization protocol

Two complementary held-out protocols are provided in `benchmark.research.splits`.

### Unseen template

Entire `template_id` groups are assigned to either calibration/build or test. The helper explicitly checks that no group occurs on both sides.

```bash
PYTHONPATH=. python -m benchmark.research.splits \
  --input records.jsonl \
  --output artifacts/splits/template \
  --mode unseen-template \
  --group-key template_id \
  --holdout-fraction 0.20 \
  --seed 2026
```

### Leave-one-standard-out

For each standard, one fold contains that standard only on the evaluation side:

```bash
PYTHONPATH=. python -m benchmark.research.splits \
  --input records.jsonl \
  --output artifacts/splits/standard \
  --mode leave-one-standard-out \
  --standard-key source_standard
```

CRASM is largely rule/ranking based rather than an end-to-end learned model. Consequently, “train” in these split artifacts means configuration/calibration/reference material. The held-out side must not be used to tune thresholds, rules, prompts, candidate policies, or model selection.

## External ontology/schema baselines

The repository supports AgreementMakerLight (AML) and LogMap via explicit local command adapters. Binaries are not vendored because command-line packaging differs by version and upstream licensing must be respected.

The adapter performs four deterministic steps:

1. exports normalized source/target records to minimal OWL vocabularies;
2. invokes the exact command configured in `AML_COMMAND` or `LOGMAP_COMMAND`;
3. parses Alignment API RDF output;
4. normalizes mappings back to source/target IDs for common evaluation.

Command templates must contain `{source}`, `{target}`, and `{output}` placeholders, for example:

```bash
export AML_COMMAND='<installed AML invocation> {source} {target} {output}'
export LOGMAP_COMMAND='<installed LogMap invocation> {source} {target} {output}'
```

The examples above are intentionally placeholders rather than guessed CLI syntax. Configure the command documented by the exact matcher release used in the experiment, and record that release in the paper/reproducibility manifest.

If the required environment variable is absent, the runner returns a visible `skipped` result. In strict evaluation pipelines use `--strict` so a missing external baseline fails the run rather than silently disappearing.

## Recommended paper tables

At minimum report:

- CRASM and CRASM+LLM;
- CRASM w/o Role Interpreter;
- CRASM w/o Rules;
- CRASM w/o Retrieval;
- LLM-only, RAG-only, rules-only, embedding and semantic-graph baselines;
- mean F1 with 95% CI across independent replicates;
- validity pass rate with 95% CI;
- per-sample latency with 95% CI;
- per-pair and per-difficulty breakdowns;
- AML and LogMap on the expert-annotated real-world subset;
- unseen-template and leave-one-standard-out results.

Also report LLM invocation rate and token usage when available. A gated model that matches deterministic quality but is rarely invoked tells a different deployment story from an LLM that runs for every sample.

## Naming in papers and reports

Use **CRASM** and **CRASM+LLM** in figures, tables, captions, and prose. The raw IDs `agentic_interpreter` and `full_framework` may appear only when identifying historical artifact directories or exact machine-readable configuration keys.

Avoid describing CRASM as an autonomous agentic system. The implementation uses deterministic interpretation and validation, and the optional LLM is bounded by candidate and output contracts.

## Claims that are not supported automatically

The code does not turn candidate-constrained evaluation into unrestricted schema discovery. It also does not turn validator pass rates into universal standards conformance. Official-source ingestion is real-world evidence, but accuracy claims require independently annotated gold mappings. These boundaries should remain explicit in the paper.
