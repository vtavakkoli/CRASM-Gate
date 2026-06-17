from __future__ import annotations

import csv
import json
import os
import re
import random
import hashlib
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

from benchmark.evaluate import evaluate_run
from benchmark.metrics import mean_std_ci
from benchmark.report import write_report
from benchmark.scenarios import CANONICAL_SCENARIOS, COMPONENT_FLAGS
from benchmark.validate_dataset import validate_or_generate
from isynkgr.icr.mapping_schema import ingest_mapping_payload
from isynkgr.pipeline.adaptive_candidate_ranker import ADAPTERS

DEFAULT_SEEDS = [11, 23, 37]
DEFAULT_RUNS_PER_PAIR = 1


def _now_run_id(prefix: str) -> str:
    return f"{prefix}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"


def _load_config(path: Path) -> dict:
    return json.loads(path.read_text())


def _resolve_seeds(cfg: dict) -> list[int]:
    env_seeds = os.getenv("BENCHMARK_SEEDS", "").strip()
    if env_seeds:
        seeds = [int(token.strip()) for token in env_seeds.split(",") if token.strip()]
        if not seeds:
            raise ValueError("BENCHMARK_SEEDS is set but no valid integer seed values were provided.")
        return seeds

    runs_per_pair = int(os.getenv("RUNS_PER_PAIR", str(cfg.get("runs_per_pair", DEFAULT_RUNS_PER_PAIR))))
    if runs_per_pair <= 0:
        raise ValueError("RUNS_PER_PAIR must be a positive integer.")

    seeds = list(DEFAULT_SEEDS)
    while len(seeds) < runs_per_pair:
        seeds.append(seeds[-1] + 17)
    return seeds[:runs_per_pair]


def _artifact_paths(run_id: str) -> tuple[Path, Path]:
    artifacts_dir = Path("artifacts") / run_id
    compat_dir = Path("results") / run_id
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    compat_dir.parent.mkdir(parents=True, exist_ok=True)
    if not compat_dir.exists():
        try:
            compat_dir.symlink_to(Path("..") / "artifacts" / run_id, target_is_directory=True)
        except OSError:
            compat_dir.mkdir(parents=True, exist_ok=True)
    return artifacts_dir, compat_dir


def _pair_key(source: str, target: str) -> str:
    return f"{source.upper()}__TO__{target.upper()}"


def _pair_supported(source: str, target: str) -> tuple[bool, str]:
    src = source.lower()
    tgt = target.lower()
    if src not in ADAPTERS:
        return False, f"source adapter '{source}' not available"
    if tgt not in ADAPTERS:
        return False, f"target adapter '{target}' not available"
    return True, ""


def _dataset_root() -> Path:
    return Path(os.getenv("DATASET_ROOT", "datasets/v1"))


_SIGNAL_SPECS: tuple[tuple[str, str, str], ...] = (
    ("pressure", "FLOAT", "bar"),
    ("temperature", "FLOAT", "C"),
    ("flow", "FLOAT", "l/s"),
    ("speed", "FLOAT", "rpm"),
    ("vibration", "FLOAT", "mm/s"),
    ("current", "FLOAT", "A"),
    ("voltage", "FLOAT", "V"),
    ("state", "STRING", ""),
)


def _signal_spec(idx: int) -> tuple[str, str, str]:
    return _SIGNAL_SPECS[idx % len(_SIGNAL_SPECS)]


def _signal_unit(signal: str) -> str:
    lookup = {name: unit for name, _dtype, unit in _SIGNAL_SPECS}
    return lookup.get(signal.lower(), "")


def _signal_dtype(signal: str) -> str:
    lookup = {name: dtype for name, dtype, _unit in _SIGNAL_SPECS}
    return lookup.get(signal.lower(), "FLOAT")


