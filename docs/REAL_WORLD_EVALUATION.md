# Official OPC UA / AAS Evaluation

The controlled benchmark is useful for isolating algorithmic behavior, but it cannot by itself demonstrate robustness to real standard artifacts. This workflow adds a source-backed evaluation surface built from upstream OPC Foundation and IDTA/AAS repositories.

## Pinned sources

`benchmark/real_world/sources.json` records immutable repository commit IDs, file paths, and Git blob SHA-1 values for:

- OPC Foundation Device Integration (DI) NodeSet;
- IDTA Contact Information 1.0 AAS template;
- IDTA Carbon Footprint 1.0 AAS template.

Files are downloaded only by the explicit preparation command and cached under `.cache/isynkgr/standards/`. The downloader recomputes the Git blob object hash and rejects any mismatch. Upstream files are not committed to this repository.

```bash
PYTHONPATH=. python -m benchmark.real_world.run
```

For an already populated cache:

```bash
PYTHONPATH=. python -m benchmark.real_world.run --offline
```

## Generated experiment artifacts

The default output directory is `artifacts/real_world/official_pinned/`:

```text
aas_records.jsonl              normalized AAS submodel elements
opcua_records.jsonl            normalized OPC UA DI nodes and references
expert_annotation_queue.jsonl  AAS→OPC UA candidate tasks for human review
source_summary.csv             upstream provenance table
manifest.json                  immutable refs, hashes, counts, fingerprint
REPORT.md                      concise experiment report
```

The parsers preserve source identifiers, labels, model/node classes, semantic IDs when available, datatypes, parent/relation evidence, and template IDs. These normalized records are suitable for the Agentic-ISynKGR evidence layer and for external ontology matchers.

## Expert gold protocol

The repository intentionally does not infer a “ground truth” mapping from lexical similarity. `expert_annotation_queue.jsonl` contains a top-k candidate list to accelerate annotation, but every task starts with:

```json
{
  "gold_target_id": null,
  "annotation_status": "unreviewed"
}
```

Recommended paper protocol:

1. have at least two domain-knowledgeable annotators label targets independently;
2. permit `no_match` when no OPC UA DI element is semantically admissible;
3. resolve disagreements with a documented adjudication step;
4. report inter-annotator agreement before adjudication;
5. freeze the resulting gold file and publish its SHA-256 fingerprint;
6. evaluate Agentic-ISynKGR, deterministic interpreter, AML, and LogMap against the same frozen gold set.

This avoids circular evaluation in which the framework or a lexical baseline implicitly creates its own reference answers.

## Unseen-template extension

Every normalized AAS row carries a `template_id`, so the same official-source records can be passed to the unseen-template splitter. Add additional official IDTA templates to the pinned registry, then hold entire templates out of calibration/tuning.

The recommended stronger paper experiment is therefore:

**controlled 30-replicate benchmark + official-source expert gold + unseen-template evaluation + AML/LogMap comparison.**

That combination directly addresses the current paper's two largest validity limitations: single-realization uncertainty and synthetic/semi-synthetic external validity.
