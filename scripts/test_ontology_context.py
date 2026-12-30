#!/usr/bin/env python3
"""The context of an ontology, and the concepts that name it: files, messages and options.
What reaches RDF is in test/ontology-rdf/."""
import json
import subprocess
import sys
from pathlib import Path

import pytest
from pyld import jsonld

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from _ontology_addresses import Addresses  # noqa: E402  (local modules, path set above)
from _ontology_context import Contexts, load  # noqa: E402

ONTOLOGY = """ontology: { id: harbor, version: 1.0.0 }
entity_types:
  - name: berth
    base: semantic
    schema: { properties: { depth: { type: number }, "a:b": {}, "c/d": {}, "@e": {} } }
relationships: { moors-at: {}, "x:y": {}, uses: {} }
"""
RECORD = """---
id: 00000000-0000-4000-8000-000000000001
type: semantic
created: '2026-01-01T00:00:00Z'
ontology:
  id: harbor
entity:
  name: North Quay
  entity_type: berth
  depth: 4
---

North Quay is invented.
"""
URL = "https://mif-spec.dev/ontologies/harbor.context.jsonld"
MIF = "https://mif-spec.dev/schema/context.jsonld"


def run(script: str, *args: object) -> tuple[int, str, str]:
    done = subprocess.run([sys.executable, str(ROOT / "scripts" / script), *map(str, args)], capture_output=True, text=True)
    return done.returncode, done.stdout, done.stderr


@pytest.fixture
def folder(tmp_path):
    for name, text in {"ont/harbor.ontology.yaml": ONTOLOGY, "bundle/quay.md": RECORD}.items():
        (tmp_path / name).parent.mkdir()
        (tmp_path / name).write_text(text)
    return tmp_path


def change(path: Path, old: str, new: str) -> None:
    text = path.read_text()
    assert old in text
    path.write_text(text.replace(old, new))


def test_the_context_says_what_the_mif_context_says_and_adds_the_names(folder):
    code, _, err = run("yaml2jsonld.py", "--context", folder / "ont/harbor.ontology.yaml")
    assert code == 0
    made = json.loads((folder / "ont/harbor.context.jsonld").read_text())["@context"]
    mif = json.loads((ROOT / "schema/context.jsonld").read_text())["@context"]
    base = "https://mif-spec.dev/ns/ontology/harbor/"
    clear, terms = made["entity"].pop("@context")
    assert clear is None and terms.pop("depth") == f"{base}attribute/depth"
    ns = "https://mif-spec.dev/ns/"
    assert terms == {name: mif[name].replace("mif:", ns).replace("schema:", mif["schema"]) for name in ("EntityData", "name", "entity_type", "entity_id")}
    assert made["relationships"]["@context"]["type"]["@context"].pop("moors-at") == f"{base}relationship/moors-at"
    about = made["statements"]["@context"]
    assert about["relationship"]["@context"]["type"]["@context"].pop("moors-at") == f"{base}relationship/moors-at"
    assert about["attribute"]["@type"] == "@vocab" and about["attribute"]["@context"][1]["depth"] == f"{base}attribute/depth"
    about["attribute"] = about["attribute"]["@id"]
    again = ("entity", "relationships", "statements")
    assert {name: made[name] for name in again} == {name: mif[name] for name in again}
    assert made.keys() == {"@version", "mif", *again}
    for name in ("attribute 'a:b'", "attribute 'c/d'", "attribute '@e'", "relationship 'x:y'"):
        assert f"the name of the {name}" in err
    code, _, err = run("yaml2jsonld.py", "--context", "--strict", folder / "ont/harbor.ontology.yaml", folder / "new")
    assert code == 1 and "attribute 'a:b'" in err and not (folder / "new").exists()


def test_every_published_form_of_the_context_is_valid(folder):
    contexts = load(folder / "ont")
    jsonld.expand({**contexts.context("harbor"), "entity": {"depth": 1}})  # it stands alone