def _source_fixture_path(source_standard: str, idx: int, source_dir: Path, dataset_root: Path) -> Path:
    src = source_standard.upper()
    if src == "OPCUA":
        return dataset_root / "opcua" / "synthetic" / f"opcua_{idx:03d}.xml"
    if src == "AAS":
        return dataset_root / "aas" / "synthetic" / f"aas_{idx:03d}.json"
    source_file = source_dir / f"sample_{idx:04d}_{src.lower()}.json"
    payload = {"standard": src}
    if src == "IEC61499":
        signal, dtype, unit = _signal_spec(idx)
        variable_id = "PumpState" if signal == "state" else f"{signal.capitalize()}{idx}"
        output = {"id": variable_id, "name": variable_id, "dtype": dtype}
        if unit:
            output["unit"] = unit
        if dtype in {"FLOAT", "INT"}:
            output["range"] = {"min": 0, "max": 100}
        payload |= {
            "devices": [
                {
                    "id": f"Device{idx}",
                    "name": f"MainDevice{idx}",
                    "resources": [
                        {
                            "id": "Res1",
                            "name": "Resource1",
                            "function_blocks": [
                                {
                                    "id": "FB1",
                                    "name": "TelemetryFB",
                                    "type": "Telemetry",
                                    "inputs": [
                                        {"id": "SetPoint", "dtype": "FLOAT", "unit": "C", "range": {"min": -20, "max": 120}}
                                    ],
                                    "outputs": [output],
                                }
                            ],
                        }
                    ],
                }
            ]
        }
    elif src == "IEEE1451":
        signal, dtype, unit = _signal_spec(idx)
        channel_id = signal
        channel = {
            "id": channel_id,
            "name": f"{signal.capitalize()}{idx}",
            "dtype": dtype,
        }
        if unit:
            channel["unit"] = unit
        if dtype in {"FLOAT", "INT"}:
            channel["range"] = {"min": 0, "max": 100}
        payload |= {
            "teds": [
                {
                    "id": f"teds{idx}",
                    "name": f"{signal.capitalize()}SensorTEDS{idx}",
                    "channels": [channel],
                }
            ]
        }
    else:
        signal, dtype, unit = _signal_spec(idx)
        class_id = f"{signal.capitalize()}Measurement{idx}" if signal != "state" else f"StateIndicator{idx}"
        value_id = f"{class_id}Value"
        payload |= {
            "classes": [
                {
                    "id": class_id,
                    "label": class_id,
                    "signal": signal,
                    "dtype": dtype,
                    "unit": unit,
                },
                {"id": value_id, "label": f"{signal.capitalize()} value {idx}"},
            ],
            "relations": [{"source": class_id, "target": value_id, "type": "hasValue"}],
        }
    source_file.write_text(json.dumps(payload))
    return source_file


def _peek_opcua_variable(path: Path) -> str | None:
    if not path.exists():
        return None
    try:
        root = ET.fromstring(path.read_text())
    except Exception:
        return None
    for elem in root.iter():
        if elem.tag.split("}")[-1] != "UAVariable":
            continue
        browse_name = elem.attrib.get("BrowseName", "")
        if browse_name:
            _, _, name = browse_name.partition(":")
            return name or browse_name
    return None


def _peek_aas_element(path: Path) -> tuple[str | None, str | None]:
    if not path.exists():
        return None, None
    try:
        doc = json.loads(path.read_text())
    except Exception:
        return None, None
    for sm in doc.get("submodels", []):
        sid = sm.get("id", "default")
        for elem in sm.get("submodelElements", []):
            eid = elem.get("idShort")
            if eid:
                return sid, eid
    return None, None


def _peek_ieee1451_channel(path: Path) -> str | None:
    if not path.exists():
        return None
    try:
        doc = json.loads(path.read_text())
    except Exception:
        return None
    for teds in doc.get("teds", []):
        for channel in teds.get("channels", []):
            label = channel.get("name") or channel.get("id")
            if label:
                return str(label)
    return None


def _peek_iso15926_label(path: Path) -> str | None:
    if not path.exists():
        return None
    try:
        doc = json.loads(path.read_text())
    except Exception:
        return None
    for cls in doc.get("classes", []):
        label = cls.get("label") or cls.get("id")
        if label:
            return str(label)
    return None


def _normalize_signal_hint(signal: str | None, idx: int) -> str:
    if not signal:
        fallback, _dtype, _unit = _signal_spec(idx)
        return fallback
    lowered = signal.lower()
    for token in ("temperature", "pressure", "flow", "speed", "state", "vibration", "current", "voltage"):
        if token in lowered:
            return token
    return re.sub(r"\d+$", "", lowered) or lowered


