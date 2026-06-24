from pathlib import Path
import json

from benchmark.full_workflow import _build_pair_dataset, _pair_supported, _synthetic_id_for_standard
from isynkgr.adapters.aas import AASAdapter
from isynkgr.adapters.iec61499 import IEC61499Adapter
from isynkgr.adapters.ieee1451 import IEEE1451Adapter
from isynkgr.adapters.iso15926 import ISO15926Adapter
from isynkgr.adapters.opcua import OPCUAAdapter
from isynkgr.icr.path_validation import is_valid_protocol_path
import isynkgr.pipeline.adaptive_candidate_ranker as ranker_mod
from isynkgr.pipeline.adaptive_candidate_ranker import AdaptiveCandidateRankerPipeline, TranslatorConfig
from isynkgr.retrieval.graphrag import GraphRAGRetriever
from isynkgr.rules.engine import RuleEngine


def test_pair_dataset_loader_creates_pair_specific_files(tmp_path: Path):
    pair_dir = _build_pair_dataset(tmp_path, "OPCUA", "AAS", max_rows=3)
    assert (pair_dir / "dataset.jsonl").exists()
    assert (pair_dir / "ground_truth.jsonl").exists()
    rows = (pair_dir / "dataset.jsonl").read_text().strip().splitlines()
    assert len(rows) == 3


def test_unsupported_pair_reporting():
    ok, reason = _pair_supported("UNKNOWN_SRC", "AAS")
    assert ok is False
    assert "source adapter" in reason


def test_synthetic_ids_remain_protocol_valid():
    assert is_valid_protocol_path(_synthetic_id_for_standard("AAS", 3, ""))
    assert is_valid_protocol_path(_synthetic_id_for_standard("OPCUA", 3, ""))
    assert is_valid_protocol_path(_synthetic_id_for_standard("IEEE1451", 3, ""))
    assert is_valid_protocol_path(_synthetic_id_for_standard("IEC61499", 3, ""))


def test_pair_dataset_uses_hard_negatives_without_gold_position_leak(tmp_path: Path):
    pair_dir = _build_pair_dataset(tmp_path, "OPCUA", "AAS", max_rows=12)
    rows = [json.loads(line) for line in (pair_dir / "dataset.jsonl").read_text().splitlines() if line.strip()]

    assert {row["difficulty"] for row in rows} == {"easy", "medium", "hard"}
    assert all(row["target_path"] in row["target_candidates"] for row in rows)
    assert all(row["target_candidates"][0] != row["target_path"] for row in rows)
    assert all(row["candidate_count"] == len(row["target_candidates"]) for row in rows)
    assert min(row["candidate_count"] for row in rows if row["difficulty"] == "hard") > max(
        row["candidate_count"] for row in rows if row["difficulty"] == "easy"
    )
    assert all(row["gold_candidate_rank"] > 1 for row in rows)


class _NoLLM:
    def complete_json(self, *_args, **_kwargs):
        return {"mappings": []}


def _pipeline() -> AdaptiveCandidateRankerPipeline:
    ranker_mod.ADAPTERS = {
        "opcua": OPCUAAdapter(),
        "aas": AASAdapter(),
        "iec61499": IEC61499Adapter(),
        "ieee1451": IEEE1451Adapter(),
        "iso15926": ISO15926Adapter(),
    }
    return AdaptiveCandidateRankerPipeline(llm=_NoLLM(), retriever=GraphRAGRetriever(top_k=20), rules=RuleEngine())


def test_hard_origin_destination_cases_require_agentic_interpretation(tmp_path: Path):
    pair_dir = _build_pair_dataset(tmp_path, "OPCUA", "AAS", max_rows=12)
    rows = [json.loads(line) for line in (pair_dir / "dataset.jsonl").read_text().splitlines() if line.strip()]
    hard_rows = [row for row in rows if row["difficulty"] == "hard"]

    assert hard_rows, "fixture should include hard origin/destination rows"

    for row in hard_rows:
        source_raw = Path(row["source_path"]).read_text()

        rag_result = _pipeline().run(
            source_standard="opcua",
            target_standard="aas",
            source_raw=source_raw,
            mode="rag_only",
            config=TranslatorConfig(component_flags={"rules": False, "llm": False}),
            target_candidates=row["target_candidates"],
        )
        assert rag_result.mappings[0].target_path != row["target_path"]
        assert rag_result.provenance.metadata["execution"]["llm_ran"] is False
        assert rag_result.provenance.metadata["execution"]["agentic_interpreter_ran"] is False

        agentic_result = _pipeline().run(
            source_standard="opcua",
            target_standard="aas",
            source_raw=source_raw,
            mode="agentic_interpreter",
            config=TranslatorConfig(component_flags={"llm": False, "agentic_interpreter": True, "feedback_repair": True}),
            target_candidates=row["target_candidates"],
        )
        assert agentic_result.mappings[0].target_path == row["target_path"]
        assert agentic_result.provenance.metadata["execution"]["agentic_interpreter_ran"] is True
        ranking = agentic_result.provenance.metadata["component_outputs"]["ranking"]
        selected_rank = ranking[agentic_result.mappings[0].source_path][0]
        assert selected_rank["score_breakdown"]["destination_context_overlap"] >= 1.0
        assert "agentic_interpreter" in selected_rank["support"]