def test_a_projection_names_the_context_and_goes_back_to_markdown(folder):
    code, out, err = run("mif_convert.py", "to-jsonld", folder / "bundle/quay.md", "--ontologies", folder / "ont")
    assert (code, err) == (0, "")
    assert json.loads(out)["@context"] == [MIF, URL]
    (folder / "quay.jsonld").write_text(out)
    assert run("mif_convert.py", "to-markdown", "--strict", folder / "quay.jsonld")[::2] == (0, "")


def test_without_the_option_nothing_changes(folder):
    code, out, err = run("mif_convert.py", "to-jsonld", folder / "bundle/quay.md")
    assert (code, err, json.loads(out)["@context"]) == (0, "", MIF)


def test_an_address_of_its_own_needs_the_ontology_on_the_way_back(folder):
    change(folder / "ont/harbor.ontology.yaml", "version: 1.0.0", "version: 1.0.0, base_uri: 'https://example.org/h/'")
    out = run("mif_convert.py", "to-jsonld", folder / "bundle/quay.md", "--ontologies", folder / "ont")[1]
    assert json.loads(out)["@context"] == [MIF, "https://example.org/h/context.jsonld"]
    (folder / "quay.jsonld").write_text(out)
    assert run("mif_convert.py", "to-markdown", "--strict", folder / "quay.jsonld")[0] == 1
    assert run("mif_convert.py", "to-markdown", "--strict", "--ontologies", folder / "ont", folder / "quay.jsonld")[0] == 0


def test_the_namespaces_of_the_bundle_come_last(folder):
    (folder / "bundle/.mif").mkdir()
    (folder / "bundle/.mif/config.yaml").write_text("namespaces: { farm: 'https://example.org/farm/' }\n")
    assert run("mif_convert.py", "emit-jsonld", folder / "bundle", "--out-dir", folder / "out", "--ontologies", folder / "ont")[0] == 0
    made = json.loads((folder / "out/bundle/quay.jsonld").read_text())
    assert made["@context"] == [MIF, URL, {"farm": "https://example.org/farm/"}]


@pytest.mark.parametrize("path, old, new, message", [
    ("bundle/quay.md", "depth: 4", "dept: 4", "the attribute 'dept' gets no address of 'harbor' in RDF, because 'harbor' does not define it"),
    ("bundle/quay.md", "depth: 4", "a:b: 4", "the attribute 'a:b' gets no address of 'harbor' in RDF, because JSON-LD cannot use the name"),
    ("bundle/quay.md", "entity:", "relationships: [{ type: moors-att, target: /a.md }]\nentity:", "the relationship 'moors-att' gets no address of 'harbor' in RDF, because 'harbor' does not define it"),
    ("bundle/quay.md", "entity:", "relationships: [{ type: 'x:y', target: /a.md }]\nentity:", "the relationship 'x:y' gets no address of 'harbor' in RDF, because JSON-LD cannot use the name"),
    ("bundle/quay.md", "depth: 4", "depth: 4\nprovenance: { statements: [{ attribute: width, confidence: 1 }] }", "the confidence in the attribute 'width' gets no address of 'harbor' in RDF, because 'harbor' does not define it"),
    ("bundle/quay.md", "id: harbor", "id: harbour", "the ontology harbour was not found"),
    ("ont/harbor.ontology.yaml", "version: 1.0.0", "version: 1.0.0, extends: [coast]", "the ontology coast was not found"),
])
def test_what_does_not_reach_rdf_is_named(folder, path, old, new, message):
    change(folder / path, old, new)
    command = ["mif_convert.py", "emit-jsonld", folder / "bundle", "--ontologies", folder / "ont", "--out-dir"]
    code, _, err = run(*command, folder / "out")
    assert code == 0 and f"warning: {folder / 'bundle/quay.md'}: {message}" in err
    code, _, err = run(*command, folder / "strict", "--strict")
    assert code == 1 and f"error: {folder / 'bundle/quay.md'}: {message}" in err and not (folder / "strict").exists()
    single = ["mif_convert.py", "to-jsonld", folder / "bundle/quay.md", folder / "one.jsonld", "--ontologies", folder / "ont"]
    assert run(*single, "--strict")[0] == 1 and not (folder / "one.jsonld").exists()
    assert run(*single)[0] == 0


