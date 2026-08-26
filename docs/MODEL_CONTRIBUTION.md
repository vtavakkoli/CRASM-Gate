# Semantic Graph-Calibrated Comparison Model

This document describes the `semantic_graph_calibrated` comparison configuration. It is **not** the primary CRASM contribution and should not be confused with CRASM-Gate.

## Problem

Industrial cross-standard schema mapping often fails when labels are similar but semantically different, or when several target candidates are plausible. A high-recall system can therefore create unsafe false-positive mappings.

## Comparison model

The `semantic_graph_calibrated` scenario uses a calibrated deterministic ranker combining:

- semantic label normalization;
- graph/context overlap;
- parent-path evidence;
- unit compatibility;
- datatype compatibility;
- rule support;
- retrieval support;
- signal-family matching;
- ambiguity penalty;
- confidence-margin rejection.

## Core intuition

The ranker should only emit a mapping when there is enough multi-source evidence. Otherwise, it returns `no_match`.

```text
score = f(label_semantics,
          graph_context,
          unit_compatibility,
          datatype_compatibility,
          rule_evidence,
          retrieval_evidence,
          ambiguity_penalty)
```

The final score is converted into a calibrated confidence and filtered by threshold and margin.

## Role in the CRASM paper

Use **Semantic Graph Calibrated** as a deterministic comparison model in benchmark tables. The proposed-method rows are:

- **CRASM** — deterministic constraint- and role-aware method;
- **CRASM-Gate** — complete selectively model-assisted framework.

This separation keeps the paper's contribution hierarchy clear.
