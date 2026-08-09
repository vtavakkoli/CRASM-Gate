# IEEE Paper

This directory contains the revised reviewer-facing manuscript:

- `Agentic_ISynKGR_IEEE.tex` - IEEEtran source
- `references.bib` - bibliography
- `figures/` - architecture and result figures

## Build

With a normal TeX installation:

```bash
pdflatex Agentic_ISynKGR_IEEE.tex
bibtex Agentic_ISynKGR_IEEE
pdflatex Agentic_ISynKGR_IEEE.tex
pdflatex Agentic_ISynKGR_IEEE.tex
```

If your environment provides `bibtex8` instead of `bibtex`, use:

```bash
bibtex8 Agentic_ISynKGR_IEEE
```

## Manuscript positioning

The revised paper intentionally uses the following claim boundaries:

- candidate-constrained cross-standard mapping, not unrestricted schema discovery;
- deterministic semantic/context interpretation separated from gated LLM inference;
- implemented structural/path validity, not complete standards conformance;
- AAS/OPC UA role/path mapping, not full executable model transformation;
- ISO 15926-style class/relation projection, not ISO 15926-2/4 conformance.

These limitations are strengths of the revised submission because they make the contribution testable and auditable.

## Venue formatting

The source uses `IEEEtran` conference format and intentionally omits a venue-specific copyright notice. Add the exact conference metadata/copyright block only after the target venue is selected.
