#!/usr/bin/env python3
"""Regression suite: the JSON-LD export of an ontology loses nothing and expands."""
import importlib.util
import json
from pathlib import Path

import jsonschema
import pytest
import yaml
from pyld import jsonld

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("yaml2jsonld", ROOT / "scripts" / "yaml2jsonld.py")
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

NS = "https://mif-spec.dev/ns/"
SOURCE = yaml.safe_load("""
ontology:
  id: harbor
  version: 1.0.0
  extends: [mif-base, shared-traits]
entity_types:
  - name: ship
    base: semantic
    traits: [tracked]
    schema:
      required: [id]
      properties:
        id: { type: string }
        status: { type: string }
traits:
  tracked:
    extends: [timed]
    fields:
      status: { type: string, enum: [afloat, sunk] }
  owned:
    fields:
      status: { type: string, enum: [leased, sold] }
discovery:
  enabled: true
  content_patterns:
    - { pattern: "ship", suggest_entity: ship }
  file_patterns:
    - { pattern: "ships/", namespaces: [_semantic/ships] }
""")


@pytest.fixture(scope="module")
def expanded() -> dict:
    exported = json.loads(json.dumps(_mod.yaml_to_jsonld(SOURCE)))
    return jsonld.expand(exported, {"base": "https://example.org/"})[0]


def values(node: dict, term: str) -> list:
    return node[NS + term]


def test_extends_is_kept_in_order(expanded):
    ids = [x["@id"] for x in values(expanded, "extends")[0]["@list"]]
    assert ids == [f"{NS}ontology/mif-base", f"{NS}ontology/shared-traits"]


@pytest.mark.parametrize("empty", [None, []])
def test_empty_extends_means_no_parents(empty):
    out = _mod.yaml_to_jsonld({"ontology": {"id": "a", "extends": empty}, "traits": {"t": {"extends": empty}}})
    assert "extends" not in out and "extends" not in out["traits"]["t"]


def test_extends_must_be_a_list():
    with pytest.raises(ValueError, match="extends must be a list, not 'mif-base'"):
        _mod.yaml_to_jsonld({"ontology": {"id": "a", "extends": "mif-base"}})


@pytest.mark.parametrize(
    "rest",
    [{"entity_types": [{"name": "t", "traits": "audit"}]}, {"relationships": {"r": {"from": "ship"}}}, {"relationships": {"r": {"to": "ship"}}}],
    ids=["traits", "from", "to"],
)
def test_a_text_is_not_split_into_letters(rest):
    with pytest.raises(ValueError, match="must be a list"):
        _mod.yaml_to_jsonld({"ontology": {"id": "a"}, **rest})


def test_an_empty_section_counts_as_absent():
    empty = dict.fromkeys(["namespaces", "entity_types", "traits", "relationships", "discovery"])
    alone = {"ontology": {"id": "a"}}
    assert _mod.yaml_to_jsonld({**alone, **empty}) == _mod.yaml_to_jsonld(alone)


def test_the_key_names_an_entity_type():
    out = _mod.yaml_to_jsonld({"ontology": {"id": "a"}, "entity_types": {"ship": {"name": "other"}}})
    assert [(e["name"], e["@id"]) for e in out["entity_types"]] == [("ship", "mif:entityType/ship")]


def test_entity_schema_is_one_json_value(expanded):
    ship = values(expanded, "definesEntityType")[0]["@list"][0]
    assert values(ship, "entitySchema") == [{"@type": "@json", "@value": SOURCE["entity_types"][0]["schema"]}]


def test_traits_keep_their_own_fields(expanded):
    traits = {t["@id"].rsplit("/", 1)[1]: t for t in values(expanded, "definesTrait")}
    for name, source in SOURCE["traits"].items():
        assert values(traits[name], "hasField")[0]["@value"] == source["fields"]
    assert [x["@id"] for x in values(traits["tracked"], "extends")[0]["@list"]] == [f"{NS}trait/timed"]


def test_discovery_patterns_are_kept(expanded):
    discovery = values(expanded, "discoveryConfig")[0]
    assert values(discovery, "contentPatterns")[0]["@value"] == SOURCE["discovery"]["content_patterns"]
    assert values(discovery, "filePatterns")[0]["@value"] == SOURCE["discovery"]["file_patterns"]