def _alpha_context(idx: int, prefix: str = "zone") -> str:
    """Return a stable alphabetic identifier that does not leak sample numbers."""
    value = max(0, int(idx))
    chars: list[str] = []
    while True:
        chars.append(chr(ord("a") + (value % 26)))
        value = value // 26 - 1
        if value < 0:
            break
    return f"{prefix}{''.join(reversed(chars)).rjust(3, 'a')}"


def _target_id_for_standard(standard: str, context_token: str, signal: str, entity_token: str) -> str:
    """Create an opaque target path whose correct identity is not the source row index."""
    signal = _normalize_signal_hint(signal, 0)
    s = standard.upper()
    if s == "OPCUA":
        return f"opcua://ns=2;s={context_token}.{signal.capitalize()}.{entity_token}"
    if s == "AAS":
        return f"aas://asset-{context_token}-{entity_token}/submodel/default/element/{signal}/value"
    if s == "IEEE1451":
        return f"ieee1451://{context_token}-{entity_token}/{signal}/value"
    if s == "IEC61499":
        return f"iec61499://{context_token}-{entity_token}/Res1/FB1/{signal.capitalize()}"
    if s == "ISO15926":
        return f"iso15926://class/{context_token}/{signal.capitalize()}Measurement/{entity_token}"
    return f"{standard.lower()}://{context_token}/{signal}/{entity_token}"



def _synthetic_id_for_standard(
    standard: str,
    idx: int,
    default: str,
    source_path: Path | None = None,
    signal_hint: str | None = None,
) -> str:
    """Backward-compatible protocol-valid synthetic identifier helper.

    The full workflow now uses opaque challenge identifiers generated by
    :func:`_target_id_for_standard`; this wrapper remains for public tests and
    callers that only need a valid deterministic path.
    """
    signal = _normalize_signal_hint(signal_hint, idx)
    return _target_id_for_standard(
        standard,
        _alpha_context(idx, "zone"),
        signal,
        _alpha_context(idx, "entity"),
    ) or default

def _challenge_description(signal: str, difficulty: str, destination: str, origin: str) -> str:
    if difficulty == "hard":
        return (
            f"Canonical {signal} measurement. Origin context is {origin}; "
            f"required destination context is {destination}. Map to the destination, not the origin."
        )
    if difficulty == "medium":
        return f"Canonical {signal} measurement for destination context {destination}."
    return f"Canonical {signal} measurement."


def _write_challenge_source_fixture(
    source_standard: str,
    idx: int,
    source_dir: Path,
    signal: str,
    dtype: str,
    unit: str,
    difficulty: str,
    destination_context: str,
    origin_context: str,
) -> tuple[Path, str]:
    """Write one valid source model and return its exact canonical measurement path."""
    src = source_standard.upper()
    source_context = _alpha_context(idx + 1000, "source")
    description = _challenge_description(signal, difficulty, destination_context, origin_context)
    display_label = signal.capitalize() if difficulty == "easy" else f"{signal.capitalize()} | {description}"

    if src == "OPCUA":
        node_id = f"ns=2;s={source_context}.{signal.capitalize()}"
        source_file = source_dir / f"sample_{idx:04d}_opcua.xml"
        unit_attr = f' Unit="{unit}"' if unit else ""
        source_file.write_text(
            "<?xml version=\"1.0\" encoding=\"utf-8\"?>\n"
            '<UANodeSet xmlns="http://opcfoundation.org/UA/2011/03/UANodeSet.xsd">\n'
            f'  <UAVariable NodeId="{node_id}" BrowseName="2:{signal.capitalize()}" DataType="{dtype}"{unit_attr}>\n'
            f"    <DisplayName>{display_label}</DisplayName>\n"
            "  </UAVariable>\n"
            "</UANodeSet>\n"
        )
        return source_file, f"opcua://{node_id}"

    source_file = source_dir / f"sample_{idx:04d}_{src.lower()}.json"
    if src == "AAS":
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
                    "submodelElements": [
                        {
                            "idShort": signal,
                            "modelType": "Property",
                            "valueType": dtype,
                            "unit": unit or None,
                            "value": "1",
                            "description": description,
                        }
                    ],
                }
            ],
        }
        source_path = f"aas://{source_context}/submodel/default/element/{signal}"
    elif src == "IEC61499":
        output = {"id": signal.capitalize(), "name": display_label, "dtype": dtype}
        if unit:
            output["unit"] = unit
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
        source_path = f"iec61499://{source_context}/Res1/FB1/{signal.capitalize()}"
    elif src == "IEEE1451":
        channel = {"id": signal, "name": display_label, "dtype": dtype}
        if unit:
            channel["unit"] = unit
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
        source_path = f"ieee1451://{source_context}/{signal}/value"
    else:
        class_id = f"{source_context}/{signal}"
        payload = {
            "standard": src,
            "classes": [
                {
                    "id": class_id,
                    "label": display_label,
                    "description": description,
                    "signal": signal,
                    "dtype": dtype,
                    "unit": unit,
                }
            ],
            "relations": [],
        }
        source_path = f"iso15926://class/{class_id}"

    source_file.write_text(json.dumps(payload))
    return source_file, source_path


