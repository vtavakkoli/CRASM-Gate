import json
from pathlib import Path

from benchmark.baselines.external_matchers import export_jsonl_as_owl, parse_alignment_rdf, run_matcher


def test_owl_export_and_alignment_parser(tmp_path: Path, monkeypatch) -> None:
    records = tmp_path / "records.jsonl"
    records.write_text(json.dumps({"id": "aas://manufacturer", "label": "Manufacturer"}) + "\n", encoding="utf-8")
    owl = tmp_path / "source.owl"
    mapping = export_jsonl_as_owl(records, owl)
    assert owl.exists()
    assert "aas://manufacturer" in mapping.values()

    alignment = tmp_path / "alignment.rdf"
    alignment.write_text(
        '''<?xml version="1.0"?>
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns="http://knowledgeweb.semanticweb.org/heterogeneity/alignment#">
  <Alignment><map><Cell>
    <entity1 rdf:resource="urn:source"/><entity2 rdf:resource="urn:target"/>
    <measure>0.95</measure><relation>=</relation>
  </Cell></map></Alignment>
</rdf:RDF>''',
        encoding="utf-8",
    )
    parsed = parse_alignment_rdf(alignment)
    assert parsed == [{"entity1": "urn:source", "entity2": "urn:target", "measure": 0.95, "relation": "="}]

    monkeypatch.delenv("AML_COMMAND", raising=False)
    skipped = run_matcher("aml", records, records, tmp_path / "aml")
    assert skipped["status"] == "skipped"
