#!/usr/bin/env python3
"""OKF conformance validator for MIF 1.x bundles.

Implements the conformance test pinned in ``docs/okf-conformance.md``
(section 3). A *bundle* is a directory tree of ``.md`` concept files. For every
concept the validator enforces:

1. the file has YAML frontmatter containing a ``type`` field;
2. a file with a reserved name (``index.md`` / ``log.md``) is not read as a concept;
3. every frontmatter ``relationships`` entry has a corresponding body markdown
   link in a ``## Relationships`` section, and every such body link maps back to
   a frontmatter entry (Invariant 3, section 5.3 synchronization);
4. broken bundle-relative links are tolerated -- reported as warnings, never
   failures (OKF tolerates broken links);
5. the ``markdown -> json-ld -> markdown`` projection round-trips losslessly
   (delegated to ``mif_convert.roundtrip_file``);
6. derivation edges are temporally consistent -- a ``derived-from`` / ``supersedes``
   / ``cites`` target must not be ``created`` after the concept that derives from
   it. Reported as a warning by default (non-blocking); ``--strict-temporal``
   promotes it to a hard error so a known-clean corpus can enforce it in CI.
7. every namespaced (custom) relationship type used in the bundle is declared
   in ``.mif/config.yaml``'s ``relationship_types`` (SPECIFICATION.md 8.1/8.3),
   once that file declares ``relationship_types`` -- opt-in: a bundle without
   ``.mif/config.yaml``, or whose file has no ``relationship_types`` key (it
   may be there for ``linked_bundles`` alone), keeps the fully-lenient
   behavior of (5)/(6) unchanged. Bare/core types (no
   ``namespace:`` prefix) are never gated by this check.
8. a declared custom type's relationship metadata values conform to that
   type's declared ``properties[]`` (type/enum/range), when present -- e.g. a
   property declared ``range: [0.0, 1.0]`` rejects a metadata value of ``5.0``.
   A declared property absent from a given relationship's metadata is not an
   error (properties are optional-when-present, not required). ``inverse`` and
   ``symmetric`` are declaration-only and not enforced by this validator (they
   describe a cross-relationship graph shape, not a single relationship's own
   values); a relationship whose type declares them is never checked for a
   matching reciprocal edge. The token of a declared ``inverse`` is itself a
   declared type, though (SPECIFICATION.md 8.1.1). An ``enum`` or ``range`` that
   does not fit the property's type is never applied, and gives a warning. So does a
   declaration that states what does not hold (SPECIFICATION.md 8.2): another
   ``symmetric`` or ``inverse`` for a core type, or another ``inverse`` for a symmetric one.
9. ``linked_bundles`` in ``.mif/config.yaml`` (SPECIFICATION.md 5.3.1) has no
   name twice. With ``--resolve-links``, every ``urn:mif:<uuid>`` relationship
   target is resolved by concept ``id``: against the bundle itself, then
   against each linked bundle in the order declared. A target that resolves
   nowhere, a linked bundle that cannot be read, and a UUID that more than one
   linked bundle holds are reported as warnings, never as failures, and so is
   a ``urn:mif:`` target that is neither ``urn:mif:<uuid>`` nor in a reserved
   sub-namespace. Only the declared locations are read, and only when they
   are folders on this machine; a URI location is reported as not read, and
   so is a location that is the bundle itself or a folder that holds it, or
   one that cannot be examined or listed.
10. no two concepts of the bundle have the same ``id``. Reported as a warning:
   a link to that ``id`` leads to only one of them.
11. with ``--ontologies <folder>``, every concept that names an ontology fits it
   (SPECIFICATION.md 4.3): its version, namespace, entity type, attributes and
   relationships. The folder holds the ``*.ontology.yaml`` files of that ontology
   and of all that it extends. An undeclared namespace, attribute or metadata key is a warning,
   and an error with ``--strict-ontologies``. A missing target is always a
   warning. ``test/ontology-check/codes.yaml`` lists the problems. An entity
   (``urn:mif:entity:...``) is found by its record in ``.mif/entities/``, or by a
   concept that describes it. One that several files claim is a warning, and links
   to it are not judged. A concept that names no ontology is not checked, and
   neither is the end of a relationship whose concept has no entity type.
12. each entry of ``provenance.statements`` names an attribute or a relationship that
   the concept has, and none is named twice (SPECIFICATION.md 12.4).
13. ``validFrom`` and ``validUntil`` in the metadata of a relationship are date-times with a
   zone, or null (SPECIFICATION.md 8.5). A relationship that ends before it begins is
   a warning. So is a declared property named ``validFrom`` or ``validUntil``,
   because no tool reads the time from it.

Exit code 0 means every concept in every bundle conforms.

Usage::

    python okf_validate.py <bundle-dir> [bundle-dir ...] [--strict-temporal] [--resolve-links]
    python okf_validate.py <bundle-dir> --ontologies <folder> [--strict-ontologies]
    python okf_validate.py            # defaults to examples/ + profiles/*/examples/
"""

from __future__ import annotations

import difflib
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote

import jsonschema
import yaml  # PyYAML; parse_markdown's safe_load can raise yaml.YAMLError

import _ontology_check  # local modules (same scripts/ directory)
import mif_convert

REPO_ROOT = Path(__file__).resolve().parent.parent

# Relationship types whose target is a *prior* concept the source is built on:
# the target must not be created AFTER the source. (Q-a: derived-from + supersedes
# + cites.) Stored kebab-normalized to match _kebab() output.
DERIVATION_TYPES = {"derived-from", "supersedes", "cites"}

# A body relationship line: "- <kebab-type> [Text](/path/to/target.md)".
# <kebab-type> allows an optional "namespace:" prefix (schema/mif.schema.json's
# Relationship.type pattern), so a custom relationship type's hand-written body
# mirror (e.g. "farm:breeds-with") is recognized -- without this, item (3)'s
# sync check could never match any custom-typed relationship's body link,
# since it would never be extracted here in the first place.
# The text of a link can hold brackets in pairs, as in "[Plan [draft]](/plan.md)".
LINK_TEXT = r"\[(?:[^\]]+|(?:[^\[\]]|\[[^\[\]]*\])+)\]"
# The target of a link can hold parentheses in pairs, as in "[Plan](/plan_(v2).md)".
LINK_TARGET = r"\(((?:[^()]|\([^()]*\))+|[^)]+)\)"
REL_LINE_RE = re.compile(r"^-\s+([a-z0-9][a-z0-9-]*(?::[a-z0-9][a-z0-9-]*)?)\s+" + LINK_TEXT + LINK_TARGET + r"\s*$")
# The start of a fenced code block, which can be in a list item, and its end.
FENCE_START_RE = re.compile(r"^\s*(?:(?:[-*+]|\d+[.)])\s+)*(`{3,}(?=[^`]*$)|~{3,})")
FENCE_END_RE = re.compile(r"^(\s*)(`{3,}|~{3,})\s*$")
# Any markdown link, for broken-link scanning.
MD_LINK_RE = re.compile(LINK_TEXT + LINK_TARGET)