@pytest.mark.parametrize("text, message", [
    (None, "there is no *.ontology.yaml file"), ("a: [", "cannot be read"), ("a: 1", "has no ontology.id"), (ONTOLOGY, "has the ontology 'harbor' too"),
])
def test_a_folder_that_cannot_be_used_is_an_error(folder, text, message):
    if text is None:
        (folder / "ont/harbor.ontology.yaml").unlink()
    else:
        (folder / "ont/second.ontology.yaml").write_text(text)
    for command in (["to-jsonld", folder / "bundle/quay.md"], ["emit-jsonld", folder / "bundle", "--out-dir", folder / "out"]):
        code, _, err = run("mif_convert.py", *command, "--ontologies", folder / "ont")
        assert code == 1 and message in err and "Traceback" not in err


@pytest.mark.parametrize("second, form", [
    ("{ type: number }", None), ("{ type: string }", None), ("{ type: object }", "@json"), ("{ type: array, items: { type: number } }", "@json"), ("{}", "@json"),
    ("{ type: [number, 'null'] }", "@json"), ("{ type: array, items: { type: [number, 'null'] } }", "@json"), ("{ type: array, items: [] }", "@json"),
])
def test_a_name_with_two_forms_is_one_json_value(folder, second, form):
    change(folder / "ont/harbor.ontology.yaml", "relationships:", f"traits: {{ t: {{ fields: {{ depth: {second} }} }} }}\nrelationships:")
    term = load(folder / "ont").context("harbor")["@context"]["entity"]["@context"][1]["depth"]
    assert (term.get("@type") if isinstance(term, dict) else None) == form


def test_an_inherited_attribute_has_its_definition_too():
    made = Contexts({
        "coast": {"ontology": {"id": "coast"}, "traits": {"t": {"fields": {"tides": {"type": "array", "items": {"type": "string"}}}}}},
        "harbor": {"ontology": {"id": "harbor", "extends": ["coast"]}},
    }).context("harbor")
    terms = made["@context"]["entity"]["@context"][1]
    assert {"tides": terms["tides"]} == {"tides": {"@id": "https://mif-spec.dev/ns/ontology/coast/attribute/tides", "@container": "@list"}}


def expanded(contexts: Contexts, **concept: object) -> dict:
    """The JSON-LD of a concept of `harbor`, without the short names."""
    mif = json.loads((ROOT / "schema/context.jsonld").read_text())["@context"]
    document = {"@context": [mif, contexts.context("harbor")["@context"]], "@id": "urn:mif:x", **concept}
    return jsonld.expand(document, {"base": "https://example.org/bundle/"})[0]


NS = "https://mif-spec.dev/ns/"
OWN = f"{NS}ontology/harbor/"


@pytest.mark.parametrize("old, new, message", [
    ("id: harbor", "id: [x]", "the id of the ontology must be text"),
    ("  depth: 4", "  depth: 4\n  5: x", "the attribute '5' gets no address"),
    ("entity:\n  name: North Quay\n  entity_type: berth\n  depth: 4", "entity: 5\nrelationships: 6\nprovenance: { statements: [7, { attribute: [8] }] }", ""),
])
def test_a_malformed_concept_does_not_stop_the_tool(folder, old, new, message):
    change(folder / "bundle/quay.md", old, new)
    code, _, err = run("mif_convert.py", "to-jsonld", folder / "bundle/quay.md", folder / "x.json", "--ontologies", folder / "ont")
    assert code == 0 and message in err and "Traceback" not in err
    err = run("mif_convert.py", "to-markdown", folder / "x.json", folder / "x.md", "--ontologies", folder / "ont")[2]
    assert "Traceback" not in err


