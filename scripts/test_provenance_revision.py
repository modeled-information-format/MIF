#!/usr/bin/env python3
"""Regression test: the two optional PROV fields that record the history of a
concept as a record (SPECIFICATION.md §12.3, ADR-013 as amended 2026-12).

- ``provenance.wasRevisionOf`` is a PROV node or a list of them, and expands
  to ``prov:wasRevisionOf``.
- ``provenance.invalidatedAtTime`` is a string, and expands to
  ``prov:invalidatedAtTime`` typed ``xsd:dateTime``.

Run: ``python -m pytest scripts/test_provenance_revision.py -q`` from the repo
root. The form of ``invalidatedAtTime`` as a date-time is checked by ajv in
the schema-validation job, which runs with formats on; ``jsonschema`` here
does not check formats.
"""
from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest
from pyld import jsonld

ROOT = Path(__file__).resolve().parent.parent
MIF_SCHEMA = json.loads((ROOT / "schema" / "mif.schema.json").read_text())
CONTEXT = json.loads((ROOT / "schema" / "context.jsonld").read_text())["@context"]
PROV = "http://www.w3.org/ns/prov#"
OLD = "urn:mif:3c1d2e4f-5a6b-4c7d-8e9f-0a1b2c3d4e5f"
OLDER = "urn:mif:0b5f1c0e-7a43-4c1e-9b1d-2f6f0a4a8e11"

BASE = {
    "@type": "Concept",
    "@id": "urn:mif:550e8400-e29b-41d4-a716-446655440000",
    "conceptType": "semantic",
    "content": "User prefers dark mode.",
    "created": "2026-01-15T10:30:00Z",
}


def _errors(provenance: dict) -> list[str]:
    doc = {"@context": "https://mif-spec.dev/schema/context.jsonld", **BASE, "provenance": provenance}
    return [e.message for e in jsonschema.Draft202012Validator(MIF_SCHEMA).iter_errors(doc)]


@pytest.mark.parametrize(
    "provenance",
    [
        {"wasRevisionOf": OLD},
        {"wasRevisionOf": {"@id": OLD}},
        {"wasRevisionOf": [{"@id": OLD}, OLDER]},
        {"invalidatedAtTime": "2026-06-01T00:00:00Z"},
        {"wasRevisionOf": {"@id": OLD}, "invalidatedAtTime": "2026-06-01T00:00:00Z"},
    ],
)
def test_valid_forms(provenance: dict) -> None:
    assert _errors(provenance) == []


@pytest.mark.parametrize(
    "provenance",
    [
        {"wasRevisionOf": 7},
        {"wasRevisionOf": {"name": "a node with no identifier"}},
        {"wasRevisionOf": [7]},
        {"invalidatedAtTime": 20260601},
        {"invalidatedAtTime": None},
    ],
)
def test_invalid_forms(provenance: dict) -> None:
    assert _errors(provenance) != []


def _expanded_provenance(provenance: dict) -> dict:
    doc = {"@context": CONTEXT, **BASE, "provenance": provenance}
    expanded = jsonld.expand(doc)
    (node,) = next(v for k, v in expanded[0].items() if k.endswith("provenance"))
    return node


def test_terms_expand_to_prov() -> None:
    node = _expanded_provenance(
        {"wasRevisionOf": {"@id": OLD}, "invalidatedAtTime": "2026-06-01T00:00:00Z"}
    )
    assert node[PROV + "wasRevisionOf"] == [{"@id": OLD}]
    assert node[PROV + "invalidatedAtTime"] == [
        {"@value": "2026-06-01T00:00:00Z", "@type": "http://www.w3.org/2001/XMLSchema#dateTime"}
    ]


def test_a_plain_string_revision_is_an_identifier() -> None:
    node = _expanded_provenance({"wasRevisionOf": OLD})
    assert node[PROV + "wasRevisionOf"] == [{"@id": OLD}]


def test_the_terms_survive_compaction() -> None:
    provenance = {"wasRevisionOf": [OLD, OLDER], "invalidatedAtTime": "2026-06-01T00:00:00Z"}
    doc = {"@context": CONTEXT, **BASE, "provenance": provenance}
    compacted = jsonld.compact(jsonld.expand(doc), CONTEXT)
    assert compacted["provenance"] == provenance
