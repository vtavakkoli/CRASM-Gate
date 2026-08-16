from __future__ import annotations

import argparse
import hashlib
import json
import os
import shlex
import subprocess
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape, quoteattr

_MATCHERS = {
    "aml": "AML_COMMAND",
    "agreementmakerlight": "AML_COMMAND",
    "logmap": "LOGMAP_COMMAND",
}


def _read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _record_iri(record: dict, index: int) -> str:
    identity = str(record.get("id") or record.get("source_id") or record.get("target_id") or index)
    digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]
    return f"urn:isynkgr:entity:{digest}"


def export_jsonl_as_owl(records_path: Path, owl_path: Path) -> dict[str, str]:
    """Export normalized records as a minimal OWL vocabulary for external matchers."""

    records = _read_jsonl(records_path)
    iri_to_id: dict[str, str] = {}
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"',
        '         xmlns:rdfs="http://www.w3.org/2000/01/rdf-schema#"',
        '         xmlns:owl="http://www.w3.org/2002/07/owl#">',
        '  <owl:Ontology rdf:about="urn:isynkgr:export"/>',
    ]
    for index, record in enumerate(records):
        iri = _record_iri(record, index)
        record_id = str(record.get("id") or record.get("source_id") or record.get("target_id") or index)
        label = str(record.get("label") or record.get("id_short") or record.get("browse_name") or record_id)
        iri_to_id[iri] = record_id
        lines.extend(
            [
                f"  <owl:Class rdf:about={quoteattr(iri)}>",
                f"    <rdfs:label>{escape(label)}</rdfs:label>",
                "  </owl:Class>",
            ]
        )
    lines.append("</rdf:RDF>")
    owl_path.parent.mkdir(parents=True, exist_ok=True)
    owl_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return iri_to_id


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_alignment_rdf(path: Path) -> list[dict]:
    """Parse the standard Alignment API RDF shape emitted by ontology matchers."""

    root = ET.parse(path).getroot()
    mappings: list[dict] = []
    for cell in root.iter():
        if _local(cell.tag) != "Cell":
            continue
        entity1 = entity2 = relation = ""
        measure = 0.0
        for child in cell:
            name = _local(child.tag)
            if name == "entity1":
                entity1 = next((value for key, value in child.attrib.items() if _local(key) == "resource"), "")
            elif name == "entity2":
                entity2 = next((value for key, value in child.attrib.items() if _local(key) == "resource"), "")
            elif name == "measure":
                try:
                    measure = float((child.text or "0").strip())
                except ValueError:
                    measure = 0.0
            elif name == "relation":
                relation = (child.text or "").strip()
        if entity1 and entity2:
            mappings.append({"entity1": entity1, "entity2": entity2, "measure": measure, "relation": relation})
    return mappings


def run_matcher(
    matcher: str,
    source_records: Path,
    target_records: Path,
    work_dir: Path,
    strict: bool = False,
    timeout_s: int = 1800,
) -> dict:
    matcher_key = matcher.lower()
    if matcher_key not in _MATCHERS:
        raise ValueError(f"unsupported matcher {matcher!r}; choose AML or LogMap")
    env_name = _MATCHERS[matcher_key]
    command_template = os.getenv(env_name, "").strip()
    if not command_template:
        result = {
            "matcher": matcher_key,
            "status": "skipped",
            "reason": f"{env_name} is not configured",
            "configuration": "Set a command template containing {source}, {target}, and {output} for your installed matcher version.",
        }
        if strict:
            raise RuntimeError(result["reason"])
        return result

    work_dir.mkdir(parents=True, exist_ok=True)
    source_owl = work_dir / "source.owl"
    target_owl = work_dir / "target.owl"
    output_rdf = work_dir / "alignment.rdf"
    source_ids = export_jsonl_as_owl(source_records, source_owl)
    target_ids = export_jsonl_as_owl(target_records, target_owl)

    command = command_template.format(source=str(source_owl.resolve()), target=str(target_owl.resolve()), output=str(output_rdf.resolve()))
    completed = subprocess.run(shlex.split(command), cwd=work_dir, capture_output=True, text=True, timeout=timeout_s, check=False)
    (work_dir / "stdout.log").write_text(completed.stdout, encoding="utf-8")
    (work_dir / "stderr.log").write_text(completed.stderr, encoding="utf-8")
    if completed.returncode != 0:
        raise RuntimeError(f"{matcher_key} exited with {completed.returncode}; see {work_dir / 'stderr.log'}")
    if not output_rdf.exists():
        raise RuntimeError(f"{matcher_key} did not create expected output {output_rdf}")

    alignments = parse_alignment_rdf(output_rdf)
    normalized: list[dict] = []
    for item in alignments:
        normalized.append(
            {
                "source_id": source_ids.get(item["entity1"], item["entity1"]),
                "target_id": target_ids.get(item["entity2"], item["entity2"]),
                "confidence": item["measure"],
                "relation": item["relation"],
            }
        )
    (work_dir / "normalized_mappings.jsonl").write_text(
        "\n".join(json.dumps(item, sort_keys=True) for item in normalized) + ("\n" if normalized else ""), encoding="utf-8"
    )
    result = {
        "matcher": matcher_key,
        "status": "ok",
        "command_env": env_name,
        "returncode": completed.returncode,
        "mapping_count": len(normalized),
        "output": str(work_dir / "normalized_mappings.jsonl"),
    }
    (work_dir / "run_manifest.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Run AgreementMakerLight or LogMap through a version-explicit command adapter.")
    parser.add_argument("--matcher", choices=("aml", "logmap"), required=True)
    parser.add_argument("--source-records", type=Path, required=True)
    parser.add_argument("--target-records", type=Path, required=True)
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    result = run_matcher(args.matcher, args.source_records, args.target_records, args.work_dir, strict=args.strict)
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "ok" or not args.strict else 2


if __name__ == "__main__":
    raise SystemExit(main())