def test_a_date_is_written_as_text_and_a_failure_keeps_the_old_file(tmp_path):
    source, target = tmp_path / "a.ontology.yaml", tmp_path / "a.jsonld"
    entity = "ontology: { id: a, version: 1.0.0 }\nentity_types:\n  - { name: t, base: semantic, schema: { properties: { d: { enum: [%s] } } } }\n"
    source.write_text(entity % "2026-01-01")
    _mod.convert_file(source, target)
    good = target.read_text()
    assert '"2026-01-01"' in good
    source.write_text(entity % ".nan")
    with pytest.raises(ValueError):
        _mod.convert_file(source, target)
    assert target.read_text() == good


def test_patterns_of_two_ontologies_have_different_identifiers():
    ids = [
        _mod.yaml_to_jsonld({"ontology": {"id": name}, "discovery": {"patterns": [{"content_pattern": "x"}]}})["discovery"]["patterns"][0]["@id"]
        for name in ("harbor", "farm")
    ]
    assert ids == ["mif:pattern/harbor/0", "mif:pattern/farm/0"]


@pytest.mark.parametrize("folder", ["missing", "with-a-bad-file"])
def test_all_reports_a_failure(folder, tmp_path, monkeypatch):
    (tmp_path / "with-a-bad-file").mkdir()
    (tmp_path / "with-a-bad-file/good.ontology.yaml").write_text("ontology: { id: a, version: 1.0.0 }\n")
    (tmp_path / "with-a-bad-file/bad.ontology.yaml").write_text("ontology: [\n")
    monkeypatch.setattr("sys.argv", ["yaml2jsonld.py", "--all", "--path", str(tmp_path / folder)])
    with pytest.raises(SystemExit) as stop:
        _mod.main()
    assert stop.value.code == 1


def test_all_finds_parents_in_the_other_folder(tmp_path, monkeypatch):
    for name, more in {"kid": ", extends: [coast]", "coast": ""}.items():
        (tmp_path / name).mkdir()
        (tmp_path / name / f"{name}.ontology.yaml").write_text(f"ontology: {{ id: {name}, version: 1.0.0{more} }}\n")
    command = ["yaml2jsonld.py", "--all", "--strict", "--path", str(tmp_path / "kid")]
    for more, code in ([], 1), (["--ontologies", str(tmp_path / "coast")], 0):
        monkeypatch.setattr("sys.argv", [*command, *more])
        with pytest.raises(SystemExit) as stop:
            _mod.main()
        assert stop.value.code == code
    assert not list((tmp_path / "coast").glob("*.jsonld"))


def test_a_name_without_content_is_empty():
    made = _mod.yaml_to_jsonld({
        "ontology": {"id": "a"},
        "traits": {"t": None},
        "relationships": {"r": None},
        "discovery": {"patterns": None, "content_patterns": None},
    })
    assert made["traits"]["t"] == {"@id": "mif:trait/t", "@type": "mif:Trait", "name": "t"}
    assert made["relationships"]["r"]["name"] == "r"
    assert set(made["discovery"]) == {"enabled", "confidence_threshold"}


LOSING = """ontology: { id: a, version: 1.0.0 }
entity_types:
  - { name: ship, base: semantic, source_vocab: Invented, schema: { "x-kept": 1 } }
  - { name: buoy, base: semantic, source_vocab: Invented }
  - { name: pier, base: semantic }
"""


@pytest.mark.parametrize("args", [[], ["--strict"]])
def test_a_lost_key_is_a_warning_or_an_error(args, tmp_path, monkeypatch, capsys):
    source, target = tmp_path / "a.ontology.yaml", tmp_path / "a.ontology.jsonld"
    source.write_text(LOSING)
    for command in ([str(source)], ["--all", "--path", str(tmp_path)]):
        monkeypatch.setattr("sys.argv", ["yaml2jsonld.py", *command, *args])
        if args or "--all" in command:
            with pytest.raises(SystemExit) as stop:
                _mod.main()
            assert stop.value.code == (1 if args else 0)
        else:
            _mod.main()
        assert target.exists() is (not args)
        assert "the key 'source_vocab' of entity_types (ship, buoy)" in capsys.readouterr().err


@pytest.mark.parametrize("data, lost", [
    ({"id": "a", "version": "1.0.0", "owner": "x"}, [("", "", "owner")]),
    ({"ontology": None, "relationships": None, "traits": {"t": None}}, []),
    ({"namespaces": {"n": 5, "m": {"children": ["x"]}, "s": "text"}}, [("namespaces", "", "n"), ("namespaces", "m", "children")]),
    ({"entity_types": {"ship": {"color": "red"}, "buoy": None}}, [("entity_types", "ship", "color")]),
])
def test_keys_in_unusual_places_are_named(data, lost):
    assert _mod.lost_keys(data) == lost


