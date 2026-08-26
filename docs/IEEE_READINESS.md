# Publication-Readiness Checklist

This repository evaluates **CRASM** and **CRASM-Gate** for candidate-constrained semantic mapping across heterogeneous industrial standards.

## Proposed methods

- **CRASM** — deterministic Constraint- and Role-Aware Semantic Mapping.
- **CRASM-Gate** — complete selectively model-assisted framework built on CRASM.

Do not use `CRASM+LLM` in new paper text. See [`NOMENCLATURE.md`](NOMENCLATURE.md).

## Problem definition

The benchmark evaluates bounded candidate selection, contextual-role interpretation, implemented structural admissibility, and explicit `no_match` behavior. It is not an unrestricted ontology-discovery benchmark.

## Dataset protocol

The controlled benchmark covers directed mappings among:

- OPC UA;
- Asset Administration Shell (AAS);
- IEEE 1451;
- IEC 61499;
- an ISO 15926-style projection.

Difficulty levels use controlled candidate counts and hard negatives, including same-signal distractors and origin-context decoys. Candidate order is shuffled so a first-candidate heuristic cannot solve the task.

## Required primary comparisons

A publication table should include at least:

1. **CRASM-Gate**;
2. **CRASM**;
3. **CRASM w/o Role Interpreter**;
4. **CRASM w/o Rules**;
5. **CRASM w/o Retrieval**;
6. LLM-only;
7. RAG-only;
8. Rules-only;
9. Embedding Similarity;
10. Semantic Graph Calibrated.

Where external expert gold is available, also report AgreementMakerLight and LogMap on the same subset.

## Required metrics

Report:

- precision, recall, and F1;
- validity pass rate;
- latency per sample;
- per-pair breakdown;
- per-difficulty breakdown;
- no-match performance where applicable;
- **model invocation rate for CRASM-Gate**;
- model latency/token usage for invoked cases when available.

The model-call rate is essential: CRASM-Gate is a selective escalation framework, not an always-on LLM pipeline.

## Replication and uncertainty

Use independent benchmark generations as the statistical unit.

Publication mode should use 20–30 independent replicates (30 recommended) and report two-sided 95% confidence intervals over replicate-level means. Do not treat rows from one generated benchmark as independent experimental replications.

Recommended command:

```bash
PYTHONPATH=. python -m benchmark.research.multiseed \
  --replicates 30 \
  --publication \
  --batch-id paper_30seed
```

## Ablation validity

The clean CRASM ablation contract is:

| Method | Rules | Retrieval | Role interpreter | Model |
|---|:---:|:---:|:---:|:---:|
| CRASM-Gate | ✓ | ✓ | ✓ | gated |
| CRASM | ✓ | ✓ | ✓ | — |
| CRASM w/o Role Interpreter | ✓ | ✓ | — | — |
| CRASM w/o Rules | — | ✓ | ✓ | — |
| CRASM w/o Retrieval | ✓ | — | ✓ | — |

Historical no-rules/no-retrieval numbers generated before this contract was corrected must not be reused as evidence for the clean ablations.

## Generalization checks

Include at least one leakage-resistant generalization experiment:

- unseen-template split;
- leave-one-standard-out split;
- preferably both.

The held-out side must not be used to tune thresholds, rules, prompts, candidate policies, or model selection.

## Real-world evidence

Official-source ingestion is supported for pinned OPC UA and AAS artifacts. This provides real standards material but **does not create real-world accuracy automatically**.

Real-world accuracy claims require:

- independently annotated gold mappings;
- a frozen evaluation set;
- annotation procedure disclosure;
- ideally inter-annotator agreement.

## Error analysis taxonomy

At minimum distinguish:

- wrong semantic target;
- destination/origin role confusion;
- instance mismatch;
- datatype/unit incompatibility;
- retrieval miss;
- ambiguity/no-match error;
- model-output failure or unusable output;
- structural validation rejection.

## Threats to validity

Explicitly discuss:

- candidate-constrained versus unrestricted discovery scope;
- synthetic/semi-synthetic challenge construction;
- sensitivity to metadata richness and hard-negative generation;
- implemented validator coverage versus full standards conformance;
- model/provider/version dependence in CRASM-Gate;
- limitations of token proxies if provider-native accounting is unavailable;
- ISO 15926 adapter scope.

## Reproducibility

Routine single evaluation:

```bash
make evaluation
```

Publication evaluation:

```bash
EVALUATION_MODE=publication \
EVALUATION_REPLICATES=30 \
docker compose --profile evaluation up --build \
  --abort-on-container-exit \
  --exit-code-from evaluation
```

Before submission, confirm:

- all tests pass;
- package build succeeds;
- benchmark manifest records exact seeds/configuration;
- CRASM/CRASM-Gate names are used consistently;
- corrected ablations have been rerun;
- reported tables are generated from the current benchmark artifacts;
- scientific scope statements match [`SCIENTIFIC_SCOPE.md`](SCIENTIFIC_SCOPE.md).
