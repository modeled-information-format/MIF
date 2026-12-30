#!/usr/bin/env python3
"""The cases in test/ontology-rdf/: does an ontology and its records reach RDF whole?
test/ontology-rdf/README.md describes the format.

A case that does not pass yet is on the pending list. A pending case that passes is a
failure, so that the list shrinks with the work."""
import json
import sys
from pathlib import Path

import pytest
from pyld import jsonld

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import mif_convert  # noqa: E402  (local modules, path set above)
import test_ontology_check_cases as check_cases  # noqa: E402
import yaml2jsonld  # noqa: E402
from _ontology_context import Contexts  # noqa: E402
from _ontology_files import read  # noqa: E402

SUITE = ROOT / "test" / "ontology-rdf"
BASE = "https://example.org/"
PREFIXES = {
    "mif": "https://mif-spec.dev/ns/",
    "schema": "https://schema.org/",
    "dc": "http://purl.org/dc/terms/",
    "skos": "http://www.w3.org/2004/02/skos/core#",
}
RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
NAMES = check_cases.names(SUITE)


def full(address: str) -> str:
    prefix, colon, rest = address.partition(":")
    return PREFIXES[prefix] + rest if colon and prefix in PREFIXES else address


class Graph:
    """The statements of several JSON-LD documents, and a search for a pattern in them."""

    def __init__(self) -> None:
        self.values: dict[str, dict[str, list[dict]]] = {}

    def add(self, document: dict, contexts: dict[str, dict], name: str) -> None:
        """`contexts` are the files behind the addresses that a document can name."""

        def loader(url: str, _options: dict) -> dict:
            return {"contextUrl": None, "documentUrl": url, "document": contexts[url]}

        dataset = jsonld.to_rdf(document, {"base": BASE + name, "documentLoader": loader})
        assert list(dataset) == ["@default"]
        for triple in dataset["@default"]:
            subject, value = triple["subject"]["value"], dict(triple["object"])
            if subject.startswith("_:"):  # two documents can use one label for two nodes
                subject = f"{name}{subject}"
            if value["type"] == "blank node":
                value["value"] = f"{name}{value['value']}"
            self.values.setdefault(subject, {}).setdefault(triple["predicate"]["value"], []).append(value)

    def holds(self, node: str, properties: dict) -> bool:
        """Whether the node has every one of the properties."""
        found = self.values.get(node, {})
        return all(
            any(self.fits(value, pattern) for value in found.get(full(name), []))
            for name, patterns in properties.items()
            for pattern in (patterns if isinstance(patterns, list) else [patterns])
        )

    def fits(self, value: dict, pattern: object) -> bool:
        text, literal = value["value"], value["type"] == "literal"
        if isinstance(pattern, dict):
            (kind, wanted), = pattern.items()
            if kind == "id":
                return value["type"] == "IRI" and text == full(wanted)
            if kind == "has":
                return not literal and self.holds(text, wanted)
            if kind == "json":
                return literal and value["datatype"] == RDF + "JSON" and json.loads(text) == wanted
            assert kind == "list", kind
            items = self.items(text) if not literal else None
            return items is not None and len(items) == len(wanted) and all(map(self.fits, items, wanted))
        if not literal or value["datatype"] == RDF + "JSON":
            return False
        if isinstance(pattern, bool):
            return text == str(pattern).lower()
        if isinstance(pattern, (int, float)):
            return value["datatype"].endswith(("#integer", "#double")) and float(text) == pattern
        return text == pattern

    def items(self, node: str) -> list[dict] | None:
        """The values of an RDF list, or None if the node is none."""
        found = []
        while node != RDF + "nil":
            entry = self.values.get(node, {})
            if RDF + "first" not in entry:
                return None
            found.append(entry[RDF + "first"][0])
            node = entry[RDF + "rest"][0]["value"]
        return found


def contexts(made: Contexts) -> dict[str, dict]:
    """What a program finds at the addresses that a record names."""
    return {**{made.url(oid): made.context(oid) for oid in made.by_id}, mif_convert.CONTEXT_URL: json.loads((ROOT / "schema/context.jsonld").read_text(encoding="utf-8"))}


def result(case: Path) -> tuple[Graph, list[dict]]:
    """The RDF of a case, and the keys that the tools name as lost."""
    graph, lost = Graph(), []
    files = {path.name: read(path) for path in sorted((case / "ontologies").glob("*.ontology.yaml"))}
    by_id = {ontology["ontology"]["id"]: ontology for ontology in files.values()}
    for name, ontology in files.items():
        graph.add(json.loads(json.dumps(yaml2jsonld.yaml_to_jsonld(ontology, by_id))), {}, name)
        lost += [
            {"ontology": ontology["ontology"]["id"], "key": ".".join(filter(None, place))}
            for place in yaml2jsonld.lost_keys(ontology)
        ]
    made = Contexts(by_id)
    for path in sorted((case / "records").glob("*.md")):
        frontmatter, body = mif_convert.parse_markdown(path.read_text(encoding="utf-8"))
        url, places = made.for_concept(frontmatter)
        lost += [{"record": frontmatter["id"], "key": place} for place, _ in places]
        graph.add(mif_convert.md_to_jsonld(frontmatter, body, None, url), contexts(made), path.name)
    return graph, lost


def faults(case: Path) -> list[str]:
    """What the RDF of a case lacks, or has too much."""
    expected = read(case / "expected.yaml")
    graph, lost = result(case)
    found = [
        f"the RDF does not hold {node} {name} {pattern}"
        for node, properties in expected.get("graph", {}).items()
        for name, patterns in properties.items()
        for pattern in (patterns if isinstance(patterns, list) else [patterns])
        if not graph.holds(full(node), {name: pattern})
    ]
    found += [f"the RDF holds {node} {properties}" for node, properties in expected.get("absent", {}).items() if graph.holds(full(node), properties)]
    wanted = expected.get("lost", [])
    found += [f"not named as lost: {one}" for one in wanted if one not in lost]
    return found + [f"named as lost: {one}" for one in lost if one not in wanted]


@pytest.mark.parametrize("name", NAMES)
def test_case_is_sound(name):
    case, ids = SUITE / "cases" / name, set()
    expected = read(case / "expected.yaml")
    assert expected["description"] and expected.keys() <= {"description", "graph", "absent", "lost"}
    assert expected.get("graph") or expected.get("lost")
    assert check_cases._ontology_faults(case / "ontologies", ids, set()) == []
    assert check_cases._record_faults(case / "records", set()) == []


def test_every_case_passes_but_the_pending_ones():
    assert NAMES
    pending = read(SUITE / "pending.yaml") or []
    assert set(pending) <= set(NAMES)
    found = {name: faults(SUITE / "cases" / name) for name in NAMES}
    assert {name: f for name, f in found.items() if f and name not in pending} == {}
    assert [name for name in pending if not found[name]] == [], "these pass now: take them off the pending list"


@pytest.mark.parametrize("pattern, there", [
    ({"dc:title": "Harbor Note"}, True),
    ({"dc:title": "Harbour Note"}, False),
    ({"dc:title": ["Harbor Note", "Another"]}, False),
    ({"dc:title": {"id": "Harbor Note"}}, False),
    ({"mif:gone": "Harbor Note"}, False),
])
def test_a_wrong_statement_is_noticed(pattern, there):
    graph = result(SUITE / "cases" / "record-without-ontology")[0]
    assert graph.holds("urn:mif:00000000-0000-4000-8000-000000000001", pattern) is there
