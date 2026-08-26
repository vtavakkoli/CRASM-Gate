# Benchmarks

The benchmark suite evaluates candidate-constrained cross-standard semantic mapping for **CRASM**, **CRASM-Gate**, clean ablations, and comparison baselines.

## Primary outcomes

- exact mapping precision, recall, and F1;
- structural/contract validity;
- explicit `no_match` behavior;
- latency per sample;
- robustness by pair and difficulty;
- independent-replicate confidence intervals.

For **CRASM-Gate**, also report model invocation rate and model-associated latency/token usage when available. CRASM-Gate is a selective escalation framework, so model-call frequency is part of the method evaluation.

## Primary methods

- **CRASM** — deterministic proposed method;
- **CRASM-Gate** — complete selectively model-assisted framework.

## Clean ablations

- **CRASM w/o Role Interpreter**;
- **CRASM w/o Rules**;
- **CRASM w/o Retrieval**.

The no-rules and no-retrieval variants retain the role-aware interpreter so each ablation removes one named mechanism at a time.

## Outputs

The harness emits machine-readable and paper-oriented CSV, JSON, Markdown, and HTML artifacts. Publication runs should use independent benchmark generations and replicate-level confidence intervals.

See [`RESEARCH_EVALUATION.md`](RESEARCH_EVALUATION.md), [`SCENARIO_MATRIX.md`](SCENARIO_MATRIX.md), and [`NOMENCLATURE.md`](NOMENCLATURE.md).
