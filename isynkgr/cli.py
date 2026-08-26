from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from isynkgr.pipeline.adaptive_candidate_ranker import TranslatorConfig
from isynkgr.translator import Translator

PUBLIC_MODES: tuple[str, ...] = (
    "crasm",
    "crasm_gate",
    "llm_only",
    "rag_only",
    "rule_only",
    "embedding_only",
    "semantic_graph_calibrated",
)

# Kept for exact reproduction of historical scripts/artifacts. New commands should
# use ``crasm`` and ``crasm_gate`` rather than implementation strategy names.
LEGACY_MODES: tuple[str, ...] = (
    "crasm_llm",
    "crasm+llm",
    "adaptive_candidate_ranker",
    "agentic_interpreter",
    "graph_only",
)

MODES: tuple[str, ...] = (*PUBLIC_MODES, *LEGACY_MODES)


def _load_candidate_file(path: str | None) -> list[str]:
    if not path:
        return []
    candidate_path = Path(path)
    if not candidate_path.is_file():
        raise FileNotFoundError(f"Candidate file not found: {candidate_path}")

    candidates: list[str] = []
    for raw_line in candidate_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("{"):
            row = json.loads(line)
            value = str(row.get("target_path") or row.get("path") or "").strip()
        else:
            value = line
        if value:
            candidates.append(value)
    return list(dict.fromkeys(candidates))


def build_translate_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="crasm-translate",
        description=(
            "Cross-standard semantic mapping with CRASM (deterministic) or "
            "CRASM-Gate (selectively model-assisted)."
        ),
    )
    parser.add_argument("source_standard", help="Source standard, e.g. opcua or aas")
    parser.add_argument("target_standard", help="Target standard, e.g. aas or ieee1451")
    parser.add_argument("source", help="Source artifact path")
    parser.add_argument(
        "--mode",
        default="crasm",
        choices=MODES,
        help=(
            "Translation strategy. 'crasm' is the deterministic proposed method; "
            "'crasm_gate' is the complete gated model-assisted framework. "
            "LLM-enabled modes require a reachable Ollama endpoint."
        ),
    )
    parser.add_argument(
        "--candidate",
        action="append",
        default=[],
        help="Allowed target path. Repeat this option to provide multiple candidates.",
    )
    parser.add_argument(
        "--candidate-file",
        help="File containing target paths, one per line or JSONL objects with target_path/path.",
    )
    parser.add_argument("--model", default="gemma4:e2b", help="Ollama model name for model-assisted modes")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", help="Write JSON result to this file instead of stdout")
    parser.add_argument("--compact", action="store_true", help="Emit compact JSON")
    return parser


def translate_cli(argv: Sequence[str] | None = None) -> int:
    parser = build_translate_parser()
    args = parser.parse_args(argv)

    candidates = list(dict.fromkeys([*args.candidate, *_load_candidate_file(args.candidate_file)]))
    config = TranslatorConfig(model_name=args.model, seed=args.seed)
    translator = Translator(config)
    result = translator.translate(
        args.source_standard,
        args.target_standard,
        args.source,
        mode=args.mode,
        target_candidates=candidates or None,
    )

    payload = result.model_dump_json(indent=None if args.compact else 2)
    if args.output:
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)
    return 0


def gen_samples_main() -> None:
    # Imported lazily so installing the runtime translator does not load the
    # research/benchmark stack unless this command is explicitly requested.
    from isynkgr.evaluation.data_gen.generate_ground_truth import generate as gen_gt
    from isynkgr.evaluation.data_gen.generate_samples import generate as gen_samples
    from isynkgr.evaluation.data_gen.validate_data import main as validate

    samples = Path("data/samples")
    gt = Path("data/ground_truth")
    gen_samples(samples, 100)
    gen_gt(samples, gt)
    validate(samples, gt)


def run_bench_cli() -> None:
    from isynkgr.evaluation.benchmark_runner import main as run_bench_main

    run_bench_main()
