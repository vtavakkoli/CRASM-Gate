# Data dictionary and provenance

`directions.csv` transcribes the six-direction totals, retrieval ranks and token counters in the supplied secondary-analysis manuscript, and rounded direction timing and model-only tier values from its supplied figure-generation script. `n` is the case count per direction; `*_correct` and `model_*` are top-choice correctness counts; `*_seconds` are mean case seconds; `rank_one` and `rank_five` count cases with the reference at rank one and within the first five (inclusive), respectively. Token totals are archived counters, not verified fresh endpoint usage. Each tier contains 80 cases per direction.

`configurations.csv` transcribes the manuscript's ten-configuration operating table. Validity is the reported structural validation fraction, not correctness. Historical configurations modify multiple components and are not clean one-factor ablations. The inputs are rounded or aggregated; no original prediction pairs, per-case timings, model endpoint logs or plant records were available.

The original benchmark is attributed to CRASM-Gate, DOI 10.48550/arXiv.2609.37458. The archived results are reused; this package is not an independent experiment.