def test_relationships_that_need_no_message(folder):
    types = ["moors-at", "uses", "PartOf", "farm:breeds-with"]
    concept = {"ontology": {"id": "harbor"}, "relationships": [{"type": one, "target": "/a.md"} for one in types]}
    assert load(folder / "ont").for_concept(concept) == (URL, [])


def test_a_relationship_with_the_name_of_its_own_term(folder):
    change(folder / "ont/harbor.ontology.yaml", "moors-at: {}", "moors-at: {}, type: {}")
    types = ["moors-at", "uses", "type"]
    made = expanded(load(folder / "ont"), relationships=[{"type": one, "target": "/a.md"} for one in types])
    assert [one[f"{NS}relationshipType"] for one in made[f"{NS}relationships"]] == [
        [{"@id": f"{OWN}relationship/moors-at"}], [{"@id": f"{NS}Uses"}], [{"@id": f"{OWN}relationship/type"}],
    ]


def test_a_name_that_the_ontology_does_not_define_gets_no_other_meaning(folder):
    entity = {"@type": "EntityData", "name": "Quay", "depth": 4, "summary": "S", "width": 2, "id": 7, "type": 8}
    made = expanded(load(folder / "ont"), entity=entity)
    assert made[f"{NS}entity"] == [{
        "@type": [f"{NS}EntityData"], "https://schema.org/name": [{"@value": "Quay"}], f"{OWN}attribute/depth": [{"@value": 4}],
    }]


@pytest.mark.parametrize("definition, value", [
    ("{ type: string }", "x"), ("{ type: array, items: { type: string } }", ["x", "y"]), ("{ type: object }", {"x": [1]}),
])
def test_an_attribute_with_the_name_entity(folder, definition, value):
    change(folder / "ont/harbor.ontology.yaml", "depth: { type: number }", f"depth: {{ type: number }}, entity: {definition}")
    node, = expanded(load(folder / "ont"), entity={"depth": 4, "entity": value})[f"{NS}entity"]
    assert node[f"{OWN}attribute/depth"] == [{"@value": 4}] and f"{OWN}attribute/entity" in node


@pytest.mark.parametrize("more, own", [("", f"{NS}undefined/attribute"), (", attribute: { type: string }", f"{OWN}attribute/attribute")])
def test_what_a_confidence_is_about(folder, more, own):
    change(folder / "ont/harbor.ontology.yaml", "depth: { type: number }", "depth: { type: number }" + more)
    names = {
        "depth": f"{OWN}attribute/depth", "attribute": own, "name": "https://schema.org/name",
        "width": f"{NS}undefined/width", "summary": f"{NS}undefined/summary",  # neither is an attribute of the ontology
    }
    made = expanded(load(folder / "ont"), provenance={"statements": [{"attribute": one, "confidence": 1} for one in names]})
    statements = made[f"{NS}provenance"][0][f"{NS}statements"]
    assert [one[f"{NS}aboutAttribute"] for one in statements] == [[{"@id": address}] for address in names.values()]


def test_one_address_from_two_parents_is_kept():
    """Section 10.8.9: only where parents give a name different addresses, it gets one of the child.
    validate-ontologies.py refuses two ontologies with one base_uri, but a converter can meet them."""
    base = "https://example.org/coast/"
    fields = {"traits": {"tall": {"fields": {"height": {}}}}, "relationships": {"tends": {}}}
    addresses = Addresses({
        "harbor": {"ontology": {"id": "harbor", "base_uri": base}, **fields},
        "orchard": {"ontology": {"id": "orchard", "base_uri": base}, **fields},
        "island": {"ontology": {"id": "island", "extends": ["harbor", "orchard"]}, **fields},
    })
    assert addresses.relationships("island") == {"tends": f"{base}relationship/tends"}
    assert addresses.attributes("island") == {"height": f"{base}attribute/height"}
