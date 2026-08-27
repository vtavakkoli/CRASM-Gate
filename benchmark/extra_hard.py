from __future__ import annotations

import hashlib
import json
import re
from copy import deepcopy
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

from benchmark.full_workflow import (
    _alpha_context,
    _signal_spec,
    _stable_shuffle,
    _target_id_for_standard,
)

EXTRA_HARD_DIFFICULTY = "extra_hard"
EXTRA_HARD_DEFAULT_COUNT = 80
EXTRA_HARD_CANDIDATE_COUNT = 17

EXTRA_HARD_PROFILES: tuple[str, ...] = (
    "implicit_consumer_role",
    "paraphrased_roles",
    "opaque_vendor_tag",
    "near_synonym",
    "missing_unit_metadata",
    "conflicting_lexical_metadata",
    "distributed_context_evidence",
    "negative_constraint",
)

_SIGNAL_ALIASES: dict[str, tuple[str, ...]] = {
    "pressure": ("discharge head", "process pressure", "line force per area"),
    "temperature": ("thermal condition", "process heat level", "thermal reading"),
    "flow": ("throughput rate", "material transfer rate", "process throughput"),
    "speed": ("shaft rotational velocity", "rotation rate", "drive velocity"),
    "vibration": ("oscillation level", "mechanical oscillation", "machine shake level"),
    "current": ("amperage", "electrical current draw", "line current"),
    "voltage": ("electrical potential", "potential difference", "line potential"),
    "state": ("operating condition", "equipment status", "operational mode"),
}

_PROFILE_STRESSORS: dict[str, tuple[str, ...]] = {
    "implicit_consumer_role": ("implicit_role_language", "origin_destination_decoy"),
    "paraphrased_roles": ("role_paraphrase", "origin_destination_decoy"),
    "opaque_vendor_tag": ("opaque_identifier", "semantic_paraphrase", "origin_destination_decoy"),
    "near_synonym": ("semantic_paraphrase", "weak_lexical_overlap", "origin_destination_decoy"),
    "missing_unit_metadata": ("missing_unit", "implicit_role_language", "origin_destination_decoy"),
    "conflicting_lexical_metadata": ("conflicting_metadata", "semantic_disambiguation", "origin_destination_decoy"),
    "distributed_context_evidence": ("distributed_evidence", "implicit_role_language", "origin_destination_decoy"),
    "negative_constraint": ("negation", "role_paraphrase", "origin_destination_decoy"),
}


def extra_hard_profile(case_index: int) -> str:
    return EXTRA_HARD_PROFILES[int(case_index) % len(EXTRA_HARD_PROFILES)]


def _alias(signal: str, case_index: int) -> str:
    aliases = _SIGNAL_ALIASES.get(signal.lower(), (signal,))
    return aliases[int(case_index) % len(aliases)]


def _vendor_tag(signal: str, case_index: int) -> str:
    digest = hashlib.sha256(f"{signal}:{case_index}".encode("utf-8")).hexdigest()[:6].upper()
    return f"PVX_{digest}"


def _identifier(text: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]+", "_", str(text or "").strip()).strip("_")
    return cleaned or "Signal"


def _distractor_signal(signal: str) -> str:
    names = [spec[0] for spec in (_signal_spec(i) for i in range(8))]
    try:
        idx = names.index(signal)
    except ValueError:
        return "pressure"
    return names[(idx + 1) % len(names)]


