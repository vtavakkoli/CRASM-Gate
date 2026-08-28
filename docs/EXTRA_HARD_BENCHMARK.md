# Extra-Hard Publication Benchmark

This document defines the publication-only extension used to test **when CRASM-Gate's selective model assistance is actually useful** beyond deterministic CRASM.

The existing easy / medium / hard benchmark is intentionally preserved unchanged for frozen-artifact reproducibility. The publication workflow appends a fourth difficulty tier, `extra_hard`, instead of rewriting the historical benchmark.

## Why this tier exists

In the frozen controlled artifact, deterministic CRASM already solves nearly all medium/hard role-conflict cases. That is a strong result for CRASM, but it also creates a legitimate reviewer question: **under what conditions does the LLM gate provide measurable value?**

The extra-hard tier targets cases where the correct mapping remains semantically recoverable, but the evidence is expressed indirectly, incompletely, or inconsistently enough that a literal deterministic role template should not be sufficient.

The intended scientific question is:

> Does selective, candidate-bounded model reasoning provide measurable benefit beyond deterministic constraint/role reasoning when semantic intent is implicit, paraphrased, incomplete, or contradictory?

## Dataset contract

The publication configuration adds **80 extra-hard samples per directed pair** to the existing 240 controlled samples:

| Difficulty | Samples per directed pair |
| --- | ---: |
| Easy | 80 |
| Medium | 80 |
| Hard | 80 |
| Extra-hard | 80 |
| **Total** | **320** |

With six directed pairs, each method/seed is evaluated on **1,920 mapping decisions**. The publication configuration uses three seeds by default. The exact decision count exported by the run is recorded in `publication_protocol.json`.

The extra-hard candidate set contains up to **17 bounded target candidates** per sample. The gold target is present in the candidate vocabulary but is never passed as an answer hint and is never intentionally placed first.

## Extra-hard challenge families

Eight profiles are distributed deterministically across the extra-hard tier:

| Profile | Main stressor | Example of the intended reasoning |
| --- | --- | --- |
| `implicit_consumer_role` | implicit role language | produced in one location, consumed by control logic in another |
| `paraphrased_roles` | role paraphrase | source/target intent expressed without literal `origin context` / `destination context` wording |
| `opaque_vendor_tag` | opaque identifier | vendor tag must be interpreted from description rather than identifier tokens |
| `near_synonym` | low lexical overlap | engineering synonym such as `shaft rotational velocity` for speed |
| `missing_unit_metadata` | incomplete metadata | unit is omitted; remaining semantic/structural evidence must carry the decision |
| `conflicting_lexical_metadata` | contradictory evidence | stale tag name conflicts with authoritative engineering description |
| `distributed_context_evidence` | separated evidence | producer, consumer, and semantic intent are stated in different clauses/fields |
| `negative_constraint` | negation | explicitly reject the producer-side decoy and map to the consumer-side target |

The descriptions intentionally avoid the literal phrases consumed by the existing deterministic destination/origin parser. This is not to make CRASM fail artificially; it prevents the new tier from becoming another regex-shaped benchmark and tests semantic generalization instead.

Compositional mappings, physical-unit conversion, and true `no_match` cases are deliberately not mixed into this tier because they change the task contract from candidate selection into transformation/cardinality/open-set evaluation. They should be reported as a separate experiment rather than conflated with this semantic-disambiguation study.

## Anti-leakage safeguards

The generator enforces the following controls:

1. **Historical tiers are untouched.** Extra-hard cases are appended only by the publication workflow.
2. **Gold position is randomized.** If the gold target lands first after deterministic shuffling, it is moved.
3. **No answer hint.** `ALLOW_TARGET_HINTS` remains disabled; the expected target is used only by the evaluator.
4. **Candidate closure.** CRASM-Gate may reason only over the bounded candidate vocabulary supplied by the benchmark.
5. **Origin decoy.** Publication-sized extra-hard sets include a same-signal producer-side decoy whenever the profile requires source/consumer disambiguation.
6. **Multiple paraphrase families.** The tier is not generated from one fixed sentence template.
7. **No post-hoc cherry-picking.** Cases are generated deterministically before model output is observed.
8. **Synthetic-scope disclosure.** Extra-hard results are controlled benchmark evidence, not a substitute for expert-authored real-world validation.

Every generated pair directory includes `extra_hard_manifest.json` so the profile counts and anti-leakage contract are auditable.

## Selective-assistance metrics

The publication workflow compares CRASM and CRASM-Gate on the **same samples** and exports:

- CRASM accuracy;
- CRASM-Gate accuracy;
- actual model invocation rate from non-empty LLM traces;
- rescue opportunities and rescue rate;
- harm opportunities and harm rate;
- net correct gain;
- CRASM-Gate accuracy when the model is invoked;
- CRASM-Gate accuracy when the model is not invoked;
- the same metrics per extra-hard challenge profile.

Definitions:

\[
\text{Rescue Rate} =
\frac{\#(\text{CRASM wrong/refuses and CRASM-Gate correct})}
{\#(\text{CRASM wrong/refuses})}
\]

\[
\text{Harm Rate} =
\frac{\#(\text{CRASM correct and CRASM-Gate wrong})}
{\#(\text{CRASM correct})}
\]

The exported files are:

- `metrics/selective_assistance.json`
- `tables/selective_assistance_profiles.csv`
- `tables/selective_assistance_samples.csv`
- the ordinary benchmark `difficulty_summary.csv`, which now includes `extra_hard`

## Running the publication benchmark

Full publication workflow:

```bash
BENCHMARK_CONFIG=benchmark/benchmark_publication.json \
python -m benchmark.publication_workflow
```

A fast local smoke run that disables external LLM calls through the existing fast profile:

```bash
PROFILE=fast \
BENCHMARK_CONFIG=benchmark/benchmark_publication.json \
python -m benchmark.publication_workflow
```

For a larger independent-replicate study, override the seed count explicitly, for example:

```bash
RUNS_PER_PAIR=5 \
BENCHMARK_CONFIG=benchmark/benchmark_publication.json \
python -m benchmark.publication_workflow
```

Do not report publication numbers until the corresponding `RUN_ID` artifact has completed successfully and the exported tables have been inspected.

## How to use the result in the journal paper

A strong result would not require CRASM-Gate to beat CRASM on every easy/medium/hard case. The desired evidence pattern is more specific:

- CRASM remains the preferred deterministic default on well-specified cases;
- extra-hard cases increase uncertainty and therefore trigger the gate more often;
- CRASM-Gate rescues a measurable subset of CRASM failures/refusals;
- the harm rate remains low;
- LLM-only remains weaker or less efficient than the bounded CRASM-Gate architecture;
- every accepted result still passes deterministic validation.

If the experiment does **not** show this pattern, report that result rather than tuning the benchmark after seeing model output.