# The form of a property of type date. ISO 8601 also has weeks, such as 2025-W42.
DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


def _kebab(value: str) -> str:
    """Normalize a relationship type token to kebab-case for comparison.

    A leading namespace prefix (``farm:BreedsWith``) must not grow a spurious
    hyphen right after the colon -- ``(?<!:)`` treats ':' as a word boundary
    the same way ``(?<!^)`` already treats the start of the string. An underscore
    stays: ``part_of`` is no core type, and no name that the schema allows.
    """
    value = re.sub(r"(?<!^)(?<!:)(?=[A-Z])", "-", value)
    value = re.sub(r"\s+", "-", value)
    return value.lower()


def _inverse_token(entry: dict) -> str:
    """The `inverse` of a declaration as a type, without a prefix. The schema does not check its
    form, so an underscore or a space counts as a hyphen here."""
    return re.sub("-+", "-", _kebab(entry["inverse"].replace("_", "-")))


def _lines_outside_code(body: str):
    """The lines of the body that are not in a fenced code block. A block without
    an end does not count, so that it cannot hide the rest of the body."""
    lines = body.splitlines()
    i = 0
    while i < len(lines):
        start = FENCE_START_RE.match(lines[i])
        end = start and next(
            (j for j in range(i + 1, len(lines))
             if (m := FENCE_END_RE.match(lines[j])) and m.group(2).startswith(start.group(1))
             # Further to the right it is a part of the example.
             and len(m.group(1)) <= start.start(1) + 3),
            None,
        )
        if not end:
            yield lines[i]
        i = (end or i) + 1


def _relationships_section(body: str) -> list[tuple[str, str]]:
    """Extract (kebab-type, target) pairs from the body ## Relationships section.
    An example in a code block is no relationship."""
    pairs: list[tuple[str, str]] = []
    in_section = False
    for line in _lines_outside_code(body):
        stripped = line.strip()
        # Further to the right, a heading is code.
        if re.match(r" {0,3}# ", line):
            in_section = False
        if re.match(r" {0,3}## ", line):
            in_section = stripped[3:].strip().lower() == "relationships"
            continue
        if in_section:
            match = REL_LINE_RE.match(stripped)
            if match:
                pairs.append((_kebab(match.group(1)), match.group(2)))
    return pairs


def _frontmatter_relationships(frontmatter: dict) -> list[tuple[str, str]]:
    """Extract (kebab-type, target) pairs from frontmatter relationships array."""
    return [(rel_type, target) for _, rel_type, target in _numbered_relationships(frontmatter)]


def _numbered_relationships(frontmatter: dict) -> list[tuple[int, str, str]]:
    """(index, kebab-type, target) of each entry of the relationships array that is a
    mapping. The index is its place in the array."""
    entries: list[tuple[int, str, str]] = []
    relationships = frontmatter.get("relationships")
    for i, rel in enumerate(relationships if isinstance(relationships, list) else []):
        if not isinstance(rel, dict):
            continue
        rel_type = rel.get("type") or rel.get("relationshipType") or ""
        target = rel.get("target", "")
        if isinstance(target, dict):  # tolerate {"@id": ...}/{"path": ...}
            target = target.get("path") or target.get("@id", "")
        entries.append((i, _kebab(str(rel_type)), str(target)))
    return entries


RELATIONSHIP_TYPES_CONFIG_SCHEMA = json.loads(
    (REPO_ROOT / "schema" / "relationship-types-config.schema.json").read_text(encoding="utf-8")
)


def _validate_relationship_types_config_shape(config) -> list[str]:
    """Structural validation of a parsed .mif/config.yaml, delegated to
    schema/relationship-types-config.schema.json itself via jsonschema
    (the same pattern scripts/test_temporal_and_properties.py already uses
    against schema/mif.schema.json) rather than a hand-rolled duplicate of
    the schema's own constraints -- a hand-rolled version drifts silently
    (an earlier version of this function reproduced the 'name'/'namespace'
    patterns and the properties[].type enum by hand, but never enforced
    additionalProperties:false or the properties[].enum/range constraints,
    since nothing forced the two to stay in sync). A FormatChecker is required
    explicitly -- without it (and without the rfc3987 package it depends on
    for "uri") jsonschema's "format" keyword is a silent no-op, so
    namespaces.*'s format:uri constraint would never actually reject a
    malformed IRI."""
    validator = jsonschema.Draft202012Validator(
        RELATIONSHIP_TYPES_CONFIG_SCHEMA, format_checker=jsonschema.FormatChecker()
    )
    errors = []
    for err in validator.iter_errors(config):
        path = "".join(f"[{p!r}]" if isinstance(p, int) else f".{p}" for p in err.absolute_path)
        errors.append(f"config.yaml{path}: {err.message}")
    return errors


def _load_relationship_types_config(bundle: Path) -> tuple[dict | None, list[str]]:
    """Load bundle/.mif/config.yaml if present. Returns (config, errors);
    config is None when no such file exists (today's lenient behavior is
    unchanged for bundles that haven't opted in)."""
    config_path = bundle / ".mif" / "config.yaml"
    try:
        text = config_path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None, []
    except (OSError, UnicodeDecodeError) as exc:
        return None, [f"{config_path}: could not be read: {exc}"]
    try:
        config = yaml.safe_load(text)
    except (yaml.YAMLError, ValueError, RecursionError) as exc:  # ValueError: an impossible date
        return None, [f"{config_path}: invalid YAML: {exc}"]
    if config is None:  # empty, or only comments
        config = {}
    shape_errors = _validate_relationship_types_config_shape(config)
    if shape_errors:
        return None, shape_errors
    return config, []


def _custom_relationship_type_registry(config: dict) -> tuple[dict[str, dict], list[str]]:
    """Map 'namespace:kebab-name' -> declaration, for every namespaced
    (custom) entry in a validated relationship_types config. Returns
    (registry, errors); a repeated namespace+name pair is a config error
    (last-declaration-wins would otherwise silently discard the earlier one
    with no diagnostic)."""
    registry: dict[str, dict] = {}
    errors: list[str] = []
    for entry in config.get("relationship_types", []):
        namespace = entry.get("namespace")
        if not namespace:
            continue
        key = f"{namespace}:{_kebab(entry['name'])}"
        if key in registry:
            errors.append(
                f"config.yaml relationship_types: '{namespace}' + '{entry['name']}' "
                f"is declared more than once (resolves to '{key}')"
            )
        registry[key] = entry
    # The inverse of a type is a type too (SPECIFICATION.md 8.1.1), with the same
    # properties. A declaration of its own comes first.
    inverses: dict[str, dict] = {}
    for entry in registry.values():
        if entry.get("inverse"):
            key = f"{entry['namespace']}:{_inverse_token(entry)}"
            # The inverse of two types: whose properties it has is not known.
            inverses[key] = {**entry, "properties": []} if key in inverses else entry
    return {**inverses, **registry}, errors


