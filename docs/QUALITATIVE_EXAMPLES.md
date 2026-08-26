# Qualitative Examples

This file is populated from exported run artifacts under `artifacts/<run_id>/predictions/*`.

## Status

No fabricated examples are included in source control. After running:

- `docker compose --profile full up --build full-run`
- or `python -m benchmark.orchestrate`

use `predictions/sample_results.jsonl`, `predictions/decision_trace.jsonl`, and `error_analysis.json` to select and document:

1. one case where CRASM's role-aware interpretation resolves an origin/destination ambiguity;
2. one case where deterministic rules materially change the decision;
3. one case where retrieval materially changes the decision;
4. one case where **CRASM-Gate invokes model assistance and improves or repairs the deterministic decision**;
5. one case where CRASM-Gate correctly does **not** invoke the model because CRASM is already decisive;
6. one failure case with a precise explanation and validation trace.

For CRASM-Gate examples, record the gate reason, top candidate scores before invocation, model output, post-normalization candidate, and final deterministic validation result. This makes the role of model assistance auditable rather than anecdotal.