def test_every_carried_key_is_in_the_json():
    """A key on the list that a function does not carry would be lost without a word."""
    entry = {"extends": ["x"], "from": ["x"], "to": ["x"], "traits": ["x"], "subtype_of": ["x"], "children": {"x": None}, "schema": {}, "fields": {}, "patterns": [dict.fromkeys(_mod.PATTERN_KEYS, "x")], "strategies": [{**dict.fromkeys(_mod.STRATEGY_KEYS, "x"), "follow": [dict.fromkeys(_mod.FOLLOW_KEYS, "x")]}]}
    data = {section: {key: entry.get(key, "x") for key in keys} for section, keys in _mod.CARRIED.items()}
    data = {k: v if k in ("ontology", "discovery") else [v] if k == "entity_types" else {"one": v} for k, v in data.items()}
    made = _mod.yaml_to_jsonld(data)
    places = {"ontology": made, "discovery": made["discovery"], "entity_types": made["entity_types"][0]}
    for section, keys in _mod.CARRIED.items():
        node = places.get(section) or made[section]["one"]
        assert keys - {"id"} <= node.keys(), section
    assert _mod.PATTERN_KEYS <= made["discovery"]["patterns"][0].keys()
    route = made["discovery"]["strategies"][0]
    assert _mod.STRATEGY_KEYS <= route.keys() and _mod.FOLLOW_KEYS <= route["follow"][0].keys()


def test_the_metadata_of_a_relationship_is_one_json_value():
    block = {"shift": {"type": "string", "enum": ["day", "night"]}}
    made = _mod.yaml_to_jsonld({"ontology": {"id": "a"}, "relationships": {"r": {"metadata": block}}})
    node = jsonld.expand(made, {"base": "https://example.org/"})[0]
    assert values(values(node, "definesRelationship")[0], "takesMetadata") == [{"@type": "@json", "@value": block}]


def test_the_strategies_of_an_ontology():
    made = _mod.yaml_to_jsonld({
        "ontology": {"id": "docs"}, "relationships": {"realized-by": None},
        "discovery": {"description": "Ways", "strategies": [
            {"name": "lineage", "start": "decision", "follow": ["realized-by", {"type": "supersedes", "direction": "incoming"}]},
        ]},
    })["discovery"]
    assert made == {
        "enabled": False, "confidence_threshold": 0.8, "description": "Ways",
        "strategies": [{
            "name": "lineage", "start": "mif:entityType/decision",
            "follow": [
                {"type": "https://mif-spec.dev/ns/ontology/docs/relationship/realized-by", "direction": "either"},
                {"type": "https://mif-spec.dev/ns/Supersedes", "direction": "incoming"},
            ],
        }],
    }


def test_a_route_is_not_read_letter_by_letter():
    with pytest.raises(ValueError, match="follow must be a list, not 'uses'"):
        _mod.yaml_to_jsonld({"ontology": {"id": "a"}, "discovery": {"strategies": [{"name": "r", "start": "b", "follow": "uses"}]}})


def test_the_phrases_of_a_relationship_are_one_json_value():
    phrases = {"forward": ["looks after"], "backward": ["is looked after by"]}
    made = _mod.yaml_to_jsonld({"ontology": {"id": "a"}, "relationships": {"r": {"phrases": phrases}}})
    node = jsonld.expand(made, {"base": "https://example.org/"})[0]
    assert values(values(node, "definesRelationship")[0], "phrases") == [{"@type": "@json", "@value": phrases}]


FAMILY = {
    "coast": {"traits": {"t": {"fields": {"depth": {"mappings": {"closeMatch": ["urn:x:1"]}}}}}},
    "harbor": {"extends": ["coast"], "entity_types": [
        {"name": "berth", "schema": {"properties": {"depth": {"mappings": {"closeMatch": ["urn:x:1", "urn:x:2"], "broadMatch": ["urn:x:3"]}}, "side of quay": {}, "name": {}}}},
        {"name": "pier", "schema": {"properties": {"depth": {}, "name": {"mappings": {"exactMatch": ["urn:x:4"]}}}}},
    ]},
    "bay": {"traits": {"t": {"fields": {"depth": {}}}}},
    "island": {"extends": ["harbor", "bay", "coast"], "traits": {"t": {"fields": {"depth": {}}}}},
    "cove": {"extends": ["island"], "traits": {"t": {"fields": {"depth": {}}}}},
    "loop": {"extends": ["loop"], "traits": {"t": {"fields": {"depth": {}}}}},
}
FAMILY = {oid: {"ontology": {"id": oid, "extends": data.pop("extends", [])}, **data} for oid, data in FAMILY.items()}


