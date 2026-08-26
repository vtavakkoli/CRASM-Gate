# Extending CRASM

Extensions should preserve the separation between the deterministic **CRASM** core and the selectively model-assisted **CRASM-Gate** framework.

## Add a standard

1. implement the adapter protocol and canonical node/edge conversion;
2. add protocol-valid path normalization and validation;
3. add representative source fixtures;
4. add mapping candidates and hard negatives without leaking the gold target;
5. add parser, path, and end-to-end tests;
6. document whether the adapter is normative or only a simplified projection.

## Add rules or semantic features

- keep features inspectable in the decision trace;
- document thresholds/weights;
- add an ablation only if the component can be removed independently;
- avoid benchmark-specific shortcuts that encode gold structure.

## Extend CRASM-Gate

A new model provider or gating policy must preserve these invariants:

- model calls are selective, not implicitly always-on;
- the candidate universe remains bounded;
- arbitrary target-path invention is rejected or normalized away;
- deterministic validation retains final authority;
- invocation reason, latency, and model metadata are traceable.

## Benchmark integration

Update the benchmark manifest/configuration, add scientific-contract tests, and ensure publication-facing names follow [`NOMENCLATURE.md`](NOMENCLATURE.md).
