#!/usr/bin/env python3
"""Regression test: an ontology reference's `version` is a semantic version or
the literal `latest` (SPECIFICATION.md §4.3, ADR-022), and an ontology
definition's own `version` is always a semantic version.

Run: ``python -m pytest scripts/test_ontology_reference_version.py -q`` from
the repo root.
"""
from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parent.parent
MIF_SCHEMA = json.loads((ROOT / "schema" / "mif.schema.json").read_text())
ONTOLOGY_SCHEMA = json.loads((ROOT / "schema" / "ontology" / "ontology.schema.json").read_text())

BASE = {
    "@context": "https://mif-spec.dev/schema/context.jsonld",
    "@type": "Concept",
    "@id": "urn:mif:550e8400-e29b-41d4-a716-446655440000",
    "conceptType": "semantic",
    "content": "User prefers dark mode.",
    "created": "2026-01-15T10:30:00Z",
}


def _errors(reference: dict) -> list[str]:
    validator = jsonschema.Draft202012Validator(MIF_SCHEMA)
    return [e.message for e in validator.iter_errors({**BASE, "ontology": reference})]


def test_base_concept_is_valid():
    validator = jsonschema.Draft202012Validator(MIF_SCHEMA)
    assert [e.message for e in validator.iter_errors(BASE)] == []


@pytest.mark.parametrize("version", ["latest", "1.0.0", "0.1.0", "2.10.3-rc.1", "1.0.0+build.5"])
def test_reference_version_is_valid(version):
    assert _errors({"id": "mif-base", "version": version}) == []


def test_reference_without_version_is_valid():
    assert _errors({"id": "mif-base"}) == []


@pytest.mark.parametrize("version", [
    "Latest",
    "LATEST",
    "latest ",
    " latest",
    "latest-1",
    "newest",
    "current",
    "*",
    "",
    "1",
    "1.0",
    "v1.0.0",
])
def test_other_reference_version_is_rejected(version):
    assert _errors({"id": "mif-base", "version": version}), f"{version!r} should not validate"


def test_definition_version_latest_is_rejected():
    validator = jsonschema.Draft202012Validator(ONTOLOGY_SCHEMA)
    definition = {"ontology": {"id": "mif-base", "version": "latest"}}
    assert any("latest" in e.message for e in validator.iter_errors(definition))


def test_definition_version_semver_is_accepted():
    validator = jsonschema.Draft202012Validator(ONTOLOGY_SCHEMA)
    definition = {"ontology": {"id": "mif-base", "version": "1.0.0"}}
    assert not any("version" in list(e.absolute_path) for e in validator.iter_errors(definition))
