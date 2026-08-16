from __future__ import annotations

import argparse
import csv
import json
import re
from difflib import SequenceMatcher
from pathlib import Path

from benchmark.real_world.standards import fetch_pinned_source, load_source_registry, parse_aas_json, parse_opcua_nodeset
from benchmark.research.seeding import fingerprint_files


def _tokens(value: str) -> set[str]:
    words = re.sub(r"([a-z])([A-Z])", r"\1 \2", value).replace("_", " ").replace("-", " ").lower().split()
    return {word for word in words if len(word) > 1}


def _lexical_score(left: str, right: str) -> float:
    left_tokens, right_tokens = _tokens(left), _tokens(right)
    jaccard = len(left_tokens & right_tokens) / len(left_tokens | right_tokens) if left_tokens | right_tokens else 0.0
    sequence = SequenceMatcher(None, left.lower(), right.lower()).ratio()
    return 0.65 * jaccard + 0.35 * sequence


def _annotation_queue(aas_records: list[dict], opcua_records: list[dict], top_k: int = 10) -> list[dict]:
    """Create expert-annotation tasks without inventing ground truth.

    The queue intentionally contains candidate evidence only. Publication metrics
    must be computed after domain experts add gold targets in a separate file.
    """

    targets = [record for record in opcua_records if record.get("label")]
    queue: list[dict] = []
    for source in aas_records:
        label = str(source.get("label", "")).strip()
        if not label:
            continue
        ranked = sorted(
            (
                {
                    "target_id": target.get("id", ""),
                    "target_label": target.get("label", ""),
                    "target_class": target.get("node_class", ""),
                    "lexical_seed_score": round(_lexical_score(label, str(target.get("label", ""))), 6),
                }
                for target in targets
            ),
            key=lambda item: (-item["lexical_seed_score"], item["target_label"], item["target_id"]),
        )[:top_k]
        queue.append(
            {
                "source_standard": "AAS",
                "target_standard": "OPCUA",
                "template_id": source.get("template_id", ""),
                "source_id": source.get("id", ""),
                "source_label": label,
                "source_model_type": source.get("model_type", ""),
                "source_semantic_id": source.get("semantic_id", ""),
                "candidates": ranked,
                "gold_target_id": None,
                "annotation_status": "unreviewed",
            }
        )
    return queue


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("\n".join(json.dumps(row, sort_keys=True) for row in rows) + ("\n" if rows else ""), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare a pinned real-world OPC UA/AAS standards experiment.")
    parser.add_argument("--registry", type=Path, default=Path("benchmark/real_world/sources.json"))
    parser.add_argument("--cache", type=Path, default=Path(".cache/isynkgr/standards"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/real_world/official_pinned"))
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--top-k", type=int, default=10)
    args = parser.parse_args()

    sources = load_source_registry(args.registry)
    args.output.mkdir(parents=True, exist_ok=True)
    manifest_sources: list[dict] = []
    all_aas: list[dict] = []
    all_opcua: list[dict] = []
    cached_paths: list[Path] = []

    for source in sources:
        cached = fetch_pinned_source(source, args.cache, offline=args.offline)
        cached_paths.append(cached)
        if source["format"] == "opcua-nodeset-xml":
            records = parse_opcua_nodeset(cached)
            all_opcua.extend(records)
        elif source["format"] == "aas-json":
            records = parse_aas_json(cached, str(source.get("template_id", source["id"])))
            all_aas.extend(records)
        else:
            raise ValueError(f"unsupported source format: {source['format']}")
        manifest_sources.append(source | {"normalized_records": len(records), "cache_path": str(cached)})

    if not all_opcua:
        raise RuntimeError("official OPC UA source produced zero nodes")
    if not all_aas:
        raise RuntimeError("official AAS sources produced zero elements")

    _write_jsonl(args.output / "opcua_records.jsonl", all_opcua)
    _write_jsonl(args.output / "aas_records.jsonl", all_aas)
    queue = _annotation_queue(all_aas, all_opcua, args.top_k)
    _write_jsonl(args.output / "expert_annotation_queue.jsonl", queue)

    manifest = {
        "experiment": "official-source-backed-opcua-aas-v1",
        "claim_level": "source ingestion, structural extraction, and expert-annotation candidate preparation",
        "accuracy_claim": "none until gold_target_id is independently expert-annotated",
        "source_fingerprint_sha256": fingerprint_files(cached_paths),
        "opcua_nodes": len(all_opcua),
        "aas_elements": len(all_aas),
        "annotation_tasks": len(queue),
        "sources": manifest_sources,
    }
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    with (args.output / "source_summary.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["id", "standard", "repository", "ref", "path", "git_blob_sha1", "normalized_records"])
        writer.writeheader()
        for row in manifest_sources:
            writer.writerow({key: row.get(key, "") for key in writer.fieldnames})

    report = f"""# Real-world standards experiment\n\nThis run uses immutable, hash-verified upstream artifacts rather than generated schemas.\n\n- OPC UA DI nodes extracted: **{len(all_opcua)}**\n- AAS elements extracted from official IDTA templates: **{len(all_aas)}**\n- Expert annotation tasks prepared: **{len(queue)}**\n- Source fingerprint: `{manifest['source_fingerprint_sha256']}`\n\n## Scientific boundary\n\nThe repository does **not** manufacture real-world mapping accuracy. `expert_annotation_queue.jsonl` contains ranked candidates but leaves `gold_target_id` null. After independent expert annotation, the same official artifacts can be used for Agentic-ISynKGR, LogMap, and AgreementMakerLight comparisons.\n"""
    (args.output / "REPORT.md").write_text(report, encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