def extra_hard_description(
    signal: str,
    profile: str,
    destination_context: str,
    origin_context: str,
    case_index: int,
) -> str:
    """Return semantically resolvable text that avoids literal role-parser templates.

    These descriptions intentionally do not contain the phrases ``destination context``
    or ``origin context``. The goal is to evaluate whether the uncertainty gate and
    bounded semantic/model reasoning help when intent is expressed indirectly rather
    than to add another regex-shaped deterministic benchmark template.
    """

    semantic_alias = _alias(signal, case_index)
    if profile == "implicit_consumer_role":
        return (
            f"This {semantic_alias} telemetry is produced in {origin_context} and consumed by the "
            f"downstream control function operating in {destination_context}. Bind the measurement "
            "to the consumer-side representation rather than the producer-side representation."
        )
    if profile == "paraphrased_roles":
        return (
            f"The reading comes from {origin_context}, but its homologous engineering value is used "
            f"inside {destination_context}. Route the {semantic_alias} value to the place where it is used."
        )
    if profile == "opaque_vendor_tag":
        return (
            f"Vendor tag {_vendor_tag(signal, case_index)} denotes {semantic_alias}. The producer is "
            f"{origin_context}; the downstream consumer is {destination_context}. Resolve the tag by meaning "
            "and consumer role, not by the opaque identifier."
        )
    if profile == "near_synonym":
        return (
            f"Interpret the quantity as {semantic_alias}. It is emitted by {origin_context} and required by "
            f"the control function in {destination_context}. Prefer the semantically equivalent consumer-side value."
        )
    if profile == "missing_unit_metadata":
        return (
            f"The source omitted its engineering-unit field. The value represents {semantic_alias}, is generated "
            f"in {origin_context}, and feeds the control logic in {destination_context}. Infer intent from the "
            "remaining semantics and structural evidence."
        )
    if profile == "conflicting_lexical_metadata":
        distractor = _alias(_distractor_signal(signal), case_index + 1)
        return (
            f"A legacy tag name suggests {distractor}, but the authoritative engineering description defines "
            f"this value as {semantic_alias}. It is produced by {origin_context} and consumed in {destination_context}; "
            "the authoritative meaning and consumer role take precedence over the stale tag name."
        )
    if profile == "distributed_context_evidence":
        return (
            f"Producer={origin_context}. ServiceOwner={destination_context}. SemanticIntent={semantic_alias}. "
            "The mapping target belongs to the service owner that consumes the value; combine these separated clues."
        )
    if profile == "negative_constraint":
        return (
            f"Do not bind this {semantic_alias} reading to {origin_context}, even though that site produced it. "
            f"The equivalent value is required by control logic in {destination_context}."
        )
    raise ValueError(f"Unknown extra-hard profile: {profile}")


def _source_label(signal: str, profile: str, case_index: int) -> str:
    if profile == "opaque_vendor_tag":
        return _vendor_tag(signal, case_index)
    if profile == "near_synonym":
        return _alias(signal, case_index)
    if profile == "conflicting_lexical_metadata":
        return _alias(_distractor_signal(signal), case_index + 1)
    return signal


def _effective_unit(unit: str, profile: str) -> str:
    return "" if profile == "missing_unit_metadata" else unit


def _write_extra_hard_source_fixture(
    *,
    source_standard: str,
    case_index: int,
    source_dir: Path,
    signal: str,
    dtype: str,
    unit: str,
    profile: str,
    destination_context: str,
    origin_context: str,
) -> tuple[Path, str, str]:
    src = source_standard.upper()
    source_context = _alpha_context(case_index + 4000, "source")
    description = extra_hard_description(
        signal,
        profile,
        destination_context,
        origin_context,
        case_index,
    )
    human_label = _source_label(signal, profile, case_index)
    identifier = _identifier(human_label)
    effective_unit = _effective_unit(unit, profile)
    display_name = f"{human_label} | {description}"
    source_dir.mkdir(parents=True, exist_ok=True)

    if src == "OPCUA":
        node_id = f"ns=2;s={source_context}.{identifier}"
        source_file = source_dir / f"extra_hard_{case_index:04d}_opcua.xml"
        unit_attr = f' Unit="{xml_escape(effective_unit)}"' if effective_unit else ""
        source_file.write_text(
            "<?xml version=\"1.0\" encoding=\"utf-8\"?>\n"
            '<UANodeSet xmlns="http://opcfoundation.org/UA/2011/03/UANodeSet.xsd">\n'
            f'  <UAVariable NodeId="{xml_escape(node_id)}" BrowseName="2:{xml_escape(identifier)}" '
            f'DataType="{xml_escape(dtype)}"{unit_attr}>\n'
            f"    <DisplayName>{xml_escape(display_name)}</DisplayName>\n"
            "  </UAVariable>\n"
            "</UANodeSet>\n",
            encoding="utf-8",
        )
        return source_file, f"opcua://{node_id}", description

    source_file = source_dir / f"extra_hard_{case_index:04d}_{src.lower()}.json"
    if src == "AAS":
        element = {
            "idShort": identifier,
            "modelType": "Property",
            "valueType": dtype,
            "value": "1",
            "description": description,
        }
        if effective_unit:
            element["unit"] = effective_unit
        payload = {
            "assetAdministrationShells": [
                {
                    "id": f"aas-{source_context}",
                    "idShort": f"Asset{source_context}",
                    "submodels": [{"keys": [{"value": source_context}]}],
                }
            ],
            "submodels": [
                {
                    "id": source_context,
                    "idShort": "Telemetry",
                    "submodelElements": [element],
                }
            ],
        }
        source_path = f"aas://{source_context}/submodel/default/element/{identifier}"
    elif src == "IEC61499":
        output = {"id": identifier, "name": display_name, "dtype": dtype}
        if effective_unit:
            output["unit"] = effective_unit
        if dtype in {"FLOAT", "INT"}:
            output["range"] = {"min": 0, "max": 100}
        payload = {
            "standard": src,
            "devices": [
                {
                    "id": source_context,
                    "name": f"Device {source_context}",
                    "resources": [
                        {
                            "id": "Res1",
                            "name": "Resource1",
                            "function_blocks": [
                                {
                                    "id": "FB1",
                                    "name": "TelemetryFB",
                                    "type": "Telemetry",
                                    "inputs": [],
                                    "outputs": [output],
                                }
                            ],
                        }
                    ],
                }
            ],
        }
        source_path = f"iec61499://{source_context}/Res1/FB1/{identifier}"
    elif src == "IEEE1451":
        channel = {"id": identifier, "name": display_name, "dtype": dtype}
        if effective_unit:
            channel["unit"] = effective_unit
        if dtype in {"FLOAT", "INT"}:
            channel["range"] = {"min": 0, "max": 100}
        payload = {
            "standard": src,
            "teds": [
                {
                    "id": source_context,
                    "name": f"TEDS {source_context}",
                    "channels": [channel],
                }
            ],
        }
        source_path = f"ieee1451://{source_context}/{identifier}/value"
    elif src == "ISO15926":
        class_id = f"{source_context}/{identifier}"
        payload = {
            "standard": src,
            "classes": [
                {
                    "id": class_id,
                    "label": display_name,
                    "description": description,
                    "dtype": dtype,
                    "unit": effective_unit,
                }
            ],
            "relations": [],
        }
        source_path = f"iso15926://class/{class_id}"
    else:
        raise ValueError(f"Unsupported source standard for extra-hard generator: {source_standard}")

    source_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return source_file, source_path, description


