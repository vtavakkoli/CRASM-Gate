# Industrial Semantic Mapping — Marginal Value Analysis

[![DOI](https://zenodo.org/badge/github/1261508901.svg)](https://doi.org/10.5281/zenodo.24938965) ![Version](https://img.shields.io/badge/version-0.5.0-blue) ![Python](https://img.shields.io/badge/Python-3.10%2B-blue) ![Artifact](https://img.shields.io/badge/artifact-secondary%20analysis-teal)

**Version 0.5.0** · Reproducibility companion to *The Marginal Value of Language Model Assistance in Industrial Semantic Mapping: Error Bounds and Cost–Quality Trade-offs*.

## Scope and provenance

This companion reproduces secondary analyses from the reported aggregate counts, timing values, retrieval statistics and figure-generation inputs of the manuscript. The reference architecture and benchmark were previously reported in CRASM-Gate ([preprint](https://doi.org/10.48550/arXiv.2609.37458)). The six directions contain 240 cases each. The aggregate CSV files are transcriptions, not original raw inference logs. No new model runs, per-case predictions, independent replication or prospectively validated policy are represented. All timing calculations use the supplied four-decimal direction means, so differences from paper values rounded to two decimals are expected.

## Quick start

From the repository root:

```bash
cd research/marginal-value-analysis
python -m unittest discover -s tests -v
python analysis.py --output results/summary.json
python analysis.py --a 1 --b 2 --time-cost 0.0001
python -m pip install -r requirements.txt
python make_figures.py
```

Python 3.10+ for analysis; Python 3.12 recommended for the pinned plotting dependencies. The plots are generated locally in the figures directory. The loss weights are illustrative, not measured plant costs.

## Reproduced results

| Measure | Result |
|---|---:|
| Total cases | 1,440 |
| Deterministic correct | 1,430 |
| Assisted correct | 1,431 |
| Model-only correct | 770 |
| Possible corrections / regressions | 1–10 / 0–9 |
| Added accumulated case-minutes | 376.75 |
| Direction-restricted added case-minutes | 123.78 |
| Retrospective added-time reduction | 67.15% |
| Retrospective tier ceiling | 1,440 |
| Deterministic successes outside retrieval top five | 480–490 |
| Assisted successes outside retrieval top five | 481–490 |

The routing results are in-sample counterfactual recombinations, not observed performance of a new deployed policy. The nominal exact McNemar p-value of 1.0 is descriptive under the usual independent-pair assumption; the template-generated benchmark does not establish population-level equivalence.

## Repository contents

- `data/`: aggregate direction and configuration tables, with provenance notes.
- `analysis.py`: dependency-free calculation of counts, transition bounds, routing, retrieval and operational value intervals.
- `make_figures.py`: data-driven figure regeneration.
- `tests/`: six automated regression tests.
- `results/summary.json`: generated results at default loss weights.
- `CITATION.cff`: proposed citation metadata for the research artifact.

## Citation and release

Cite the [version 0.5.0 software archive](https://doi.org/10.5281/zenodo.24938966), DOI `10.5281/zenodo.24938966`. The [latest-version DOI](https://doi.org/10.5281/zenodo.24938965) is `10.5281/zenodo.24938965`. The companion is version 0.5.0; the core CRASM Python package retains its own version. A GitHub release archives the entire repository snapshot. See RELEASE.md. The unpublished manuscript is not bundled.
