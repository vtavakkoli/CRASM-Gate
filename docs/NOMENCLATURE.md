# CRASM Nomenclature

This document defines the stable names used in code, benchmark reports, figures, and papers.

## Proposed methods

| Preferred name | Runtime name | Meaning |
|---|---|---|
| **CRASM** | `crasm` | Deterministic Constraint- and Role-Aware Semantic Mapping |
| **CRASM-Gate** | `crasm_gate` | Complete selectively model-assisted framework built on CRASM |

### CRASM

CRASM is the deterministic method. It combines bounded retrieval, rules, role-aware destination/origin interpretation, semantic and structural ranking, ambiguity handling, deterministic validation, and feedback-driven repair/no-match behavior.

### CRASM-Gate

CRASM-Gate preserves the full CRASM deterministic path and adds a selective gate. A candidate-constrained language model is invoked only when the deterministic decision is uncertain or when evidence sources disagree. Model output remains bounded to the candidate universe and must pass deterministic validation.

The preferred paper wording is:

> **CRASM-Gate is a selectively model-assisted semantic interoperability framework built on the deterministic CRASM core.**

Avoid describing CRASM-Gate as an autonomous or unconstrained agentic system.

## Ablation names

| Preferred name | Historical benchmark ID | Interpretation |
|---|---|---|
| **CRASM w/o Role Interpreter** | `ablation_no_llm` | Rules + retrieval, role interpretation removed, no model |
| **CRASM w/o Rules** | `ablation_no_rules` | Retrieval + role interpreter retained, no rules, no model |
| **CRASM w/o Retrieval** | `ablation_no_retrieval` | Rules + role interpreter retained, no retrieval, no model |

The historical ID `ablation_no_llm` is misleading: CRASM itself is already the clean no-generative-model configuration. The ID remains only to preserve old result paths and scripts.

## Baseline names

- **LLM-only**
- **RAG-only**
- **Rules-only**
- **Embedding Similarity**
- **Semantic Graph Calibrated**

## Legacy compatibility mapping

| Legacy/public name | Preferred name | Status |
|---|---|---|
| `CRASM+LLM` | **CRASM-Gate** | deprecated terminology |
| `crasm_llm` | `crasm_gate` | deprecated runtime alias |
| `crasm+llm` | `crasm_gate` | deprecated runtime alias |
| `full_framework` | **CRASM-Gate** | historical internal benchmark ID |
| `agentic_interpreter` | **CRASM** | historical internal runtime/benchmark ID |
| `AgenticMappingInterpreter` | CRASM role-aware interpreter | historical implementation symbol |

Legacy identifiers may remain inside compatibility code and frozen artifacts. New documentation, paper tables, chart labels, command examples, and user-facing APIs should use the preferred names.

## Paper naming rule

Use **CRASM** when reporting the deterministic method and **CRASM-Gate** when reporting the complete gated model-assisted framework. Do not write `CRASM+LLM` in new paper text.
