import json
from pathlib import Path

from benchmark.real_world.standards import git_blob_sha1, parse_aas_json, parse_opcua_nodeset


def test_parse_minimal_opcua_nodeset(tmp_path: Path) -> None:
    path = tmp_path / "nodeset.xml"
    path.write_text(
        '<?xml version="1.0"?><UANodeSet xmlns="http://opcfoundation.org/UA/2011/03/UANodeSet.xsd">'
        '<UAVariable NodeId="ns=2;s=Temperature" BrowseName="2:Temperature" DataType="Double">'
        '<DisplayName>Temperature</DisplayName><References><Reference ReferenceType="HasComponent">ns=2;s=Sensor</Reference></References>'
        '</UAVariable></UANodeSet>',
        encoding="utf-8",
    )
    records = parse_opcua_nodeset(path)
    assert len(records) == 1
    assert records[0]["standard"] == "OPCUA"
    assert records[0]["label"] == "Temperature"
    assert records[0]["references"][0]["target"] == "ns=2;s=Sensor"


def test_parse_nested_aas_template(tmp_path: Path) -> None:
    path = tmp_path / "template.json"
    path.write_text(
        json.dumps(
            {
                "submodels": [
                    {
                        "idShort": "Nameplate",
                        "modelType": "Submodel",
                        "submodelElements": [
                            {"idShort": "Manufacturer", "modelType": "Property", "valueType": "xs:string"},
                            {
                                "idShort": "Address",
                                "modelType": "SubmodelElementCollection",
                                "value": [{"idShort": "City", "modelType": "Property"}],
                            },
                        ],
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    records = parse_aas_json(path, "template-x")
    assert {record["label"] for record in records} >= {"Nameplate", "Manufacturer", "Address", "City"}
    assert all(record["template_id"] == "template-x" for record in records)


def test_git_blob_sha_matches_git_object_rule() -> None:
    assert git_blob_sha1(b"test content\n") == "d670460b4b4aece5915caf5c68d12f560a9fe3e4"