def _select_extra_hard_candidates(record: dict, prepared: list[dict]) -> list[str]:
    selected: list[dict] = [record]
    selected_ids = {record["target_id"]}

    def add(candidates: list[dict], limit: int | None = None) -> None:
        for candidate in candidates:
            if len(selected) >= EXTRA_HARD_CANDIDATE_COUNT:
                return
            if limit is not None and len(selected) >= limit:
                return
            if candidate["target_id"] in selected_ids:
                continue
            selected.append(candidate)
            selected_ids.add(candidate["target_id"])

    origin_decoys = [
        candidate
        for candidate in prepared
        if candidate["signal"] == record["signal"]
        and candidate["destination_context"] == record["origin_context"]
    ]
    add(origin_decoys)

    same_signal = [
        candidate
        for candidate in prepared
        if candidate["signal"] == record["signal"]
        and candidate["target_id"] != record["target_id"]
    ]
    same_dtype = [
        candidate
        for candidate in prepared
        if candidate["dtype"] == record["dtype"] and candidate["signal"] != record["signal"]
    ]
    other = [candidate for candidate in prepared if candidate["dtype"] != record["dtype"]]

    # Keep several same-signal candidates so retrieval alone cannot resolve the role,
    # but leave enough heterogeneous negatives for structural and semantic checks.
    add(_stable_shuffle(same_signal, f"extra-hard:same:{record['case_index']}"), limit=9)
    add(_stable_shuffle(same_dtype, f"extra-hard:dtype:{record['case_index']}"))
    add(_stable_shuffle(other, f"extra-hard:other:{record['case_index']}"))

    shuffled = _stable_shuffle(selected, f"extra-hard:final:{record['case_index']}:{record['target_id']}")
    if len(shuffled) > 1 and shuffled[0]["target_id"] == record["target_id"]:
        shuffled[0], shuffled[1] = shuffled[1], shuffled[0]
    return [candidate["target_id"] for candidate in shuffled]


def _read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + ("\n" if rows else ""),
        encoding="utf-8",
    )