def _stable_shuffle(values: list[dict], seed_text: str) -> list[dict]:
    seed = int(hashlib.sha256(seed_text.encode("utf-8")).hexdigest()[:16], 16)
    values = list(values)
    random.Random(seed).shuffle(values)
    return values


def _select_challenge_candidates(record: dict, prepared: list[dict]) -> list[str]:
    """Build deterministic candidate sets with realistic hard negatives and no gold-position leak."""
    difficulty = record["difficulty"]
    desired = {"easy": 5, "medium": 9, "hard": 13}[difficulty]
    selected: list[dict] = [record]
    selected_ids = {record["target_id"]}

    def add(candidates: list[dict]) -> None:
        for candidate in candidates:
            if len(selected) >= desired:
                return
            if candidate["target_id"] in selected_ids:
                continue
            selected.append(candidate)
            selected_ids.add(candidate["target_id"])

    # Hard samples explicitly include the origin-context decoy named in the source model.
    if difficulty == "hard":
        add([c for c in prepared if c["signal"] == record["signal"] and c["destination_context"] == record["origin_context"]])

    same_signal = [c for c in prepared if c["signal"] == record["signal"] and c["target_id"] != record["target_id"]]
    same_dtype = [c for c in prepared if c["dtype"] == record["dtype"] and c["signal"] != record["signal"]]
    other = [c for c in prepared if c["dtype"] != record["dtype"]]

    if difficulty == "easy":
        # Easy rows contain distinct signal families, allowing conventional methods to work.
        add(_stable_shuffle(same_dtype + other, f"easy:{record['index']}"))
    else:
        # Medium/hard rows deliberately contain several semantically identical signal candidates.
        add(_stable_shuffle(same_signal, f"same:{record['index']}:{difficulty}"))
        add(_stable_shuffle(same_dtype, f"dtype:{record['index']}:{difficulty}"))
        add(_stable_shuffle(other, f"other:{record['index']}:{difficulty}"))

    shuffled = _stable_shuffle(selected, f"final:{record['index']}:{record['target_id']}")
    # Gold must be present but must never be a positional hint.
    if len(shuffled) > 1 and shuffled[0]["target_id"] == record["target_id"]:
        shuffled[0], shuffled[1] = shuffled[1], shuffled[0]
    return [candidate["target_id"] for candidate in shuffled]