@pytest.mark.parametrize("oid, owner", [("coast", "coast"), ("harbor", "coast"), ("island", "island"), ("cove", "island"), ("loop", "loop")])
def test_an_attribute_keeps_the_address_that_it_inherits(oid, owner):
    made = _mod.yaml_to_jsonld(FAMILY[oid], FAMILY)["attributes"]["depth"]
    assert made["@id"] == f"{NS}ontology/{owner}/attribute/depth"


def test_the_matches_of_all_definitions_of_an_attribute_count():
    made = _mod.yaml_to_jsonld(FAMILY["harbor"], FAMILY)["attributes"]
    assert made["depth"]["mappings"] == {"closeMatch": ["urn:x:1", "urn:x:2"], "broadMatch": ["urn:x:3"]}
    assert made["side of quay"]["@id"] == f"{NS}ontology/harbor/attribute/side%20of%20quay"
    assert made["name"] == {"@id": "https://schema.org/name", "@type": "mif:Attribute", "name": "name", "mappings": {"exactMatch": ["urn:x:4"]}}


@pytest.mark.parametrize("place", ["beside", "folder", "nowhere"])
def test_a_parent_is_looked_for_beside_the_file_and_in_the_folder(place, tmp_path, monkeypatch, capsys):
    child, parents = tmp_path / "in" / "harbor.ontology.yaml", tmp_path / ("in" if place == "beside" else "other/deep")
    child.parent.mkdir()
    parents.mkdir(parents=True, exist_ok=True)
    child.write_text(yaml.safe_dump(FAMILY["harbor"]))
    (parents / "coast.ontology.yaml").write_text(yaml.safe_dump(FAMILY["coast"]))
    monkeypatch.setattr("sys.argv", ["yaml2jsonld.py", str(child), *(["--ontologies", str(tmp_path / "other")] if place == "folder" else [])])
    _mod.main()
    owner = "harbor" if place == "nowhere" else "coast"
    assert json.loads(child.with_suffix(".jsonld").read_text())["attributes"]["depth"]["@id"] == f"{NS}ontology/{owner}/attribute/depth"
    assert ("it extends coast, which was not found" in capsys.readouterr().err) is (place == "nowhere")
    if place == "nowhere":
        with pytest.raises(ValueError, match="it extends coast"):
            _mod.convert_file(child, strict=True)


def _schema_errors(mappings) -> list[str]:
    schema = json.loads((ROOT / "schema/ontology/ontology.schema.json").read_text())
    ontology = {"ontology": {"id": "a", "version": "1.0.0"}, "relationships": {"r": {"mappings": mappings}}}
    return [e.message for e in jsonschema.Draft202012Validator(schema).iter_errors(ontology)]


@pytest.mark.parametrize("mappings, valid", [
    ({"exactMatch": ["https://schema.org/height"], "relatedMatch": ["urn:isbn:0"]}, True),
    ({"exactMatch": "https://schema.org/height"}, False),
    ({"exactMatch": ["schema:height"]}, False),
    ({"exactMatch": ["https://example.org/two words"]}, False),
    ({"exactMatch": []}, False),
    ({"sameAs": ["https://schema.org/height"]}, False),
])
def test_a_match_has_a_skos_property_and_a_full_address(mappings, valid):
    assert (_schema_errors(mappings) == []) is valid


def test_the_nine_core_relationships_have_the_addresses_of_the_context():
    context = json.loads((ROOT / "schema/context.jsonld").read_text())["@context"]
    core = context["relationships"]["@context"]["type"]["@context"]
    from _ontology_addresses import CORE_RELATIONSHIPS  # beside yaml2jsonld.py, which is loaded above

    assert CORE_RELATIONSHIPS == {name: iri.replace("mif:", NS) for name, iri in core.items()}


@pytest.mark.parametrize("base, valid", [
    ("https://example.org/harbor/", True), ("https://example.org/harbor", False), ("https://example.org/harbor#", False), ("harbor/", False),
])
def test_an_address_of_its_own_ends_with_a_slash(base, valid):
    schema = json.loads((ROOT / "schema/ontology/ontology.schema.json").read_text())
    ontology = {"ontology": {"id": "a", "version": "1.0.0", "base_uri": base}}
    assert jsonschema.Draft202012Validator(schema).is_valid(ontology) is valid