def _unused_constraint_warnings(config: dict | None) -> list[str]:
    """An enum or a range on a property of a type that it does not apply to. The
    schema accepts it, and _relationship_metadata_errors() never applies it."""
    warnings = []
    for entry in (config or {}).get("relationship_types", []):
        for prop in entry.get("properties", []):
            for keyword, types in (("enum", ("string",)), ("range", ("integer", "decimal"))):
                if keyword in prop and prop["type"] not in types:
                    warnings.append(
                        f"config.yaml relationship_types: '{keyword}' of the property "
                        f"'{prop['name']}' of '{entry['name']}' is not applied, because it is "
                        f"for the type {' or '.join(types)}, not {prop['type']}"
                    )
    return warnings


def _second_window_warnings(config: dict | None) -> list[str]:
    """A declared property with the name of a key that says when a relationship holds. It is
    written with a prefix, and says nothing about that (SPECIFICATION.md 8.5)."""
    return [
        f"config.yaml relationship_types: '{entry['name']}' declares the property '{prop['name']}'. No tool reads "
        f"when the relationship holds from it, only from the key '{prop['name']}' without a prefix"
        for entry in (config or {}).get("relationship_types", [])
        for prop in entry.get("properties", [])
        if prop["name"] in ("validFrom", "validUntil")
    ]


def _window_findings(frontmatter: dict) -> tuple[list[str], list[str]]:
    """(errors, warnings) about the times in which the relationships hold (SPECIFICATION.md 8.5):
    a value that is no date-time with a zone, and a relationship that ends before it begins."""
    errors, warnings = [], []
    for i, rel in enumerate(frontmatter.get("relationships") or []):
        metadata = rel.get("metadata") if isinstance(rel, dict) else None
        times = {}
        for key in ("validFrom", "validUntil"):
            value = metadata.get(key) if isinstance(metadata, dict) else None
            if value is None:
                continue
            try:
                times[key] = _ontology_check.moment(value) if isinstance(value, str) else None
            except (ValueError, OverflowError):
                times[key] = None
            if times[key] is None:
                errors.append(f"relationships[{i}].metadata.{key}: {value!r} is no date-time with a zone, such as 2026-01-31T00:00:00Z")
        if len(times) == 2 and None not in times.values() and times["validUntil"] <= times["validFrom"]:
            warnings.append(
                f"relationships[{i}].metadata: the relationship holds at no time, because "
                f"validUntil {metadata['validUntil']} is not later than validFrom {metadata['validFrom']}"
            )
    return errors, warnings


def _repeated_type_warnings(config: dict | None) -> list[str]:
    """A type without a namespace that is declared more than once. For one with a namespace,
    _custom_relationship_type_registry() gives an error."""
    kinds = Counter(_kebab(entry["name"]) for entry in (config or {}).get("relationship_types", []) if not entry.get("namespace"))
    return [f"config.yaml relationship_types: '{kind}' is declared more than once" for kind, n in kinds.items() if n > 1]


def _check_property_type(value: object, expected_type: str) -> tuple[bool, str]:
    """True (and empty message) when value's runtime type/format matches a
    RelationshipTypePropertyDeclaration's `type` (schema/
    relationship-types-config.schema.json). ``bool`` is deliberately excluded
    from integer/decimal -- Python's bool is an int subclass, and a
    declaration of `type: integer` should reject a stray `true`/`false`."""
    if expected_type == "string":
        ok = isinstance(value, str)
    elif expected_type == "boolean":
        ok = isinstance(value, bool)
    elif expected_type == "integer":
        ok = isinstance(value, int) and not isinstance(value, bool)
    elif expected_type == "decimal":
        ok = isinstance(value, (int, float)) and not isinstance(value, bool)
    elif expected_type == "date":
        ok = isinstance(value, str) and bool(DATE_RE.fullmatch(value)) and _parse_created(value) is not None
    elif expected_type == "datetime":
        ok = isinstance(value, str) and not _is_date_only(value) and _parse_created(value) is not None
    else:  # unreachable given the schema's own enum on `type`; never crash.
        ok = True
    return (True, "") if ok else (False, f"expected type '{expected_type}', got {value!r}")


def _relationship_metadata_errors(entry: dict, metadata: object) -> list[str]:
    """Check a relationship's metadata values against its declared custom
    type's `properties[]` (type/enum/range) -- SPECIFICATION.md 8.3 presents
    these as real constraints, not just declaration shape. A declared property absent from this relationship's metadata is not
    flagged here -- properties are not required-if-declared, only checked
    when present."""
    if not isinstance(metadata, dict):
        return []
    namespace = entry.get("namespace")
    errors: list[str] = []
    for prop in entry.get("properties", []) or []:
        key = f"{namespace}:{prop.get('name')}"
        if key not in metadata:
            continue
        value = metadata[key]
        expected_type = prop.get("type")
        type_ok, type_msg = _check_property_type(value, expected_type)
        if not type_ok:
            errors.append(f"metadata['{key}']: {type_msg}")
            continue  # enum/range against a wrong-typed value would be noise

        # `enum` only applies to `type: string`, `range` only to `type:
        # integer`/`decimal` (schema's own field descriptions) -- a
        # misdeclared config (e.g. `range` on a `type: string` property) must
        # never reach `lo <= value <= hi` with a non-numeric value and crash.
        enum_values = prop.get("enum")
        if expected_type == "string" and enum_values is not None and value not in enum_values:
            errors.append(
                f"metadata['{key}']: {value!r} is not one of the declared "
                f"enum values {enum_values}"
            )
        range_bounds = prop.get("range")
        if expected_type in ("integer", "decimal") and range_bounds is not None:
            lo, hi = range_bounds
            if not (lo <= value <= hi):
                errors.append(
                    f"metadata['{key}']: {value!r} is outside the declared "
                    f"range [{lo}, {hi}]"
                )
    return errors


# A concept URN: urn:mif:<uuid> (SPECIFICATION.md 6.1). The reserved
# sub-namespaces (urn:mif:entity:..., and so on) never match, since a UUID
# cannot equal a sub-namespace name.
CONCEPT_URN_RE = re.compile(
    r"^urn:mif:([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})$"
)
# A location with a URI scheme ("https://...", "file:..."), as opposed to a
# path. A scheme has at least two characters, so "C:\\bundles" stays a path.
URI_SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]+:")
# The sub-namespaces of urn:mif: that never name a concept (SPECIFICATION.md
# 6.1). A relationship target in one of them is not a link to a concept.
RESERVED_URN_PREFIXES = (
    "urn:mif:entity:",
    "urn:mif:agent:",
    "urn:mif:activity:",
    "urn:mif:conversation:",
    "urn:mif:vector:",
    "urn:mif:bundle:",
)


