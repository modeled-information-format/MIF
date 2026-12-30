#!/usr/bin/env python3
"""Confidence in one statement (SPECIFICATION.md 12.4): the form, the check that the concept has
what an entry names, and the way to JSON-LD and back. RDF is in test/ontology-rdf/."""
import json
import sys
from pathlib import Path

import pytest
from pyld import jsonld

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import mif_convert  # noqa: E402  (local modules, path set above)
import okf_validate  # noqa: E402
from test_spec_examples import validator  # noqa: E402

LINK = {"type": "part-of", "target": "/harbor.md"}
CONCEPT = {
    "id": "00000000-0000-4000-8000-000000000001",
    "type": "semantic",
    "created": "2026-01-01T00:00:00Z",
    "entity": {"name": "Low Light", "built": 1860, "height": None},
    "relationships": [LINK, {"type": "uses", "target": "/lamp.md"}],
}
BODY = "Invented.\n\n## Relationships\n\n- part-of [Harbor](/harbor.md)\n- uses [Lamp](/lamp.md)\n"


def concept(*statements: object) -> dict:
    return {**CONCEPT, "provenance": {"confidence": 0.9, "statements": list(statements)}}


@pytest.mark.parametrize("statement, valid", [
    ({"attribute": "built", "confidence": 0}, True),
    ({"relationship": LINK, "confidence": 1}, True),
    ({"attribute": "built"}, False),
    ({"confidence": 0.5}, False),
    ({"attribute": "built", "relationship": LINK, "confidence": 0.5}, False),
    ({"attribute": "built", "confidence": 1.1}, False),
    ({"attribute": "built", "confidence": "0.5"}, False),
    ({"attribute": "built", "confidence": 0.5, "why": "x"}, False),
    ({"relationship": {"type": "part-of"}, "confidence": 0.5}, False),
])
def test_the_form_of_an_entry(statement, valid):
    assert validator().is_valid(mif_convert.md_to_jsonld(concept(statement), BODY)) is valid


def errors(tmp_path: Path, *statements: object) -> list[str]:
    (tmp_path / "light.md").write_text(mif_convert.serialize_markdown(concept(*statements), BODY))
    return okf_validate.validate_bundle(tmp_path)[0]


@pytest.mark.parametrize("statements, message", [
    ([{"attribute": "built", "confidence": 0.4}, {"attribute": "name", "confidence": 1}, {"relationship": LINK, "confidence": 0.7}], None),
    ([{"attribute": "height", "confidence": 0.4}], None),
    ([{"attribute": "bulit", "confidence": 0.4}], "statements[0]: the concept does not have the attribute 'bulit'"),
    ([{"relationship": {**LINK, "target": "/quay.md"}, "confidence": 1}], "statements[0]: the concept does not have the relationship ('part-of', '/quay.md')"),
    ([{"attribute": "built", "confidence": 1}, {"attribute": "built", "confidence": 0}], "statements[1]: the attribute 'built' is there twice"),
    ([{"relationship": LINK, "confidence": 1}] * 2, "statements[1]: the relationship ('part-of', '/harbor.md') is there twice"),
])
def test_an_entry_names_what_the_concept_has(tmp_path, statements, message):
    found = errors(tmp_path, *statements)
    assert found == [] if message is None else len(found) == 1 and message in found[0]


@pytest.mark.parametrize("statement", ["text", None, {"relationship": "text"}, {"attribute": ["x"]}, {}])
def test_a_wrong_form_does_not_stop_the_check(tmp_path, statement):
    errors(tmp_path, statement)


def test_without_the_context_of_an_ontology_an_attribute_is_named_by_its_text():
    document = mif_convert.md_to_jsonld(concept({"attribute": "built", "confidence": 0.4}, {"relationship": LINK, "confidence": 0.7}), BODY)
    document["@context"] = json.loads((ROOT / "schema/context.jsonld").read_text())["@context"]
    mif = "https://mif-spec.dev/ns/"
    node = jsonld.expand(document, {"base": "https://example.org/"})[0]
    first, second = node[f"{mif}provenance"][0][f"{mif}statements"]
    assert first == {f"{mif}aboutAttribute": [{"@value": "built"}], f"{mif}confidence": [{"@value": 0.4}]}
    assert second[f"{mif}aboutRelationship"] == [{f"{mif}relationshipType": [{"@id": f"{mif}PartOf"}], f"{mif}target": [{"@id": "https://example.org/harbor.md"}]}]
