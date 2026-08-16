from pathlib import Path


def test_evaluation_image_contains_mutable_dataset_copy() -> None:
    dockerfile = Path("docker/evaluation/Dockerfile").read_text(encoding="utf-8")
    compose = Path("docker-compose.yml").read_text(encoding="utf-8")

    assert "COPY datasets /app/datasets" in dockerfile
    evaluation_block = compose.split("\n  evaluation:\n", 1)[1]
    assert "./:/app" not in evaluation_block
    assert "./datasets:/app/datasets:ro" not in evaluation_block
    assert "./artifacts:/app/artifacts" in evaluation_block
    assert "./results:/app/results" in evaluation_block


def test_evaluation_image_checks_required_standard_adapters() -> None:
    dockerfile = Path("docker/evaluation/Dockerfile").read_text(encoding="utf-8")
    for adapter in ("opcua", "aas", "iec61499", "ieee1451", "iso15926"):
        assert adapter in dockerfile
