from __future__ import annotations

from typing import Any

from isynkgr.icr.mapping_schema import MappingTransformOp, MappingType

MAPPING_OUTPUT_SCHEMA_VERSION = "1.0.0"


def mapping_output_json_schema(*, min_items: int | None = None, max_items: int | None = None) -> dict[str, Any]:
    """Return the canonical JSON Schema for LLM mapping output.

    The same contract is used by the production mapping pipeline and the local
    LLM capability preflight. Keeping it in one place prevents prompt/schema
    drift, especially for fields such as ``confidence`` where a free-form model
    may otherwise emit labels such as ``\"high\"`` instead of a number.
    """

    mappings_schema: dict[str, Any] = {
        "type": "array",
        "items": {
            "type": "object",
            "additionalProperties": False,
            "required": [
                "source_path",
                "target_path",
                "mapping_type",
                "transform",
                "confidence",
                "rationale",
                "evidence",
            ],
            "properties": {
                "source_path": {"type": "string", "minLength": 1},
                "target_path": {"type": "string"},
                "mapping_type": {
                    "type": "string",
                    "enum": [item.value for item in MappingType],
                },
                "transform": {
                    "anyOf": [
                        {"type": "null"},
                        {
                            "type": "object",
                            "additionalProperties": False,
                            "required": ["op", "args"],
                            "properties": {
                                "op": {
                                    "type": "string",
                                    "enum": [item.value for item in MappingTransformOp],
                                },
                                "args": {"type": "object"},
                            },
                        },
                    ]
                },
                "confidence": {
                    "type": "number",
                    "minimum": 0.0,
                    "maximum": 1.0,
                },
                "rationale": {
                    "type": "string",
                    "minLength": 8,
                    "maxLength": 1000,
                },
                "evidence": {
                    "type": "array",
                    "items": {"type": "string"},
                },
            },
        },
    }
    if min_items is not None:
        mappings_schema["minItems"] = min_items
    if max_items is not None:
        mappings_schema["maxItems"] = max_items

    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "MappingOutputContract",
        "type": "object",
        "additionalProperties": False,
        "required": ["mappings"],
        "properties": {"mappings": mappings_schema},
    }


def resolve_json_schema(schema_name: str) -> dict[str, Any] | None:
    """Resolve historical schema names to an actual JSON Schema.

    Unknown names intentionally fall back to Ollama's ordinary JSON mode so
    legacy callers remain backward compatible. Mapping-related names use the
    strict contract above.
    """

    key = str(schema_name or "").strip().lower().replace("-", "_")
    if key == "simple_llm_test":
        return mapping_output_json_schema(min_items=1, max_items=1)
    if key in {"mappingoutputcontract", "mapping_output_contract", "mappinglist", "mapping_list"}:
        return mapping_output_json_schema()
    return None


__all__ = ["MAPPING_OUTPUT_SCHEMA_VERSION", "mapping_output_json_schema", "resolve_json_schema"]
