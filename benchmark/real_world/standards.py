from __future__ import annotations

import hashlib
import json
import urllib.request
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree as ET


def git_blob_sha1(data: bytes) -> str:
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()  # noqa: S324 - required to verify Git object identity


def raw_github_url(source: dict) -> str:
    path = quote(str(source["path"]), safe="/")
    return f"https://raw.githubusercontent.com/{source['repository']}/{source['ref']}/{path}"


def fetch_pinned_source(source: dict, cache_root: Path, offline: bool = False) -> Path:
    target = cache_root / str(source["id"]) / Path(str(source["path"])).name
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        if offline:
            raise FileNotFoundError(f"offline cache miss: {target}")
        request = urllib.request.Request(raw_github_url(source), headers={"User-Agent": "Agentic-ISynKGR-research"})
        with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310 - pinned HTTPS URL is constructed above
            target.write_bytes(response.read())

    actual = git_blob_sha1(target.read_bytes())
    expected = str(source["git_blob_sha1"])
    if actual != expected:
        target.unlink(missing_ok=True)
        raise ValueError(f"source integrity failure for {source['id']}: expected git blob {expected}, got {actual}")
    return target


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_opcua_nodeset(path: Path) -> list[dict]:
    root = ET.parse(path).getroot()
    node_classes = {
        "UAObject",
        "UAVariable",
        "UAObjectType",
        "UAVariableType",
        "UAMethod",
        "UADataType",
        "UAReferenceType",
        "UAView",
    }
    records: list[dict] = []
    for node in root:
        node_class = _local_name(node.tag)
        if node_class not in node_classes:
            continue
        display_name = ""
        description = ""
        references: list[dict[str, str]] = []
        for child in node:
            name = _local_name(child.tag)
            if name == "DisplayName":
                display_name = (child.text or "").strip()
            elif name == "Description":
                description = (child.text or "").strip()
            elif name == "References":
                for ref in child:
                    references.append(
                        {
                            "reference_type": str(ref.attrib.get("ReferenceType", "")),
                            "is_forward": str(ref.attrib.get("IsForward", "true")),
                            "target": (ref.text or "").strip(),
                        }
                    )
        browse_name = str(node.attrib.get("BrowseName", ""))
        records.append(
            {
                "standard": "OPCUA",
                "node_class": node_class,
                "id": str(node.attrib.get("NodeId", "")),
                "browse_name": browse_name,
                "label": display_name or browse_name.split(":", 1)[-1],
                "description": description,
                "data_type": str(node.attrib.get("DataType", "")),
                "parent_node_id": str(node.attrib.get("ParentNodeId", "")),
                "references": references,
            }
        )
    return records


def _model_type(element: dict) -> str:
    value = element.get("modelType", "")
    if isinstance(value, dict):
        return str(value.get("name", ""))
    return str(value)


def _semantic_id(element: dict) -> str:
    semantic = element.get("semanticId") or {}
    keys = semantic.get("keys", []) if isinstance(semantic, dict) else []
    if keys and isinstance(keys[0], dict):
        return str(keys[0].get("value", ""))
    return ""


def parse_aas_json(path: Path, template_id: str = "") -> list[dict]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    submodels = payload.get("submodels", []) if isinstance(payload, dict) else []
    records: list[dict] = []

    def visit(element: dict, parent_path: str) -> None:
        id_short = str(element.get("idShort", "")).strip()
        current_path = f"{parent_path}/{id_short}" if id_short else parent_path
        model_type = _model_type(element)
        if id_short:
            records.append(
                {
                    "standard": "AAS",
                    "template_id": template_id,
                    "id": current_path,
                    "id_short": id_short,
                    "label": id_short,
                    "model_type": model_type,
                    "semantic_id": _semantic_id(element),
                    "value_type": str(element.get("valueType", "")),
                    "description": element.get("description", []),
                }
            )

        for key in ("submodelElements", "statements", "annotations"):
            children = element.get(key, [])
            if isinstance(children, list):
                for child in children:
                    if isinstance(child, dict):
                        visit(child, current_path)
        value = element.get("value")
        if isinstance(value, list):
            for child in value:
                if isinstance(child, dict) and ("idShort" in child or "modelType" in child):
                    visit(child, current_path)

    for submodel in submodels:
        if not isinstance(submodel, dict):
            continue
        root_name = str(submodel.get("idShort", "Submodel"))
        records.append(
            {
                "standard": "AAS",
                "template_id": template_id,
                "id": root_name,
                "id_short": root_name,
                "label": root_name,
                "model_type": "Submodel",
                "semantic_id": _semantic_id(submodel),
                "value_type": "",
                "description": submodel.get("description", []),
            }
        )
        for element in submodel.get("submodelElements", []) or []:
            if isinstance(element, dict):
                visit(element, root_name)
    return records


def load_source_registry(path: Path) -> list[dict]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return list(payload.get("sources", []))