def _build_pair_dataset(artifacts_dir: Path, source_standard: str, target_standard: str, max_rows: int, dataset_root: Path | None = None) -> Path:
    dataset_root = dataset_root or _dataset_root()
    pair_dir = artifacts_dir / "pairs" / _pair_key(source_standard, target_standard)
    pair_dir.mkdir(parents=True, exist_ok=True)
    source_dir = pair_dir / "sources"
    source_dir.mkdir(parents=True, exist_ok=True)

    gt_src = dataset_root / "crosswalk" / "gt_mappings.jsonl"
    raw_records = [
        ingest_mapping_payload(json.loads(line), migrate_legacy=True).model_dump()
        for line in gt_src.read_text().splitlines()
        if line.strip()
    ]
    if not raw_records:
        raise RuntimeError(f"No ground-truth rows found in {gt_src}")

    tiers = ["synthetic", "noisy", "realistic"]
    difficulties = ["easy", "medium", "hard"]
    prepared: list[dict] = []
    total = len(raw_records)

    for i, rec in enumerate(raw_records):
        signal, dtype, unit = _signal_spec(i)
        difficulty = difficulties[i % len(difficulties)]
        destination_context = _alpha_context(i, "zone")
        # +24 preserves both signal family (period 8) and difficulty (period 3).
        origin_context = _alpha_context((i + 24) % total, "zone") if difficulty == "hard" else _alpha_context(i + 1, "origin")
        entity_token = _alpha_context((i * 73 + 19) % total, "entity")
        target_id = _target_id_for_standard(target_standard, destination_context, signal, entity_token)
        prepared.append(
            {
                "index": i,
                "record": rec,
                "signal": signal,
                "dtype": dtype,
                "unit": unit,
                "difficulty": difficulty,
                "destination_context": destination_context,
                "origin_context": origin_context,
                "target_id": target_id,
            }
        )

    rows: list[dict] = []
    gt_rows: list[dict] = []
    for item in prepared[:max_rows]:
        i = item["index"]
        source_fixture, source_id = _write_challenge_source_fixture(
            source_standard=source_standard,
            idx=i,
            source_dir=source_dir,
            signal=item["signal"],
            dtype=item["dtype"],
            unit=item["unit"],
            difficulty=item["difficulty"],
            destination_context=item["destination_context"],
            origin_context=item["origin_context"],
        )
        candidates = _select_challenge_candidates(item, prepared)
        gold_rank = candidates.index(item["target_id"]) + 1
        rec = item["record"]
        gt_rows.append(
            rec
            | {
                "source_path": source_id,
                "target_path": item["target_id"],
                "mapping_type": rec.get("mapping_type", "equivalent"),
            }
        )
        rows.append(
            {
                "id": source_id,
                "mapping_source_path": source_id,
                "target_path": item["target_id"],
                "source_standard": source_standard,
                "target_standard": target_standard,
                "pair": f"{source_standard}->{target_standard}",
                "tier": tiers[i % len(tiers)],
                "difficulty": item["difficulty"],
                "challenge_profile": "distinct_signal" if item["difficulty"] == "easy" else ("context_disambiguation" if item["difficulty"] == "medium" else "origin_destination_disambiguation"),
                "source_path": str(source_fixture),
                "source_record": {
                    "variable_role": "state" if item["signal"] == "state" else "measurement",
                    "datatype": item["dtype"],
                    "unit": item["unit"],
                    "destination_context": item["destination_context"],
                    "origin_context": item["origin_context"],
                    "description": _challenge_description(item["signal"], item["difficulty"], item["destination_context"], item["origin_context"]),
                },
                "target_candidates": candidates,
                "candidate_count": len(candidates),
                "gold_candidate_rank": gold_rank,
                "cardinality_contract": {"mode": "one_to_one", "grouped_1": False, "expected_count": 1},
            }
        )

    target_universe = [item["target_id"] for item in prepared]
    (pair_dir / "dataset.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    (pair_dir / "ground_truth.jsonl").write_text("\n".join(json.dumps(r) for r in gt_rows) + "\n")
    (pair_dir / "target_candidates.jsonl").write_text(
        "\n".join(json.dumps({"target_path": target}) for target in target_universe) + ("\n" if target_universe else "")
    )
    return pair_dir

def _dataset_row_count(pair_dir: Path) -> int:
    dataset_path = pair_dir / "dataset.jsonl"
    if not dataset_path.exists():
        return 0
    return sum(1 for line in dataset_path.read_text(encoding="utf-8").splitlines() if line.strip())


def _run_variant(variant_name: str, pair_dir: Path, cfg_path: Path, logs_dir: Path, seed: int, source_standard: str, target_standard: str) -> tuple[dict, float]:
    out_dir = pair_dir / "results" / variant_name / f"seed{seed}"
    out_dir.mkdir(parents=True, exist_ok=True)
    gt_src = pair_dir / "ground_truth.jsonl"
    if gt_src.exists():
        (out_dir / "ground_truth.jsonl").write_text(gt_src.read_text())
    component_flags = dict(COMPONENT_FLAGS.get(variant_name, {}))
    # Fast profile is used by tests/development and must not require an external
    # Ollama service. The canonical benchmark profile keeps the configured LLM.
    if os.getenv("PROFILE", "").strip().lower() == "fast":
        component_flags["llm"] = False

    env = os.environ.copy()
    env.update(
        {
            "DATASET_DIR": str(pair_dir.resolve()),
            "OUTPUT_DIR": str(out_dir.resolve()),
            "CONFIG_PATH": str(cfg_path.resolve()),
            "SUT_MODE": "embedding_only" if variant_name == "embedding_similarity" else ("adaptive_candidate_ranker" if variant_name == "full_framework" or variant_name.startswith("ablation_") else variant_name),
            "SEED": str(seed),
            # If MAX_ITEMS is not set explicitly, evaluate all rows generated for this pair.
            # This keeps the workflow aligned with benchmark/benchmark_full.json
            # (items_per_standard is 240 by default) instead of silently falling back to 100.
            "MAX_ITEMS": str(int(os.getenv("MAX_ITEMS", str(_dataset_row_count(pair_dir))))),
            "COMPONENT_FLAGS": json.dumps(component_flags),
            "SOURCE_PROTOCOL": source_standard.lower(),
            "TARGET_PROTOCOL": target_standard.lower(),
            "ALLOW_SYNTHETIC_SHORTCUTS": "0",
        }
    )

    start = time.perf_counter()
    log_path = logs_dir / f"{_pair_key(source_standard, target_standard)}_{variant_name}_seed{seed}.log"
    with log_path.open("w") as fp:
        proc = subprocess.Popen(["python", "-u", "-m", "benchmark.run_sut"], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        assert proc.stdout is not None
        for line in proc.stdout:
            print(line, end="", flush=True)
            fp.write(line)
        proc.wait()
    elapsed = time.perf_counter() - start
    if proc.returncode != 0:
        raise RuntimeError(f"variant {variant_name} seed {seed} failed for {_pair_key(source_standard, target_standard)}")

    # Use sample-level Top-1 scoring for the canonical workflow headline metric.
    # Exact triple matching is still exported separately as exact_mapping_* for
    # diagnostics, but can be misleading when the source fixture contains multiple
    # variable-level nodes and the GT row is sample-oriented.
    metrics = evaluate_run(out_dir, evaluation_mode="sample_top1")
    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2))
    metrics["baseline"] = variant_name
    metrics["seed"] = seed
    metrics["pair"] = f"{source_standard}->{target_standard}"
    metrics["time_s"] = elapsed

    results_link = Path("results") / _pair_key(source_standard, target_standard) / variant_name / f"seed{seed}"
    results_link.mkdir(parents=True, exist_ok=True)
    for f in ["metrics.json", "error_analysis.json", "error_summary.json", "retrieval_diagnostics.json", "strategy_usage.json"]:
        src = out_dir / f
        if src.exists():
            (results_link / f).write_text(src.read_text())
    return metrics, elapsed