def _statement_errors(frontmatter: dict) -> list[str]:
    """What `provenance.statements` names that the concept does not have, or names twice
    (SPECIFICATION.md 12.4). The schema checks the form."""
    provenance, entity = frontmatter.get("provenance"), frontmatter.get("entity")
    statements = provenance.get("statements") if isinstance(provenance, dict) else None
    attributes = entity if isinstance(entity, dict) else {}
    relationships = _frontmatter_relationships(frontmatter)
    errors, seen = [], []
    for i, one in enumerate(statements if isinstance(statements, list) else []):
        place = f"provenance.statements[{i}]"
        if not isinstance(one, dict):
            continue
        named: object = one.get("attribute")
        about = f"the attribute {named!r}"
        there = isinstance(named, str) and named in attributes
        if "relationship" in one:
            pairs = _frontmatter_relationships({"relationships": [one["relationship"]]})
            named = pairs[0] if pairs else None
            about = f"the relationship {named!r}"
            there = named in relationships
        if named is None:
            continue
        if not there:
            errors.append(f"{place}: the concept does not have {about}")
        elif named in seen:
            errors.append(f"{place}: {about} is there twice, so its confidence is not clear")
        seen.append(named)
    return errors


def _linked_bundle_errors(config: dict | None) -> list[str]:
    """A name used twice in linked_bundles is a config error. The schema has
    already checked the shape of each entry."""
    errors: list[str] = []
    seen: set[str] = set()
    for entry in (config or {}).get("linked_bundles", []) or []:
        name = entry["name"]
        if name in seen:
            errors.append(f"config.yaml linked_bundles: the name '{name}' is declared more than once")
        seen.add(name)
    return errors


def _same_folder(a: Path, b: Path) -> bool:
    """Whether two resolved paths are one folder. Path text first; then the
    file system's own identifiers, which also recognize another spelling
    (other letter case where the file system ignores case). A folder that
    cannot be examined, or a file system that reports no identifiers (some
    network shares give 0), is no match: the text comparison has then
    already said all that can be known."""
    if a == b:
        return True
    try:
        stat_a, stat_b = os.stat(a), os.stat(b)
    except OSError:
        return False
    if stat_a.st_ino == 0 or stat_b.st_ino == 0:
        return False
    return (stat_a.st_dev, stat_a.st_ino) == (stat_b.st_dev, stat_b.st_ino)


def _is_bundle_or_holds_it(root: Path, bundle: Path) -> bool:
    """True when `root` is the bundle's own folder or one that holds it."""
    resolved_root, resolved = root.resolve(), bundle.resolve()
    return any(_same_folder(resolved_root, folder) for folder in (resolved, *resolved.parents))


def _unlistable_folders(root: Path) -> int:
    """How many folders at or under `root` cannot be listed."""
    failed: list[OSError] = []
    for _ in os.walk(root, onerror=failed.append):
        pass
    return len(failed)


CONFIG_KEYS = ("relationship_types", "namespaces", "linked_bundles")


def _config_key_warnings(config: dict | None) -> list[str]:
    """A top-level key of .mif/config.yaml that is close to one this validator
    reads, and is not it. The config may hold other keys, so an unknown key
    is not an error; one that looks like a misspelling of a known key would
    otherwise be passed over in silence, with its check turned off."""

    def plain(key: str) -> str:
        return "".join(ch for ch in key.lower() if ch.isalnum())

    warnings = []
    known = {plain(key): key for key in CONFIG_KEYS}
    for key in config or {}:
        if not isinstance(key, str) or key in CONFIG_KEYS:
            continue
        close = difflib.get_close_matches(plain(key), list(known), n=1, cutoff=0.85)
        if close:
            warnings.append(
                f".mif/config.yaml: key '{key}' is not read; did you mean "
                f"'{known[close[0]]}'?"
            )
    return warnings


def _concept_ids(bundle: Path, unread: list[Path] | None = None) -> dict[str, Path]:
    """Map each concept's frontmatter id, in lower case, to its file. A file
    that does not parse, or has no id, is left out: reporting it is the job of
    validating that bundle, not of resolving a link into it. A file that
    cannot be read at all is added to `unread`, when the caller gives one."""
    ids: dict[str, Path] = {}
    for md_path in mif_convert.iter_concepts(bundle):
        try:
            text = md_path.read_text(encoding="utf-8")
        except OSError:
            if unread is not None:
                unread.append(md_path)
            continue
        except ValueError:  # not UTF-8 text
            continue
        try:
            frontmatter, _ = mif_convert.parse_markdown(text)
        except (ValueError, yaml.YAMLError):
            continue
        if not isinstance(frontmatter, dict):  # a list or a plain string
            continue
        concept_id = frontmatter.get("id")
        if isinstance(concept_id, str) and concept_id:
            ids.setdefault(concept_id.lower(), md_path)
    return ids


def _linked_bundle_ids(
    bundle: Path, config: dict | None, roots: list[Path] | None = None
) -> tuple[list[tuple[str, dict[str, Path]]], list[str]]:
    """Read each declared linked bundle. Returns ([(name, ids)], warnings), in
    the order declared. A bundle that cannot be read is in the list with no
    ids, so the order of the others does not change. Adds the folder of each one
    that was read to ``roots``."""
    linked: list[tuple[str, dict[str, Path]]] = []
    warnings: list[str] = []
    seen: set[str] = set()
    for entry in (config or {}).get("linked_bundles", []) or []:
        name, location = entry["name"], entry["location"]
        if name in seen:  # reported as an error by _linked_bundle_errors
            continue
        seen.add(name)
        if URI_SCHEME_RE.match(location):
            warnings.append(
                f"linked bundle '{name}': location {location} is a URI, which this "
                f"validator does not read; its concepts are not resolved"
            )
            linked.append((name, {}))
            continue
        # No "~" expansion: the specification defines a path or a URI only.
        root = Path(location)
        if not root.is_absolute():
            root = bundle / root
        # A location that is this bundle, or a folder that holds it ("..",
        # "/"), is not another bundle. Reading it would walk this bundle's
        # surroundings, up to the whole disk.
        # Examining or listing a location can fail (no permission on a parent
        # folder, a name too long for the file system). That is a bundle that
        # cannot be read, reported by name, and never a crash.
        try:
            if not root.is_dir():
                warnings.append(
                    f"linked bundle '{name}': location {location} is not a folder; "
                    f"its concepts are not resolved"
                )
                linked.append((name, {}))
                continue
            if _is_bundle_or_holds_it(root, bundle):
                warnings.append(
                    f"linked bundle '{name}': location {location} is this bundle or a "
                    f"folder that holds it; it is not read"
                )
                linked.append((name, {}))
                continue
            resolved_root = root.resolve()
            unread: list[Path] = []
            ids = _concept_ids(resolved_root, unread)
            not_read = len(unread) + _unlistable_folders(resolved_root)
            if not_read:
                warnings.append(
                    f"linked bundle '{name}': location {location} cannot be read in "
                    f"full ({not_read} file(s) or folder(s) refused); a link to a "
                    f"concept in one of them is reported as unresolved"
                )
        except OSError as exc:
            warnings.append(
                f"linked bundle '{name}': location {location} cannot be read "
                f"({exc.strerror or exc}); its concepts are not resolved"
            )
            linked.append((name, {}))
            continue
        linked.append((name, ids))
        if roots is not None:
            roots.append(resolved_root)
    return linked, warnings


