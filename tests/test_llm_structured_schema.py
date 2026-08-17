from __future__ import annotations

import json

import pytest

from benchmark.simple_llm_test import SAMPLES, _prompt
from isynkgr.icr.mapping_output_contract import normalize_mapping_item
from isynkgr.llm.ollama import OllamaClient
from isynkgr.llm.schemas import mapping_output_json_schema, resolve_json_schema
from isynkgr.utils.caching import JsonCache


class _FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._payload = payload

    def read(self) -> bytes:
        return json.dumps(self._payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def _valid_mapping() -> dict:
    return {
        "source_path": "opcua://ns=2;s=Machine.Speed",
        "target_path": "aas://machineA/submodel/default/element/speed/value",
        "mapping_type": "equivalent",
        "transform": None,
        "confidence": 0.95,
        "rationale": "Same physical quantity.",
        "evidence": ["same physical quantity"],
    }


def test_mapping_output_schema_requires_numeric_confidence_and_strict_fields() -> None:
    schema = mapping_output_json_schema(min_items=1, max_items=1)
    mappings = schema["properties"]["mappings"]
    item = mappings["items"]
    confidence = item["properties"]["confidence"]

    assert schema["additionalProperties"] is False
    assert mappings["minItems"] == 1
    assert mappings["maxItems"] == 1
    assert item["additionalProperties"] is False
    assert confidence == {"type": "number", "minimum": 0.0, "maximum": 1.0}
    assert set(item["required"]) == {
        "source_path",
        "target_path",
        "mapping_type",
        "transform",
        "confidence",
        "rationale",
        "evidence",
    }


def test_schema_registry_resolves_mapping_contract_aliases() -> None:
    assert resolve_json_schema("MappingOutputContract") is not None
    assert resolve_json_schema("MappingList") is not None

    preflight = resolve_json_schema("simple_llm_test")
    assert preflight is not None
    assert preflight["properties"]["mappings"]["minItems"] == 1
    assert preflight["properties"]["mappings"]["maxItems"] == 1

    assert resolve_json_schema("unknown-contract") is None


def test_ollama_request_uses_json_schema_for_mapping_contract(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    cache = JsonCache(root=str(tmp_path / "cache"))
    monkeypatch.setenv("OLLAMA_IO_LOG", str(tmp_path / "ollama_io.jsonl"))
    client = OllamaClient(model="demo", base_url="http://example", cache=cache)
    request_bodies: list[dict] = []

    def _fake_urlopen(req, timeout=0):  # noqa: ANN001
        request_bodies.append(json.loads(req.data.decode()))
        return _FakeResponse({"response": json.dumps({"mappings": [_valid_mapping()]})})

    monkeypatch.setattr("urllib.request.urlopen", _fake_urlopen)

    result = client.complete_json("prompt", "MappingOutputContract", 42)

    assert result["mappings"][0]["confidence"] == 0.95
    assert len(request_bodies) == 1
    response_format = request_bodies[0]["format"]
    assert isinstance(response_format, dict)
    confidence = response_format["properties"]["mappings"]["items"]["properties"]["confidence"]
    assert confidence["type"] == "number"
    assert confidence["minimum"] == 0.0
    assert confidence["maximum"] == 1.0


def test_unknown_schema_name_keeps_backward_compatible_json_mode(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    cache = JsonCache(root=str(tmp_path / "cache"))
    monkeypatch.setenv("OLLAMA_IO_LOG", str(tmp_path / "ollama_io.jsonl"))
    client = OllamaClient(model="demo", base_url="http://example", cache=cache)
    request_bodies: list[dict] = []

    def _fake_urlopen(req, timeout=0):  # noqa: ANN001
        request_bodies.append(json.loads(req.data.decode()))
        return _FakeResponse({"response": json.dumps({"ok": True})})

    monkeypatch.setattr("urllib.request.urlopen", _fake_urlopen)

    assert client.complete_json("prompt", "legacy-unknown-schema", 42) == {"ok": True}
    assert request_bodies[0]["format"] == "json"


def test_cache_key_includes_resolved_schema(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    cache = JsonCache(root=str(tmp_path / "cache"))
    monkeypatch.setenv("OLLAMA_IO_LOG", str(tmp_path / "ollama_io.jsonl"))
    captured: list[dict] = []

    def _capture_hash(payload):  # noqa: ANN001
        captured.append(payload)
        return "schema-aware-cache-key"

    monkeypatch.setattr("isynkgr.llm.ollama.stable_hash", _capture_hash)

    def _fake_urlopen(req, timeout=0):  # noqa: ANN001
        return _FakeResponse({"response": json.dumps({"mappings": [_valid_mapping()]})})

    monkeypatch.setattr("urllib.request.urlopen", _fake_urlopen)
    client = OllamaClient(model="demo", base_url="http://example", cache=cache)
    client.complete_json("prompt", "simple_llm_test", 42)

    assert captured
    assert isinstance(captured[0]["format"], dict)
    assert captured[0]["format"]["title"] == "MappingOutputContract"


def test_preflight_prompt_explicitly_requires_numeric_confidence() -> None:
    prompt = _prompt(SAMPLES[0])
    assert "confidence MUST be a JSON number" in prompt
    assert "never use labels such as high, medium, or low" in prompt
    assert "transform" in prompt
    assert "evidence MUST be a JSON array of strings" in prompt


def test_contract_remains_strict_if_textual_confidence_bypasses_generation_schema() -> None:
    payload = _valid_mapping() | {"confidence": "high"}
    with pytest.raises(ValueError, match="could not convert string to float"):
        normalize_mapping_item(payload, source_protocol="opcua", target_protocol="aas")