def _measure_robustness(rows: list[dict]) -> dict:
    by_variant_pair: dict[str, list[dict]] = {}
    for row in rows:
        key = f"{row['pair']}::{row['baseline']}"
        by_variant_pair.setdefault(key, []).append(row)
    out: dict[str, dict] = {}
    for key, runs in by_variant_pair.items():
        f1s = [float(r.get("f1", 0.0)) for r in runs]
        rec1 = [float(r.get("retrieval_recall_at_1", 0.0)) for r in runs]
        out[key] = {"determinism": mean_std_ci(f1s), "prompt_sensitivity": max(f1s) - min(f1s) if f1s else 0.0, "retrieval_quality": mean_std_ci(rec1)}
    return out


def _write_error_tables(artifacts_dir: Path, rows: list[dict]) -> None:
    table_dir = artifacts_dir / "metrics"
    table_dir.mkdir(exist_ok=True)
    csv_path = table_dir / "error_summary.csv"
    with csv_path.open("w", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=["pair", "variant", "seed", "fp", "fn", "schema_invalid", "cardinality_issue", "retrieval_failure", "llm_hallucination"])
        writer.writeheader()
        for row in rows:
            source, target = row["pair"].split("->", 1)
            pred_dir = artifacts_dir / "pairs" / _pair_key(source, target) / "results" / row["baseline"] / f"seed{row['seed']}"
            analysis_path = pred_dir / "error_analysis.json"
            analysis = json.loads(analysis_path.read_text()) if analysis_path.exists() else {}
            reasons = analysis.get("validation_reasons", {})
            writer.writerow(
                {
                    "pair": row["pair"],
                    "variant": row["baseline"],
                    "seed": row["seed"],
                    "fp": len(analysis.get("false_positives", [])),
                    "fn": len(analysis.get("false_negatives", [])),
                    "schema_invalid": reasons.get("schema_invalid", 0),
                    "cardinality_issue": reasons.get("cardinality_issue", 0),
                    "retrieval_failure": len(analysis.get("retrieval_failures", [])),
                    "llm_hallucination": len(analysis.get("llm_hallucinations", [])),
                }
            )