def _urn_target_findings(
    frontmatter: dict,
    rel_name: object,
    own_ids: dict[str, Path],
    linked: list[tuple[str, dict[str, Path]]],
) -> list[str]:
    """Resolve each urn:mif:<uuid> relationship target (SPECIFICATION.md
    5.3.1): this bundle first, then the linked bundles in the order declared."""
    findings: list[str] = []
    for _rel_type, target in _frontmatter_relationships(frontmatter):
        if not target.startswith("urn:mif:") or target.startswith(RESERVED_URN_PREFIXES):
            continue
        match = CONCEPT_URN_RE.match(target)
        if not match:
            findings.append(
                f"{rel_name}: unresolved link -> {target} is not a concept "
                f"identifier (urn:mif:<uuid>) and names no concept"
            )
            continue
        uuid = match.group(1).lower()
        if uuid in own_ids:
            continue
        holders = [name for name, ids in linked if uuid in ids]
        if not holders:
            where = "this bundle or its linked bundles" if linked else "this bundle, which declares no linked bundles"
            findings.append(f"{rel_name}: unresolved link -> {target} names no concept in {where}")
        elif len(holders) > 1:
            findings.append(
                f"{rel_name}: {target} resolves to linked bundle '{holders[0]}', and is "
                f"also held by {', '.join(repr(h) for h in holders[1:])}"
            )
    return findings


def _resolve(target: str, md_path: Path, bundle: Path) -> Path | None:
    """Resolve a bundle-relative or document-relative link target to a path."""
    target = target.split("#", 1)[0]
    if not target or target.startswith(("http://", "https://", "urn:", "mailto:")):
        return None
    # "%20" is a space. A null character is in no path.
    target = unquote(target).replace("\0", "%00")
    if target.startswith("/"):
        return bundle / target.lstrip("/")
    return (md_path.parent / target).resolve()


def _exists(path: Path) -> bool:
    """Whether the file exists. A name that is too long for the file system is the
    name of no file; before Python 3.14, Path.exists() raises an error for it."""
    try:
        return path.exists()
    except (OSError, ValueError):
        return False


def _parse_created(value: object) -> datetime | None:
    """Parse an ISO-8601 ``created`` value to an aware datetime (UTC if naive)."""
    if not isinstance(value, str) or not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _is_date_only(value: object) -> bool:
    """True when a ``created`` value carries no time-of-day (e.g. ``2024-06-01``)."""
    return isinstance(value, str) and "T" not in value and " " not in value.strip()


def _temporal_findings(
    frontmatter: dict, md_path: Path, bundle: Path, rel_name: object
) -> list[str]:
    """Findings where a derivation target is created AFTER the deriving concept.

    A ``derived-from`` / ``supersedes`` / ``cites`` edge asserts the target predates
    the source; a target with a later ``created`` is a logical impossibility the
    schema/round-trip checks cannot see. Targets that don't resolve to an existing
    in-bundle concept, or where either ``created`` is missing/unparseable, are
    skipped (no false positives).
    """
    findings: list[str] = []
    source_raw = frontmatter.get("created")
    source_created = _parse_created(source_raw)
    if source_created is None:
        return findings
    for rel_type, target in _frontmatter_relationships(frontmatter):
        if rel_type not in DERIVATION_TYPES:
            continue
        resolved = _resolve(target, md_path, bundle)
        if resolved is None or resolved.suffix != ".md" or not _exists(resolved):
            continue
        # Stay inside the bundle: a target that escapes (e.g. ``../other.md``)
        # must not cause us to read an arbitrary file outside the bundle tree.
        if not resolved.resolve().is_relative_to(bundle.resolve()):
            continue
        if resolved.resolve() == md_path.resolve():
            continue
        try:
            tgt_fm, _ = mif_convert.parse_markdown(resolved.read_text(encoding="utf-8"))
        except (ValueError, OSError, yaml.YAMLError):
            continue
        target_raw = tgt_fm.get("created")
        target_created = _parse_created(target_raw)
        if target_created is None:
            continue
        # If either side is date-only, a finer-grained other side would otherwise
        # be compared against a manufactured midnight; downgrade both to date
        # granularity so a same-day derivation is not a false positive.
        if _is_date_only(source_raw) or _is_date_only(target_raw):
            if target_created.date() > source_created.date():
                findings.append(
                    f"{rel_name}: temporal inconsistency -> '{rel_type}' target "
                    f"{target} is created {target_raw}, after concept "
                    f"created {source_raw}"
                )
            continue
        if target_created > source_created:
            findings.append(
                f"{rel_name}: temporal inconsistency -> '{rel_type}' target "
                f"{target} is created {target_raw}, after concept "
                f"created {source_raw}"
            )
    return findings


def _read_concept(path: Path) -> dict:
    """The MIF fields of a concept file: its frontmatter, and its body as `content`. None of
    them if the file cannot be read."""
    try:
        frontmatter, body = mif_convert.parse_markdown(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {**frontmatter, "content": body} if body.strip() else frontmatter


def _entity_type_token(name: str) -> str:
    """An entity type in lowercase with hyphens (SPECIFICATION.md 7.1): BoardGame is board-game."""
    return re.sub(r"[\s_]+", "-", re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "-", name)).lower()


def _described_entity(concept: dict) -> str | None:
    """The identifier of the entity that a concept describes (SPECIFICATION.md 7.6). A short
    `entity_id` needs the entity type."""
    entity = concept.get("entity")
    entity = entity if isinstance(entity, dict) else {}
    slug, name = entity.get("entity_id"), entity.get("entity_type")
    if not isinstance(slug, str) or not slug.strip():
        return None
    slug = slug.strip()
    if slug.startswith("urn:") or "://" in slug:  # `tag:001` is a short one
        return slug if slug.startswith("urn:mif:entity:") else None
    return f"urn:mif:entity:{_entity_type_token(name.strip())}:{slug}" if isinstance(name, str) and name.strip() else None


def _entity_records(bundle: Path) -> tuple[dict[str, list[tuple[Path, str]]], list[Path]]:
    """The file and the entity type of each record in .mif/entities/ (SPECIFICATION.md 7.4), by
    the identifier of the entity, and the files that are no record."""
    records: dict[str, list[tuple[Path, str]]] = {}
    unusable = []
    seen: set[Path] = set()  # a symbolic link to a record is no second one
    root = bundle.resolve()
    for path in sorted((bundle / ".mif/entities").rglob("*")):
        if path.suffix not in (".yaml", ".yml") or not path.is_file() or not path.resolve().is_relative_to(root):
            continue
        if path.resolve() in seen:
            continue
        seen.add(path.resolve())
        try:
            record = yaml.safe_load(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, yaml.YAMLError, RecursionError):
            record = None
        slug, name = (record.get("id"), record.get("type")) if isinstance(record, dict) else (None, None)
        if not isinstance(slug, str) or not isinstance(name, str) or not slug.strip() or not name.strip():
            unusable.append(path)
            continue
        kind = _entity_type_token(name.strip())
        records.setdefault(f"urn:mif:entity:{kind}:{slug.strip()}", []).append((path, kind))
    return records, unusable


