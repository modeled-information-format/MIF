#!/usr/bin/env python3
"""Regression test: the two optional PROV fields that record the history of a
concept as a record (SPECIFICATION.md §12.3, ADR-013 as amended 2026-12).

- ``provenance.wasRevisionOf`` is a PROV node or a list of them, and expands
  to ``prov:wasRevisionOf``.
- ``provenance.invalidatedAtTime`` is a string, and expands to
  ``prov:invalidatedAtTime`` typed ``xsd:dateTime``.

Run: ``python -m pytest scripts/test_provenance_revision.py -q`` from the repo
root, after ``npm ci``. ``jsonschema`` here does not check formats, so the
form of ``invalidatedAtTime`` as a date-time is tested through ajv, which
runs with formats on, as the schema-validation job does. The same two terms
in the Container Profile's corpus-level ``provenance`` are tested in
``test_container_context_fidelity.py``.
"""
from __future__ import annotations

import json
from pathlib import Path

import sys

import jsonschema
import pytest
from pyld import jsonld

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _ajv_common import ajv_validate_batch  # noqa: E402  (local module, path set above)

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


def test_invalidated_at_time_must_be_a_date_time_with_a_zone() -> None:
    """ajv with formats on, as CI validates every projection."""
    cases = {
        "zoned": "2026-06-01T00:00:00Z",
        "offset": "2026-06-01T02:00:00+02:00",
        "bare-date": "2026-06-01",
        "no-zone": "2026-06-01T00:00:00",
        "words": "last June",
    }
    instances = {
        name: {
            "@context": "https://mif-spec.dev/schema/context.jsonld",
            **BASE,
            "provenance": {"invalidatedAtTime": value},
        }
        for name, value in cases.items()
    }
    results = ajv_validate_batch(
        ROOT / "schema" / "mif.schema.json",
        instances,
        extra_refs=(
            str(ROOT / "schema" / "definitions" / "*.schema.json"),
            ROOT / "schema" / "citation.schema.json",
        ),
    )
    assert results["zoned"] == [] and results["offset"] == []
    for name in ("bare-date", "no-zone", "words"):
        assert results[name] != [], f"{name} ({cases[name]!r}) was accepted"
        assert any("date-time" in line for line in results[name]), results[name]