def run_full_workflow() -> int:
    cfg = _load_config(Path(os.getenv("BENCHMARK_CONFIG", "benchmark/benchmark_full.json")))
    seeds = _resolve_seeds(cfg)
    run_id = os.getenv("RUN_ID", _now_run_id(cfg.get("run_id_prefix", "run")))
    artifacts_dir, compat_dir = _artifact_paths(run_id)
    logs_dir = artifacts_dir / "logs"
    logs_dir.mkdir(exist_ok=True)
    try:
        dataset_root = _dataset_root()
        validate_or_generate(dataset_root)
        pairs = [tuple(pair) for pair in cfg.get("pairs", [])]
        variants = [v["name"] for v in cfg["variants"] if v["name"] in CANONICAL_SCENARIOS]
        max_rows = int(os.getenv("MAX_ITEMS", str(cfg.get("items_per_standard", 240))))

        # Lightweight test/development profile. The normal benchmark still uses the
        # configured 240 items, all pairs, and all canonical variants.
        if os.getenv("PROFILE", "").strip().lower() == "fast":
            max_rows = int(os.getenv("FAST_MAX_ITEMS", "3"))
            pairs = pairs[:2]
            variants = [v for v in variants if v == "full_framework"]

        skipped_pairs: list[dict[str, str]] = []
        rows: list[dict] = []

        for source_standard, target_standard in pairs:
            supported, reason = _pair_supported(source_standard, target_standard)
            if not supported:
                skipped_pairs.append({"pair": f"{source_standard}->{target_standard}", "reason": reason})
                print(f"[SKIP] {source_standard}->{target_standard}: {reason}", flush=True)
                continue
            pair_dir = _build_pair_dataset(artifacts_dir, source_standard, target_standard, max_rows, dataset_root)
            for variant in variants:
                for seed in seeds:
                    metrics, _ = _run_variant(variant, pair_dir, Path("benchmark/config.json"), logs_dir, seed, source_standard, target_standard)
                    rows.append(metrics)

        (artifacts_dir / "metrics.json").write_text(json.dumps(rows, indent=2))
        (artifacts_dir / "skipped_pairs.json").write_text(json.dumps(skipped_pairs, indent=2))
        (artifacts_dir / "metrics").mkdir(exist_ok=True)
        robustness = _measure_robustness(rows)
        (artifacts_dir / "metrics" / "advanced_analysis.json").write_text(
            json.dumps(
                {
                    "robustness": robustness,
                    "limitations": ["Unsupported pairs are skipped and recorded in skipped_pairs.json."],
                    "runtime_dependencies": {"model": os.getenv("MODEL_NAME", "gemma4:e2b")},
                },
                indent=2,
            )
        )
        _write_error_tables(artifacts_dir, rows)
        write_report(artifacts_dir, rows)

        if compat_dir.exists() and not compat_dir.is_symlink():
            for p in artifacts_dir.iterdir():
                target = compat_dir / p.name
                if p.is_file() and not target.exists():
                    target.write_text(p.read_text())
        print(f"RUN_ID={run_id}")
        return 0
    except Exception as exc:
        (logs_dir / "error.log").write_text(f"failed: {exc}\n")
        print(f"workflow_failed: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(run_full_workflow())