def ontology_problems(records: Path, ontologies: Path, strict: bool = False) -> list[dict]:
    """Check each concept of a bundle against the ontology that it names (SPECIFICATION.md
    4.3). `ontologies` is the folder of the ontology files. Each problem has the keys of
    test/ontology-check/README.md, with a message and the file of a concept. A value that could
    not be checked is left out; validate_bundle gives a warning for it."""
    return [p for p in _ontology_problems(records, _ontology_check.load(ontologies)[0], strict) if p["code"]]


def _declared_types(config: dict) -> dict[str, dict]:
    """Each type that .mif/config.yaml declares, and its inverse, as a concept writes them
    (SPECIFICATION.md 8.1.1), with the fields that the declaration of the type states. If a type
    is there twice, each field comes from the last one that states it."""
    entries = [_declaration(entry) for entry in config.get("relationship_types", [])]
    declared: dict[str, dict] = {stated["inverse"]: {} for _, stated in entries if "inverse" in stated}
    for kind, stated in entries:
        declared[kind] = {**declared.get(kind, {}), **stated}
    return declared


def _declaration(entry: dict) -> tuple[str, dict]:
    """(type, the `symmetric`, `inverse` and `weight` that are stated) of one entry. An entry
    without a namespace has no prefix."""
    prefix = f"{entry['namespace']}:" if entry.get("namespace") else ""
    stated = {key: entry[key] for key in ("symmetric", "weight") if key in entry}
    if entry.get("inverse"):
        stated["inverse"] = prefix + _inverse_token(entry)
    return prefix + _kebab(entry["name"]), stated


def _declaration_problems(
    config: dict | None, ontologies: _ontology_check.Ontologies, named: set[str]
) -> list[tuple[str, str, str]]:
    """(code, place, message) for each declared type that states what does not hold
    (SPECIFICATION.md 8.2), by itself or with an ontology that a concept names."""
    found = []
    for i, entry in enumerate((config or {}).get("relationship_types", [])):
        kind, stated = _declaration(entry)
        place = f"relationship_types[{i}]"
        found += [("fixed-core-type", f"{place}.{field}", text) for field, text in _ontology_check.fixed_problems(kind, stated)]
        others = [oid for oid in sorted(named) if kind in ontologies.defined(oid, "relationships") and not ontologies.contradicts(oid, kind)]
        by = next((oid for oid in ["", *others] if ontologies.contradicts(oid, kind, stated)), None)
        if by is not None:
            field = "inverse" if "inverse" in stated else "symmetric"
            found.append(("inverse-of-symmetric", f"{place}.{field}", f"'{kind}' is symmetric, so it is its own inverse" + (f", and the ontology '{by}' states the other field" if by else "")))
    return found


def _unchecked_fields(concept: dict) -> list[str]:
    """What a check against the ontology passes over, because its form is wrong."""
    found = []
    entity = concept.get("entity")
    if entity is not None and not isinstance(entity, dict):
        found.append("'entity' is not a mapping, so it was not checked")
    elif entity and not isinstance(entity.get("entity_type"), str) and entity.keys() - {"name", "entity_id"}:
        found.append("'entity' has no usable entity_type, so its attributes were not checked")
    return found


def _ontology_problems(bundle: Path, ontologies: _ontology_check.Ontologies, strict: bool) -> list[dict]:
    """The problems, and the values that were not checked, which have no code."""
    problems: list[dict] = []

    def add(code: str | None, place: str, message: str, **where: object) -> None:
        severity = _ontology_check.severity(code, strict)
        problems.append({"code": code, "place": place, "severity": severity, "message": message, **where})

    # A concept can be a symbolic link: its own path is for its links and the report, and the
    # resolved one is for finding it.
    paths = {path: path.resolve() for path in mif_convert.iter_concepts(bundle)}
    concepts = {resolved: _read_concept(path) for path, resolved in paths.items()}
    if not ontologies.by_id:
        add("no-ontologies", "ontologies", "there is no ontology to check against")
        return problems
    if not paths:
        add("no-records", "records", "there is no concept to check")
        return problems

    config, config_errors = _load_relationship_types_config(bundle)
    declared = None if config_errors else _declared_types(config or {})
    roots = [bundle.resolve()]
    linked = _linked_bundle_ids(bundle, config, roots)[0]
    holders = [_concept_ids(bundle), *(ids for _, ids in linked)]
    for root in roots[1:]:
        concepts.update((path.resolve(), _read_concept(path)) for path in mif_convert.iter_concepts(root) if path.resolve() not in concepts)

    # What claims each entity: its own record, which names no ontology, or a concept of this
    # bundle that describes it. Entities are not looked for in linked bundles.
    entities: dict[str, list[tuple[Path, dict]]] = {
        urn: [(path, {"entity": {"entity_type": kind}}) for path, kind in claims] for urn, claims in _entity_records(bundle)[0].items()
    }
    for resolved, path in {resolved: path for path, resolved in paths.items()}.items():
        urn = _described_entity(concepts[resolved])
        if urn:
            entities.setdefault(urn, []).append((path, concepts[resolved]))
    for urn, claims in sorted(entities.items()):
        if len(claims) > 1:
            files = ", ".join(sorted(str(_shown(path)) for path, _ in claims))
            add("repeated-entity", urn, f"several files claim this entity, so no link to it is judged: {files}")

    def find(target: str, source: Path) -> dict | None:
        """The concept or entity that a target names, {} for a target that cannot be judged,
        or None."""
        if target.startswith("urn:mif:entity:"):
            claims = entities.get(target, [])
            return (claims[0][1] if len(claims) == 1 else {}) if claims else None
        if target.startswith("urn:mif:") and not target.startswith(RESERVED_URN_PREFIXES):
            match = CONCEPT_URN_RE.match(target)
            path = next((ids[match[1].lower()] for ids in holders if match[1].lower() in ids), None) if match else None
            # Without a usable config, nobody can tell what the linked bundles hold.
            return concepts[path.resolve()] if path else ({} if match and config_errors else None)
        path = None if URI_SCHEME_RE.match(target) else _resolve(target, source, bundle)
        if path is None:  # a web address, or another URN
            return {}
        if not _exists(path):
            return None
        path = path.resolve()
        # A file outside the bundle and its linked bundles is not read, and is no target.
        # Without a usable config, nobody can tell what the linked bundles are.
        return concepts.get(path, {} if config_errors or any(path.is_relative_to(root) for root in roots) else None)

    named: set[str] = set()
    for path, resolved in paths.items():
        concept = concepts[resolved]
        oid = _ontology_check.ontology_id(concept)
        if oid is None:
            continue
        named.add(oid)
        for code, place, message in ontologies.concept_problems(
            concept, _numbered_relationships(concept), declared, lambda target: find(target, path)
        ):
            add(code, place, message, record=concept.get("id"), file=path)
    for oid in sorted({one for name in named for one in ontologies.chain(name)}):
        for code, place, message in ontologies.problems(oid):
            add(code, place, message, ontology=oid)
    for code, place, message in _declaration_problems(config, ontologies, named):
        add(code, place, message)
    return problems


