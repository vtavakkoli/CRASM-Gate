from __future__ import annotations

from benchmark.research.multiseed import _aggregate_replicates


def _row(*, replicate: int, variant: str, f1: float) -> dict:
    return {
        "replicate": replicate,
        "variant": variant,
        "f1": f1,
        "precision": f1,
        "recall": f1,
        "validity_rate": 1.0,
        "latency_s": 0.1,
    }


def test_research_summary_uses_crasm_gate_publication_label() -> None:
    summaries = _aggregate_replicates(
        [
            _row(replicate=0, variant="full_framework", f1=0.99),
            _row(replicate=1, variant="full_framework", f1=1.0),
            _row(replicate=0, variant="agentic_interpreter", f1=0.98),
            _row(replicate=1, variant="agentic_interpreter", f1=0.99),
        ]
    )
    labels = {item["variant"]: item["variant_label"] for item in summaries}
    assert labels["full_framework"] == "CRASM-Gate"
    assert labels["agentic_interpreter"] == "CRASM"