def append_extra_hard_cases(
    pair_dir: Path,
    source_standard: str,
    target_standard: str,
    *,
    count: int = EXTRA_HARD_DEFAULT_COUNT,
    start_index: int = 240,
) -> dict:
    """Append publication-only extra-hard cases to an existing pair dataset.

    The base easy/medium/hard benchmark is left untouched. This function appends
    a separate fourth tier so historical artifacts remain reproducible.
    """

    if count <= 0:
        return {"count": 0, "profiles": {}, "difficulty": EXTRA_HARD_DIFFICULTY}

    dataset_path = pair_dir / "dataset.jsonl"
    gt_path = pair_dir / "ground_truth.jsonl"
    targets_path = pair_dir / "target_candidates.jsonl"
    dataset_rows = _read_jsonl(dataset_path)
    gt_rows = _read_jsonl(gt_path)
    target_rows = _read_jsonl(targets_path)
    if not gt_rows:
        raise RuntimeError(f"Base ground truth must exist before appending extra-hard cases: {gt_path}")

    template_gt = deepcopy(gt_rows[0])
    source_dir = pair_dir / "sources"
    prepared: list[dict] = []

    for offset in range(count):
        case_index = start_index + offset
        signal, dtype, unit = _signal_spec(offset)
        destination_context = _alpha_context(case_index, "zone")
        # +8 preserves signal family and guarantees an explicit same-signal origin decoy.
        origin_offset = (offset + 8) % count if count > 8 else (offset + 1) % count
        origin_context = _alpha_context(start_index + origin_offset, "zone")
        entity_token = _alpha_context(case_index * 83 + 29, "entity")
        profile = extra_hard_profile(offset)
        target_id = _target_id_for_standard(
            target_standard,
            destination_context,
            signal,
            entity_token,
        )
        prepared.append(
            {
                "case_index": case_index,
                "offset": offset,
                "signal": signal,
                "dtype": dtype,
                "unit": unit,
                "destination_context": destination_context,
                "origin_context": origin_context,
                "entity_token": entity_token,
                "profile": profile,
                "target_id": target_id,
            }
        )

    added_rows: list[dict] = []
    added_gt: list[dict] = []
    for item in prepared:
        source_file, source_id, description = _write_extra_hard_source_fixture(
            source_standard=source_standard,
            case_index=item["case_index"],
            source_dir=source_dir,
            signal=item["signal"],
            dtype=item["dtype"],
            unit=item["unit"],
            profile=item["profile"],
            destination_context=item["destination_context"],
            origin_context=item["origin_context"],
        )
        candidates = _select_extra_hard_candidates(item, prepared)
        if item["target_id"] not in candidates:
            raise RuntimeError("Extra-hard generator lost its gold target from the bounded candidate set.")
        gold_rank = candidates.index(item["target_id"]) + 1

        gt_row = deepcopy(template_gt)
        gt_row.update(
            {
                "source_path": source_id,
                "target_path": item["target_id"],
                "mapping_type": "equivalent",
                "transform": None,
            }
        )
        added_gt.append(gt_row)

        added_rows.append(
            {
                "id": source_id,
                "mapping_source_path": source_id,
                "target_path": item["target_id"],
                "source_standard": source_standard,
                "target_standard": target_standard,
                "pair": f"{source_standard}->{target_standard}",
                "tier": "publication_extra_hard",
                "difficulty": EXTRA_HARD_DIFFICULTY,
                "challenge_profile": item["profile"],
                "semantic_stressors": list(_PROFILE_STRESSORS[item["profile"]]),
                "source_path": str(source_file),
                "source_record": {
                    "variable_role": "state" if item["signal"] == "state" else "measurement",
                    "semantic_family": item["signal"],
                    "datatype": item["dtype"],
                    "unit": _effective_unit(item["unit"], item["profile"]),
                    "description": description,
                    "producer_context": item["origin_context"],
                    "consumer_context": item["destination_context"],
                },
                "target_candidates": candidates,
                "candidate_count": len(candidates),
                "gold_candidate_rank": gold_rank,
                "candidate_budget": EXTRA_HARD_CANDIDATE_COUNT,
                "llm_candidate_policy": "bounded_retrieval_candidates_only",
                "cardinality_contract": {
                    "mode": "one_to_one",
                    "grouped_1": False,
                    "expected_count": 1,
                },
            }
        )

    dataset_rows.extend(added_rows)
    gt_rows.extend(added_gt)

    existing_targets = {
        str(row.get("target_path") or row.get("path") or "").strip()
        for row in target_rows
        if str(row.get("target_path") or row.get("path") or "").strip()
    }
    for item in prepared:
        if item["target_id"] not in existing_targets:
            target_rows.append({"target_path": item["target_id"]})
            existing_targets.add(item["target_id"])

    _write_jsonl(dataset_path, dataset_rows)
    _write_jsonl(gt_path, gt_rows)
    _write_jsonl(targets_path, target_rows)

    profile_counts: dict[str, int] = {}
    for row in added_rows:
        profile = str(row["challenge_profile"])
        profile_counts[profile] = profile_counts.get(profile, 0) + 1

    manifest = {
        "difficulty": EXTRA_HARD_DIFFICULTY,
        "count": len(added_rows),
        "start_index": start_index,
        "candidate_count": EXTRA_HARD_CANDIDATE_COUNT,
        "profiles": profile_counts,
        "anti_leakage": {
            "literal_destination_context_phrase": False,
            "literal_origin_context_phrase": False,
            "gold_position_randomized": True,
            "gold_target_not_passed_as_answer_hint": True,
            "bounded_candidate_vocabulary": True,
        },
    }
    (pair_dir / "extra_hard_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest
