# CRASM Architecture

CRASM = **Constraint- and Role-Aware Semantic Mapping**.

The repository separates the deterministic mapping method from the complete model-assisted framework:

- **CRASM** — deterministic proposed method.
- **CRASM-Gate** — CRASM plus selectively gated, candidate-constrained model assistance.

## Processing graph

```text
source artifact + target standard
              │
              ▼
      standard-specific adapter
              │
              ▼
        canonical source model
              │
              ▼
   bounded target candidate universe
              │
              ▼
       ┌───────────────┐
       │ evidence layer│
       └───────┬───────┘
               │
       ┌───────┴────────┐
       ▼                ▼
   retrieval         rule engine
       │                │
       └───────┬────────┘
               ▼
     role-aware interpretation
   (destination vs origin context)
               │
               ▼
      candidate feature scoring
   lexical / semantic / structure
 datatype / unit / signal / instance
               │
               ▼
       candidate ranking
               │
               ▼
     ambiguity + confidence gate
          │             │
       resolved      unresolved
          │             │
          │             ▼
          │      bounded model assist
          │       candidate-only
          │             │
          └──────┬──────┘
                 ▼
       deterministic validation
                 │
       ┌─────────┴──────────┐
       ▼                    ▼
 valid mapping        reject / repair
                            │
                            ▼
                         no_match
```

## CRASM deterministic core

CRASM owns the semantic-mapping decision process for the normal path. Its evidence and control mechanisms are deterministic:

1. canonicalization;
2. candidate-constrained retrieval;
3. standard-specific rules;
4. contextual-role interpretation;
5. semantic/structural candidate scoring;
6. ambiguity-aware ranking;
7. structural validation;
8. repair or `no_match`.

Role-aware interpretation is especially important in hard cases where the same source metadata contains both **origin context** and **required destination context**. The method rewards destination alignment and can penalize origin-only matches.

## CRASM-Gate

CRASM-Gate adds a **selective model-assistance branch** around CRASM rather than replacing it.

The gate is activated when deterministic evidence is insufficiently decisive, for example when:

- the best score is below the configured confidence threshold;
- the top-two score margin is too small;
- retrieval and rule evidence disagree.

The model receives a bounded candidate vocabulary. Returned mappings are normalized back to that vocabulary and are not accepted until deterministic validation succeeds.

Therefore the authority boundary is:

```text
model = optional proposal / uncertainty resolver
validator = final admissibility authority
```

This is why the full framework is named **CRASM-Gate** rather than `CRASM+LLM`: the scientific contribution is the **gating and bounded integration policy**, not simply the presence of a language model.

## Implementation compatibility

The public facade lives under `crasm`. The historical implementation namespace `isynkgr` and several internal mode/flag names remain temporarily available so frozen benchmark artifacts and earlier scripts can still be reproduced.

New code, documentation, figures, benchmark labels, and paper text should use the names defined in [`NOMENCLATURE.md`](NOMENCLATURE.md).
