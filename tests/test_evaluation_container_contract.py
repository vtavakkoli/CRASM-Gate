from pathlib import Path

from isynkgr.pipeline.adaptive_candidate_ranker import ADAPTERS


def test_evaluation_workspace_dataset_tree_is_writable() -> None:
    """The evaluation image must be able to regenerate stale benchmark fixtures.

    This is intentionally a runtime contract rather than a Dockerfile-text test so
    the same assertion works both on the host checkout and inside the built image.
    """

    dataset_root = Path("datasets")
    assert dataset_root.is_dir(), "evaluation workspace is missing datasets/"

    probe = dataset_root / ".evaluation-write-probe"
    try:
        probe.write_text("writable\n", encoding="utf-8")
        assert probe.read_text(encoding="utf-8") == "writable\n"
    finally:
        probe.unlink(missing_ok=True)


def test_required_standard_adapters_are_registered_at_runtime() -> None:
    required = {"opcua", "aas", "iec61499", "ieee1451", "iso15926"}
    missing = required.difference(ADAPTERS)
    assert not missing, f"missing standard adapters: {sorted(missing)}"