def _shown(path: Path) -> object:
    """The path as a report names it: from the repository, if it is in there."""
    try:
        return path.resolve().relative_to(REPO_ROOT)
    except ValueError:
        return path


def validate_bundle(
    bundle: Path,
    strict_temporal: bool = False,
    resolve_links: bool = False,
    ontologies: _ontology_check.Ontologies | None = None,
    strict_ontologies: bool = False,
) -> tuple[list[str], list[str], int]:
    """Validate one bundle. Returns (errors, warnings, concept_count).

    ``strict_temporal`` promotes temporal-inconsistency findings from warnings to
    hard errors (exit 1). Default is WARN so the check never blocks real-world use
    until a corpus is known clean.

    ``resolve_links`` resolves each ``urn:mif:<uuid>`` relationship target
    through the bundle and its declared ``linked_bundles`` (SPECIFICATION.md
    5.3.1), and reports what does not resolve as warnings.

    ``ontologies`` are the loaded ontologies to check the concepts against, and
    ``strict_ontologies`` makes an undeclared namespace or attribute an error.
    """
    errors: list[str] = []
    warnings: list[str] = []
    count = 0

    # (7) opt-in custom relationship type registry (SPECIFICATION.md 8.1/8.3).
    # A bundle with no .mif/config.yaml keeps today's fully-lenient behavior --
    # this only activates once a bundle opts in by declaring relationship_types.
    rel_types_config, config_errors = _load_relationship_types_config(bundle)
    errors.extend(config_errors)
    # The opt-in is declaring relationship_types, not having the file: a
    # bundle may have .mif/config.yaml for another reason, such as
    # linked_bundles, and its namespaced types then stay unchecked as before.
    checks_custom_types = rel_types_config is not None and "relationship_types" in rel_types_config
    if rel_types_config:
        custom_type_registry, registry_errors = _custom_relationship_type_registry(rel_types_config)
        errors.extend(registry_errors)
    else:
        custom_type_registry = {}

    # (9) linked bundles (SPECIFICATION.md 5.3.1).
    errors.extend(_linked_bundle_errors(rel_types_config))
    warnings.extend(_config_key_warnings(rel_types_config))
    warnings.extend(_unused_constraint_warnings(rel_types_config))
    warnings.extend(_second_window_warnings(rel_types_config))
    warnings.extend(_repeated_type_warnings(rel_types_config))
    if ontologies is None:  # else (11) reports them
        found = _declaration_problems(rel_types_config, _ontology_check.Ontologies({}), set())
        warnings.extend(f"config.yaml: {place}: {message}" for _, place, message in found)
    if rel_types_config and rel_types_config.get("namespaces") and "uri" not in jsonschema.FormatChecker().checkers:
        warnings.append(
            "config.yaml: the addresses in 'namespaces' were not checked, because the "
            "Python package rfc3987 is missing (pip install rfc3987)"
        )
    own_ids: dict[str, Path] = {}
    linked: list[tuple[str, dict[str, Path]]] = []
    if ontologies is not None:
        warnings.extend(f"{_shown(path)}: not used, because the record of an entity is YAML with an id and a type, both text" for path in _entity_records(bundle)[1])
    if resolve_links or ontologies is not None:
        own_ids = _concept_ids(bundle)
        linked, linked_warnings = _linked_bundle_ids(bundle, rel_types_config)
        warnings.extend(linked_warnings)

    first_with_id: dict[str, object] = {}
    names_ontology = False
    undeclared: set[str] = set()  # what (7) reports, in the words of (11)
    for md_path in mif_convert.iter_concepts(bundle):
        count += 1
        rel_name = _shown(md_path)
        try:
            frontmatter, body = mif_convert.parse_markdown(md_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            errors.append(f"{rel_name}: {exc}")
            continue

        if ontologies is not None:
            if _ontology_check.ontology_id(frontmatter) is not None:
                names_ontology = True
                warnings.extend(f"{rel_name}: {w}" for w in _unchecked_fields(frontmatter))
            elif "ontology" in frontmatter:
                warnings.append(f"{rel_name}: 'ontology' has no usable id, so the concept was not checked against one")

        # (1) frontmatter must carry a type field.
        if not frontmatter.get("type"):
            errors.append(f"{rel_name}: missing required frontmatter 'type'")

        # (10) one id, one concept -> warnings only.
        concept_id = frontmatter.get("id")
        if isinstance(concept_id, str) and concept_id:
            first = first_with_id.setdefault(concept_id.lower(), rel_name)
            if first != rel_name:
                warnings.append(
                    f"{rel_name}: the id {concept_id} is also the id of {first}; a link to "
                    f"this id leads to only one of them"
                )

        relationships = frontmatter.get("relationships")
        if relationships is not None and not isinstance(relationships, list):
            errors.append(f"{rel_name}: 'relationships' must be a list, not {type(relationships).__name__}")
            frontmatter = {**frontmatter, "relationships": []}
        for i, rel in enumerate(frontmatter.get("relationships") or []):
            if not isinstance(rel, dict):
                errors.append(f"{rel_name}: relationships[{i}] must have a type and a target, not {rel!r}")

        # (3) relationship <-> body-link synchronization.
        fm_rels = sorted(_frontmatter_relationships(frontmatter))
        body_rels = sorted(_relationships_section(body))
        if fm_rels != body_rels:
            missing_body = [r for r in fm_rels if r not in body_rels]
            missing_fm = [r for r in body_rels if r not in fm_rels]
            detail = []
            if missing_body:
                detail.append(f"no body link for {missing_body}")
            if missing_fm:
                detail.append(f"no frontmatter entry for {missing_fm}")
            in_fm, in_body = Counter(fm_rels), Counter(body_rels)
            for rel in sorted(in_fm.keys() & in_body.keys()):
                if in_fm[rel] != in_body[rel]:
                    detail.append(f"{rel} is {in_fm[rel]} time(s) in the frontmatter and {in_body[rel]} in the body")
            errors.append(f"{rel_name}: relationships out of sync ({'; '.join(detail)})")

        # (7) every namespaced (custom) relationship type must be declared in
        # .mif/config.yaml, once that file has relationship_types. Bare/core types (no ":")
        # are unaffected -- always allowed, matching today's behavior.
        # (8) once a type IS declared, its relationship's metadata values are
        # checked against that type's declared properties[] (type/enum/range).
        if checks_custom_types:
            for rel in frontmatter.get("relationships", []) or []:
                if not isinstance(rel, dict):
                    continue
                rel_type = _kebab(str(rel.get("type") or rel.get("relationshipType") or ""))
                if ":" not in rel_type:
                    continue
                entry = custom_type_registry.get(rel_type)
                if entry is None:
                    undeclared.add(f"{rel_name}: nothing declares the relationship type '{rel_type}'")
                    errors.append(
                        f"{rel_name}: relationship type '{rel_type}' is not declared in "
                        f".mif/config.yaml's relationship_types (bundle has opted in to "
                        f"custom-type validation by declaring relationship_types there)"
                    )
                    continue
                for prop_err in _relationship_metadata_errors(entry, rel.get("metadata")):
                    errors.append(f"{rel_name}: relationship '{rel_type}' {prop_err}")

        # (12) each confidence is about a statement that the concept makes.
        errors.extend(f"{rel_name}: {e}" for e in _statement_errors(frontmatter))

        # (4) broken links -> warnings only.
        for match in MD_LINK_RE.finditer("\n".join(_lines_outside_code(body))):
            resolved = _resolve(match.group(1), md_path, bundle)
            if resolved is not None and resolved.suffix == ".md" and not _exists(resolved):
                warnings.append(f"{rel_name}: broken link -> {match.group(1)}")

        # (5) lossless round-trip.
        rt_err = mif_convert.roundtrip_file(md_path)
        if rt_err:
            errors.append(f"{rel_name}: {rt_err}")

        # (6) temporal consistency of derivation edges (WARN unless --strict-temporal).
        temporal = _temporal_findings(frontmatter, md_path, bundle, rel_name)
        (errors if strict_temporal else warnings).extend(temporal)

        # (13) the time in which a relationship holds.
        wrong_times, no_time = _window_findings(frontmatter)
        errors.extend(f"{rel_name}: {e}" for e in wrong_times)
        warnings.extend(f"{rel_name}: {w}" for w in no_time)

        # (9) links to another bundle -> warnings only.
        if resolve_links:
            warnings.extend(_urn_target_findings(frontmatter, rel_name, own_ids, linked))

    # (11) the ontology of each concept (SPECIFICATION.md 4.3).
    if ontologies is not None:
        if count and not names_ontology:
            warnings.append(f"{_shown(bundle)}: no concept names an ontology, so none was checked against one")
        for problem in _ontology_problems(bundle, ontologies, strict_ontologies):
            if problem["code"] == "no-records":
                continue  # main() reports it, with the name of the bundle
            if "file" in problem:
                where = f"{_shown(problem['file'])}: "
            else:
                where = f"ontology {problem['ontology']}: " if "ontology" in problem else ""
                if problem["place"].startswith("relationship_types["):
                    where = "config.yaml: "
            if any(f"{w} ".startswith(f"{where}{problem['message']} ") for w in warnings):
                continue  # (4) or (9) reports the same missing target
            if f"{where}{problem['message']}" in undeclared:
                continue  # (7) reports the same type
            line = f"{where}{problem['place']}: {problem['message']}" + (f" [{problem['code']}]" if problem["code"] else "")
            (errors if problem["severity"] == "error" else warnings).append(line)

    # (2) reserved-filename misuse is structural; rglob to catch any.
    for reserved in mif_convert.RESERVED_FILENAMES:
        for hit in bundle.rglob(reserved):
            # Reserved files are allowed to EXIST (index/log); they just must not
            # be treated as concepts. Presence alone is fine; nothing to flag.
            _ = hit

    return errors, warnings, count


def default_bundles() -> list[Path]:
    bundles = []
    examples = REPO_ROOT / "examples"
    if examples.exists():
        bundles.append(examples)
    for profile_examples in sorted((REPO_ROOT / "profiles").glob("*/examples")):
        bundles.append(profile_examples)
    return bundles


def main() -> None:
    mif_convert.use_utf8_output()
    args = sys.argv[1:]
    strict_temporal = False
    resolve_links = False
    strict_ontologies = False
    folder: str | None = None
    positional: list[str] = []
    rest = iter(args)
    for arg in rest:
        if arg in ("--strict-temporal", "--temporal-strict"):
            strict_temporal = True
        elif arg == "--resolve-links":
            resolve_links = True
        elif arg == "--strict-ontologies":
            strict_ontologies = True
        elif arg == "--ontologies" or arg.startswith("--ontologies="):
            folder = arg.partition("=")[2] if "=" in arg else next(rest, "")
            if not Path(folder or "-").is_dir():
                print(f"--ontologies needs a folder, and '{folder}' is not one.", file=sys.stderr)
                sys.exit(1)
        else:
            positional.append(arg)
    bundles = [Path(a) for a in positional] if positional else default_bundles()
    if not bundles:
        print("No bundles found to validate.", file=sys.stderr)
        sys.exit(1)

    if strict_ontologies and folder is None:
        print("--strict-ontologies needs --ontologies <folder>.", file=sys.stderr)
        sys.exit(1)

    all_errors: list[str] = []
    all_warnings: list[str] = []
    ontologies = None
    if folder is not None:
        ontologies, ontology_errors, ontology_warnings = _ontology_check.load(Path(folder))
        all_errors.extend(ontology_errors)
        all_warnings.extend(ontology_warnings)
    total = 0
    for bundle in bundles:
        bundle = bundle.resolve()
        if not bundle.exists():
            all_errors.append(f"{bundle}: bundle directory not found")
            continue
        errors, warnings, count = validate_bundle(
            bundle,
            strict_temporal=strict_temporal,
            resolve_links=resolve_links,
            ontologies=ontologies,
            strict_ontologies=strict_ontologies,
        )
        if not count:
            all_errors.append(f"{bundle}: no concept was found, so nothing was checked")
        total += count
        all_errors.extend(errors)
        all_warnings.extend(warnings)
        try:
            label = bundle.relative_to(REPO_ROOT)
        except ValueError:
            label = bundle
        print(f"  {label}: {count} concept(s)")

    # Two bundles can use one ontology, and it has its problems once.
    about_ontologies = ("ontology ", "ontologies: ")
    all_errors, all_warnings = (
        [e for i, e in enumerate(found) if not (e.startswith(about_ontologies) and e in found[:i])]
        for found in (all_errors, all_warnings)
    )
    for warning in all_warnings:
        print(f"WARN  {warning}")

    print(f"\nOKF conformance: checked {total} concept(s) in {len(bundles)} bundle(s)")
    if all_errors:
        print(f"FAILED with {len(all_errors)} error(s):")
        for error in all_errors:
            print(f"  ERROR {error}")
        sys.exit(1)
    print("OKF conformance: PASS (all concepts conform)")
    sys.exit(0)


if __name__ == "__main__":
    main()
