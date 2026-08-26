# CRASM Architecture

CRASM = **Constraint- and Role-Aware Semantic Mapping**.

```text
source artifact
    ↓
standard adapter + canonicalization
    ↓
bounded target candidates
    ↓
retrieval + rules
    ↓
semantic/context scoring
    ↓
role-aware destination/origin interpreter
    ↓
candidate ranking + ambiguity assessment
    ↓
confidence/disagreement gate
    ├─ high confidence → deterministic validation
    └─ uncertain → optional schema-constrained LLM → deterministic validation
    ↓
valid mapping / no_match
```

**CRASM** is the deterministic path. **CRASM+LLM** adds the gated model-assisted branch without transferring final authority away from deterministic validation.

The historical implementation namespace remains `isynkgr` for compatibility, while the public facade is available through `crasm`.
