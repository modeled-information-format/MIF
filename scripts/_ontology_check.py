"""What the ontology of a concept allows (SPECIFICATION.md 4.3 and 10.8.6 to 10.8.8).

`load` reads a folder of ontologies. `Ontologies` resolves a chain of `extends`, and gives
the problems of an ontology and of a concept. okf_validate.py finds the concepts and the
targets of their relationships. test/ontology-check/codes.yaml says what each code means."""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from functools import cache
from pathlib import Path
from typing import Callable, Iterator

import jsonschema
import yaml
from jsonschema_specifications import REGISTRY

from _ontology_addresses import CORE_RELATIONSHIPS
from _ontology_files import ontology_files, read

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = json.loads((ROOT / "schema/ontology/ontology.schema.json").read_text(encoding="utf-8"))
Validator = jsonschema.Draft202012Validator
FORMATS = jsonschema.FormatChecker()
NO_FORMATS = jsonschema.FormatChecker(formats=())  # a pattern can be right, and not for Python
# What this check uses of the schema of an entity type, and what limits no value.
USED_KEYWORDS = frozenset({"properties", "required", "type", "title", "description", "examples", "default", "deprecated", "readOnly", "writeOnly", "definitions", "$defs", "$schema", "$id", "$anchor", "$dynamicAnchor", "$comment"})
DATE_TIME = re.compile(r"(\d{4}-\d\d-\d\d[Tt](?:[01]\d|2[0-3]):\d\d:)(\d\d)((?:\.\d+)?(?:[Zz]|[+-](?:[01]\d|2[0-3]):[0-5]\d))", re.ASCII)


@FORMATS.checks("date-time", raises=(ValueError, OverflowError))
def _is_date_time(value: object) -> bool:
    """RFC 3339. jsonschema leaves this format out without the package rfc3339-validator."""
    return not isinstance(value, str) or moment(value) is not None


def moment(text: str) -> datetime | None:
    """The time that an RFC 3339 text names, or None if it names none. It can raise a ValueError
    or an OverflowError instead."""
    match = DATE_TIME.fullmatch(text)
    if not match:
        return None
    if match[2] != "60":
        return datetime.fromisoformat(text.upper())
    # A leap second is the last one of a month in UTC. Python has none, so it becomes the next one.
    after = datetime.fromisoformat(f"{match[1]}59{match[3]}".upper()).astimezone(timezone.utc) + timedelta(seconds=1)
    return after if (after.day, after.hour, after.minute) == (1, 0, 0) else None


@FORMATS.checks("time", raises=(ValueError, OverflowError))
def _is_time(value: object) -> bool:
    """RFC 3339. jsonschema has an older form of this format, without a time zone."""
    # Two days, because a leap second can be on either side of midnight in another zone.
    return not isinstance(value, str) or _is_date_time(f"1999-12-31T{value}") or _is_date_time(f"2000-01-01T{value}")


# The words that alone say no relationship (SPECIFICATION.md 10.8.8).
SMALL_WORDS = frozenset("a an the am are be been being is was were did do does doing done had has have having".split())
RELATIONSHIP_NAME = re.compile("([a-z0-9][a-z0-9-]*:)?[a-z0-9][a-z0-9-]*")
# The inverse of each core type (SPECIFICATION.md 8.2). A symmetric one is its own.
CORE_INVERSES = {
    "relates-to": "relates-to", "derived-from": "derives", "supersedes": "superseded-by",
    "conflicts-with": "conflicts-with", "part-of": "contains", "implements": "implemented-by",
    "uses": "used-by", "created": "created-by", "mentioned-in": "mentions",
}
BASE_ROOTS = ("semantic", "episodic", "procedural")
ENTITY_KEYS = frozenset({"name", "entity_type", "entity_id"})  # SPECIFICATION.md 7.6
UNKNOWN = frozenset({"unknown-type", "undeclared-attribute", "undeclared-metadata", "undeclared-namespace", "undeclared-relationship"})
WARNINGS = frozenset({"undeclared-attribute", "undeclared-metadata", "undeclared-namespace"})  # errors in strict mode
ALWAYS_WARNINGS = frozenset({None, "missing-target", "repeated-entity", "unusable-phrase", "unusable-name", "fixed-core-type", "inverse-of-symmetric", "unknown-in-strategy", "repeated-in-strategy"})


def severity(code: str | None, strict: bool) -> str:
    """A missing target stays a warning in strict mode (SPECIFICATION.md 5.3.1), and so do an
    entity that is claimed twice, a statement about a relationship that is not used, and a value
    that was not checked, which has no code."""
    return "warning" if code in ALWAYS_WARNINGS or (code in WARNINGS and not strict) else "error"


def fixed_problems(kind: str, entry: dict) -> Iterator[tuple[str, str]]:
    """(field, message) for each field in which a declaration of a core type differs from the
    table in SPECIFICATION.md 8.2. An `inverse` in the entry is a token."""
    inverse = CORE_INVERSES.get(kind)
    for field, fixed in (("symmetric", inverse == kind), ("inverse", inverse)) if inverse else ():
        if entry.get(field, fixed) != fixed:
            yield field, f"'{kind}' is a core type, so this is always {json.dumps(fixed)}"


def _value_problem(definition: tuple[dict, dict], value: object) -> tuple[str | None, str] | None:
    """(code, message) if the definition of an attribute does not allow a value. The code is
    None if jsonschema cannot tell, for example because of a pattern that only JavaScript has.
    A definition comes with the schema that it is in, which a $ref can lead to. Nothing is
    fetched: the registry has only the schemas of JSON Schema itself."""
    schema, attribute = definition
    try:
        validator = Validator(schema, registry=REGISTRY, format_checker=FORMATS)
        error = next(validator.descend(value, attribute), None)
    except Exception as exc:  # jsonschema raises many kinds for a definition or a value that it cannot use
        reason = f"{type(exc).__name__}: {exc}".split("\n")[0][:200]  # the text can hold a whole schema
        return None, f"this value was not checked, because the check against its definition failed ({reason})"
    return ("wrong-value", error.message) if error else None


def _schemas(data: dict) -> list[tuple[str, dict]]:
    """(place, JSON Schema) of each entity type, each field of a trait, and each metadata key
    of a relationship."""
    return [
        *((f"entity_types.{t['name']}", t.get("schema") or {}) for t in data.get("entity_types") or []),
        *((f"traits.{n}.{k}", s) for n, t in (data.get("traits") or {}).items() for k, s in (t.get("fields") or {}).items()),
        *((f"relationships.{n}.metadata.{k}", s) for n, r in (data.get("relationships") or {}).items() for k, s in (r.get("metadata") or {}).items()),
    ]


def _content_errors(data: dict) -> list[str]:
    """What makes an ontology unusable for a check, although its form is right."""
    if "ontology" not in data:  # the schema does not ask for it
        return ["there is no 'ontology' block"]
    errors = []
    names = [t["name"] for t in data.get("entity_types") or []]
    errors += [f"the entity type '{n}' is there twice" for n in sorted({n for n in names if names.count(n) > 1})]
    for place, schema in _schemas(data):
        try:
            Validator.check_schema(schema, format_checker=NO_FORMATS)
        except jsonschema.SchemaError as exc:
            errors.append(f"{place} is not a valid JSON Schema: {exc.json_path}: {exc.message}")
    return errors


def load(folder: Path) -> tuple[Ontologies, list[str], list[str]]:
    """The ontologies of the *.ontology.yaml files in a folder, and the errors and warnings
    about the files. A file that cannot be used is left out."""
    found: dict[str, dict] = {}
    files: dict[str, Path] = {}
    errors = []
    for path in ontology_files([folder]):
        try:
            data = read(path)
            problems = [e.message for e in Validator(SCHEMA).iter_errors(data)] or _content_errors(data)
        except (OSError, ValueError, RecursionError, yaml.YAMLError) as exc:
            errors.append(f"{path}: cannot be read: {exc}")
            continue
        if problems:
            errors += [f"{path}: {p}" for p in problems]
            continue
        oid = data["ontology"]["id"]
        if oid in files:
            errors.append(f"{path}: the ontology '{oid}' is also in {files[oid]}")
            continue
        found[oid], files[oid] = data, path
    ontologies = Ontologies(found)
    errors += [f"{files[oid]}: '{oid}' extends itself, directly or through another ontology" for oid in ontologies.cycles()]
    errors += [f"{files[oid]}: the trait '{t}' extends itself, directly or through another trait" for oid in found for t in ontologies.trait_cycles(oid)]
    warnings = [
        f"{files[oid]}: entity_types.{t['name']}: the keyword '{k}' beside 'properties' is not checked"
        for oid, data in found.items() for t in data.get("entity_types") or []
        for k, value in (t.get("schema") or {}).items() if k not in USED_KEYWORDS and not k.startswith("x-")
        if not (k in ("additionalProperties", "unevaluatedProperties") and value in (True, {}))
    ]
    warnings += [f"{files[oid]}: no ontology of the chain of '{oid}' defines the trait '{t}'" for oid in found for t in ontologies.unknown_traits(oid)]
    return ontologies, errors, warnings


def without_underscore(path: str) -> str:
    """The path with its base-type root in the form to write, which has no underscore
    (SPECIFICATION.md 10.2). `_semantic/x` becomes `semantic/x`; nothing else changes."""
    root = path.split("/")[0]
    return path[1:] if root.startswith("_") and root[1:] in BASE_ROOTS else path


def _paths(namespaces: dict | None, above: str = "") -> Iterator[tuple[str, dict]]:
    for name, entry in (namespaces or {}).items():
        yield above + name, entry
        yield from _paths(entry.get("children"), f"{above}{name}/")


class Ontologies:
    """A set of ontologies, by id. Each result is for the chain of one ontology, and is
    worked out once."""

    def __init__(self, by_id: dict[str, dict]) -> None:
        self.by_id = by_id
        for name in ("chain", "defined", "statement", "type_fields", "namespaces", "own_namespaces"):
            setattr(self, name, cache(getattr(self, name)))

    def parents(self, oid: str) -> list[str]:
        return self.by_id[oid]["ontology"].get("extends") or []

    def chain(self, oid: str) -> tuple[str, ...]:
        """The ontology and all that it extends, parents first (SPECIFICATION.md 10.8.7).
        An id that is not there is left out."""
        order, seen = [], set()

        def read(one: str) -> None:
            if one in seen or one not in self.by_id:
                return
            seen.add(one)
            for parent in self.parents(one):
                read(parent)
            order.append(one)

        read(oid)
        return tuple(order)

    def cycles(self) -> list[str]:
        return [o for o in self.by_id if any(p in self.by_id and o in self.chain(p) for p in self.parents(o))]

    def is_whole(self, oid: str) -> bool:
        """Whether every ontology of the chain is there."""
        return all(p in self.by_id for one in self.chain(oid) for p in self.parents(one))

    def trait_cycles(self, oid: str) -> list[str]:
        """The traits of the chain that extend themselves. One that a parent has already is
        the parent's."""
        def cyclic(one: str) -> set[str]:
            traits = self.defined(one, "traits")

            return {name for name in traits if name in _with_extended(traits, traits[name].get("extends"))}

        return sorted(cyclic(oid).difference(*(cyclic(p) for p in self.parents(oid) if p in self.by_id)))

    def unknown_traits(self, oid: str) -> list[str]:
        """The traits that the ontology itself names, and that its chain does not define. With
        a parent that is not there, nobody can tell."""
        if not self.is_whole(oid):
            return []
        entries = [*(self.by_id[oid].get("entity_types") or []), *({"traits": t.get("extends")} for t in (self.by_id[oid].get("traits") or {}).values())]
        return sorted({t for entry in entries for t in entry.get("traits") or []} - self.defined(oid, "traits").keys())

    def defined(self, oid: str, kind: str) -> dict[str, dict]:
        """The entity types, traits or relationships of the chain, by name. One read later
        replaces one read earlier, as a whole. For relationships, only the names count."""
        merged: dict[str, dict] = {}
        for one in self.chain(oid):
            entries = self.by_id[one].get(kind) or {}
            merged.update({e["name"]: e for e in entries} if isinstance(entries, list) else entries)
        return merged

    def namespaces(self, oid: str) -> frozenset[str]:
        return frozenset(path for one in self.chain(oid) for path in self.own_namespaces(one))

    def own_namespaces(self, oid: str) -> dict[str, dict]:
        """The namespaces that the ontology itself declares, by path. The two forms of a
        base-type root are one path, and what either form states counts."""
        found: dict[str, dict] = {}
        for path, entry in _paths(self.by_id[oid].get("namespaces")):
            found.setdefault(without_underscore(path), {}).update(entry)
        return found

    def statement(self, oid: str, relationship: str, field: str) -> tuple[object, bool]:
        """(value, conflict) of one field of a relationship."""
        return self._nearest(oid, field, lambda one: (self.by_id[one].get("relationships") or {}).get(relationship) or {})

    def type_hint(self, oid: str, path: str) -> tuple[object, bool]:
        """(value, conflict) of the `type_hint` of a namespace."""
        return self._nearest(oid, "type_hint", lambda one: self.own_namespaces(one).get(path) or {})

    def _nearest(self, oid: str, field: str, entry: Callable[[str], dict]) -> tuple[object, bool]:
        """(value, conflict) of a field: from the nearest ontology that states it in its entry.
        It has no value if no ontology states it, or if it is in conflict."""
        stating = [one for one in self.chain(oid) if field in entry(one)]
        nearest = [one for one in stating if not any(one != by and one in self.chain(by) for by in stating)]
        values = [entry(one)[field] for one in nearest]
        if field in ("from", "to"):  # the order has no meaning
            values = [sorted(set(value)) for value in values]
        compared = [{way: sorted({" ".join(text.lower().split()) for text in texts}) for way, texts in value.items()} for value in values] if field == "phrases" else values
        if not all(_same(value, compared[0]) for value in compared):
            return None, True
        return (values[0] if values else None), False

    def settled(self, oid: str, kind: str, declared: dict | None = None) -> dict:
        """The `symmetric`, `inverse` and `weight` that hold for a relationship type
        (SPECIFICATION.md 8.2). `declared` holds the fields that .mif/config.yaml states."""
        def first(field: str, default: object) -> object:
            if field in (declared or {}):
                return declared[field]
            value = self.statement(oid, kind, field)[0]
            return default if value is None else value

        weight = first("weight", 1)
        if kind in CORE_INVERSES:
            return {"symmetric": CORE_INVERSES[kind] == kind, "inverse": CORE_INVERSES[kind], "weight": weight}
        symmetric = first("symmetric", False)
        return {"symmetric": symmetric, "inverse": kind if symmetric else first("inverse", None), "weight": weight}

    def contradicts(self, oid: str, kind: str, declared: dict | None = None) -> bool:
        """Whether a type is symmetric, and another inverse is stated for it. Two that differ
        cannot both be the type itself."""
        value, conflict = self.statement(oid, kind, "inverse")
        other = declared["inverse"] != kind if "inverse" in (declared or {}) else conflict or value not in (None, kind)
        return kind not in CORE_INVERSES and self.settled(oid, kind, declared)["symmetric"] and other

    def in_conflict(self, oid: str, kind: str, field: str) -> bool:
        """Whether unrelated ontologies state a field differently that counts for the relationship
        (SPECIFICATION.md 8.2 and 10.8.7)."""
        if field in ("description", "mappings"):  # they change nothing for a concept
            return False
        fixed = field in ("symmetric", "inverse") if kind in CORE_INVERSES else field == "inverse" and self.settled(oid, kind)["symmetric"]
        return not fixed and self.statement(oid, kind, field)[1]

    def strategies(self, oid: str) -> dict[str, dict]:
        """The routes of the chain, by name, each with its `start` and with the direction of each
        type that it follows (SPECIFICATION.md 10.8.4). One read later replaces one read earlier."""
        return {
            one["name"]: {"start": one["start"], "follow": dict(map(_followed, one["follow"]))}
            for by in self.chain(oid) for one in _own_strategies(self.by_id[by])
        }

    def _strategy_problems(self, oid: str) -> Iterator[tuple[str, str, str]]:
        """The problems of the routes that the ontology itself states. With a parent that is not
        there, nobody can tell what is unknown."""
        own, names = _own_strategies(self.by_id[oid]), set()
        types, relationships = self.defined(oid, "entity_types"), self.defined(oid, "relationships")
        inverses = {self.settled(oid, kind)["inverse"]: kind for kind in [*CORE_INVERSES, *relationships]}
        for i, one in enumerate(own):
            place, seen = f"discovery.strategies[{i}]", set()
            if one["name"] in names:
                yield "repeated-in-strategy", f"{place}.name", f"there are two strategies with the name '{one['name']}'"
            names.add(one["name"])
            if one["start"] not in types and self.is_whole(oid):
                yield "unknown-in-strategy", f"{place}.start", f"no ontology of the chain defines the entity type '{one['start']}'"
            for j, (kind, _) in enumerate(map(_followed, one["follow"])):
                if kind in seen:
                    yield "repeated-in-strategy", f"{place}.follow[{j}]", f"'{kind}' is in two entries"
                elif kind not in CORE_INVERSES and kind not in relationships and self.is_whole(oid):
                    advice = f". It is the inverse of '{inverses[kind]}': follow that one with 'direction: incoming'" if kind in inverses else ""
                    yield "unknown-in-strategy", f"{place}.follow[{j}]", f"'{kind}' is no core type, and no ontology of the chain defines it" + advice
                seen.add(kind)

    def phrases(self, oid: str, relationship: str) -> tuple[dict[str, list[str]], dict[str, str]]:
        """(the phrases of a relationship that a tool uses, by direction; the reason why it does
        not use another one, by its place in `phrases`) (SPECIFICATION.md 10.8.8)."""
        symmetric = self.settled(oid, relationship)["symmetric"]
        used: dict[str, list[str]] = {}
        unused = {}
        for way, texts in (self.statement(oid, relationship, "phrases")[0] or {}).items():
            if way == "backward" and symmetric:
                unused[way] = "a symmetric relationship has only 'forward'"
                continue
            for i, text in enumerate(texts):
                if SMALL_WORDS.issuperset(re.findall(r"[^\W_]+", text.lower())):
                    unused[f"{way}[{i}]"] = f"the phrase '{text}' has no word that says a relationship"
                else:
                    used.setdefault(way, []).append(text)
        return used, unused

    def _trait_fields(self, traits: dict, name: str, path: tuple[str, ...] = ()) -> dict[str, dict[str, tuple[dict, frozenset]]]:
        """field -> {the trait that defines it: (definition, the traits it overrides)}."""
        result: dict[str, dict[str, tuple[dict, frozenset]]] = {}
        if name not in traits or name in path:
            return result
        for parent in traits[name].get("extends") or []:
            for field, definitions in self._trait_fields(traits, parent, (*path, name)).items():
                _merge(result.setdefault(field, {}), definitions)
        for field, schema in (traits[name].get("fields") or {}).items():
            below = result.get(field, {})
            result[field] = {name: (schema, frozenset(below).union(*(o for _, o in below.values())))}
        return result

    def type_fields(self, oid: str, entity_type: str) -> tuple[dict[str, tuple[dict, dict]], frozenset[str]]:
        """(definitions, conflicts) of the attributes of an entity type
        (SPECIFICATION.md 10.8.6)."""
        entry, traits = self.defined(oid, "entity_types")[entity_type], self.defined(oid, "traits")
        schema = entry.get("schema") or {}
        own = {field: (schema, one) for field, one in (schema.get("properties") or {}).items()}
        found: dict[str, dict[str, tuple[dict, frozenset]]] = {}
        for trait in entry.get("traits") or []:
            for field, definitions in self._trait_fields(traits, trait).items():
                _merge(found.setdefault(field, {}), definitions)
        good, conflicts = dict(own), set()
        for field, definitions in found.items():
            if field in own:
                continue
            overridden = frozenset().union(*(o for _, o in definitions.values()))
            left = [one for trait, (one, _) in definitions.items() if trait not in overridden]
            if not left:  # traits that extend each other; load() reports them
                good[field] = ({}, {})
            elif not all(_same(_checked(one), _checked(left[0])) for one in left):
                conflicts.add(field)
            else:
                good[field] = (left[0], left[0])
        return good, frozenset(conflicts)

    def kinds(self, oid: str, entity_type: str) -> set[str]:
        """The entity type and all that it is a subtype of (SPECIFICATION.md 7.3.1)."""
        types = self.defined(oid, "entity_types") if oid in self.by_id else {}
        found, todo = set(), [entity_type]
        while todo:
            name = todo.pop()
            if name not in found:
                found.add(name)
                todo += (types.get(name) or {}).get("subtype_of") or []
        return found

    def can_judge(self, oid: str, own: str, entity_type: str) -> bool:
        """Whether an ontology that is not there cannot change what the entity type is a
        subtype of. One chain that knows all about it is enough, unless the other one says
        that it is a subtype of something unknown."""
        known = []
        for one in (oid, own):
            types = self.defined(one, "entity_types") if one in self.by_id else {}
            known.append(self.kinds(one, entity_type) <= types.keys())
            if entity_type in types and not known[-1] and not self.is_whole(one):
                return False
        return any(known) or all(one in self.by_id and self.is_whole(one) for one in (oid, own))

    def problems(self, oid: str) -> Iterator[tuple[str, str, str]]:
        """(code, place, message) for each problem of the ontology itself. A conflict, or a
        statement that is not used, that one of its parents has already is the parent's."""
        parents = [p for p in self.parents(oid) if p in self.by_id]
        for i, parent in enumerate(self.parents(oid)):
            if parent not in self.by_id:
                yield "ontology-not-found", f"ontology.extends[{i}]", f"the ontology '{parent}' is not there"
        for name in self.defined(oid, "entity_types"):
            above = [self.type_fields(p, name)[1] for p in parents if name in self.defined(p, "entity_types")]
            for field in sorted(self.type_fields(oid, name)[1].difference(*above)):
                yield "trait-conflict", f"entity_types.{name}.{field}", "its traits define this field differently"
        for name in self.defined(oid, "relationships"):
            fields = {f for one in self.chain(oid) for f in (self.by_id[one].get("relationships") or {}).get(name) or {}}
            for field in sorted(fields):
                if self.in_conflict(oid, name, field) and not any(self.in_conflict(p, name, field) for p in parents):
                    yield "relationship-conflict", f"relationships.{name}.{field}", "ontologies that it extends state this field differently"
            relationships = self.by_id[oid].get("relationships") or {}
            own = relationships.get(name) or {}
            if name in relationships and not RELATIONSHIP_NAME.fullmatch(name):
                yield "unusable-name", f"relationships.{name}", "no concept can use this name, because the type of a relationship is in lowercase with hyphens"
            for field, reason in fixed_problems(name, own):
                yield "fixed-core-type", f"relationships.{name}.{field}", reason
            if self.contradicts(oid, name) and (own.keys() & {"symmetric", "inverse"} or not any(self.contradicts(p, name) for p in parents)):
                yield "inverse-of-symmetric", f"relationships.{name}.inverse", "the relationship is symmetric, so it is its own inverse"
            for place, reason in self.phrases(oid, name)[1].items():
                if not ("phrases" not in own and any(place in self.phrases(p, name)[1] for p in parents)):
                    yield "unusable-phrase", f"relationships.{name}.phrases.{place}", reason
        yield from self._strategy_problems(oid)
        for path in sorted(self.namespaces(oid)):
            if self.type_hint(oid, path)[1] and not any(self.type_hint(p, path)[1] for p in parents):
                yield "namespace-conflict", f"namespaces.{path}.type_hint", "ontologies that it extends state this field differently"

    def concept_problems(
        self,
        concept: dict,
        relationships: list[tuple[int, str, str]],
        declared: dict[str, dict] | None,
        find: Callable[[str], dict | None],
    ) -> Iterator[tuple[str | None, str, str]]:
        """(code, place, message) for each problem of a concept that names an ontology. The
        code is None for a value that was not checked.

        The body of the concept is its `content`. `relationships` has the index, the type and
        the target of each one. `declared` holds the types that .mif/config.yaml declares, each
        with the fields that it states, or None if that file cannot be used. `find` gives the concept or entity that a target
        names, an empty one for a target that cannot be judged, and None for a missing one.

        With a parent that is not there, nobody can tell what is unknown or undeclared."""
        oid = ontology_id(concept)
        for problem in self._concept_problems(oid, concept, relationships, declared, find):
            if oid not in self.by_id or self.is_whole(oid) or problem[0] not in UNKNOWN:
                yield problem

    def _concept_problems(self, oid, concept, relationships, declared, find) -> Iterator[tuple[str | None, str, str]]:
        if oid not in self.by_id:
            yield "ontology-not-found", "ontology.id", f"the ontology '{oid}' is not there"
            for i, _, target in relationships:
                if find(target) is None:
                    yield "missing-target", f"relationships[{i}]", _missing(target)
            return
        version, loaded = concept["ontology"].get("version"), self.by_id[oid]["ontology"]["version"]
        if version is not None and version not in ("latest", loaded):
            yield "version-mismatch", "ontology.version", f"it names version {version} of '{oid}', and {loaded} is there"
        namespace = concept.get("namespace")
        if namespace is not None and not isinstance(namespace, str):
            yield "undeclared-namespace", "namespace", "the namespace is not text. Put it in quotes"
        elif namespace is not None and without_underscore(namespace) not in self.namespaces(oid):
            yield "undeclared-namespace", "namespace", f"'{oid}' does not declare the namespace {namespace}"
        entity = concept.get("entity")
        if isinstance(entity, dict) and isinstance(entity.get("entity_type"), str):
            yield from self._entity_problems(oid, concept, entity)
        for i, kind, target in relationships:
            yield from ((code, f"relationships[{i}]", text) for code, text in self._relationship_problems(oid, concept, kind, target, declared, find))
            yield from self._metadata_problems(oid, kind, concept["relationships"][i].get("metadata"), f"relationships[{i}].metadata")

    def _entity_problems(self, oid: str, concept: dict, entity: dict) -> Iterator[tuple[str | None, str, str]]:
        name = entity["entity_type"]
        entry = self.defined(oid, "entity_types").get(name)
        if entry is None:
            yield "unknown-type", "entity.entity_type", f"'{oid}' does not define the entity type '{name}'"
            return
        if concept.get("type") and concept["type"] != entry["base"]:
            yield "wrong-base-type", "type", f"the entity type '{name}' is {entry['base']}, not {concept['type']}"
        fields, conflicts = self.type_fields(oid, name)
        required = set((entry.get("schema") or {}).get("required") or [])
        for key in sorted(required - entity.keys()):
            yield "missing-attribute", f"entity.{key}", f"the entity type '{name}' requires it"
        traits = self.defined(oid, "traits")
        needed = {field for trait in _with_extended(traits, entry.get("traits")) for field in (traits.get(trait) or {}).get("requires") or []}
        for field in sorted(needed - {k for k, v in concept.items() if v is not None}):
            yield "missing-attribute", field, f"a trait of the entity type '{name}' requires it"
        for key, value in entity.items():
            if key in fields:
                problem = _value_problem(fields[key], value)
                if problem:
                    yield problem[0], f"entity.{key}", problem[1]
            elif key not in ENTITY_KEYS | conflicts | required:
                yield "undeclared-attribute", f"entity.{key}", f"neither the entity type '{name}' nor a trait of it defines it"

    def _metadata_problems(self, oid: str, kind: str, metadata: object, place: str) -> Iterator[tuple[str | None, str, str]]:
        """The problems of the metadata of a relationship, if the ontology says what it takes."""
        block = self.statement(oid, kind, "metadata")[0]
        if block is None or not isinstance(metadata, dict):
            return
        for key, value in metadata.items():
            if key in ("validFrom", "validUntil"):  # always allowed, and mif.schema.json has their form (8.5)
                continue
            if key not in block:
                yield "undeclared-metadata", f"{place}.{key}", f"the relationship '{kind}' does not take it"
            elif problem := _value_problem((block[key], block[key]), value):
                yield problem[0], f"{place}.{key}", problem[1]

    def _relationship_problems(self, oid, concept, kind, target, declared, find) -> Iterator[tuple[str, str]]:
        found = find(target)
        if found is None:
            yield "missing-target", _missing(target)
        names = self.defined(oid, "relationships")
        if kind not in names or not RELATIONSHIP_NAME.fullmatch(kind):
            if kind in CORE_RELATIONSHIPS or declared is None or kind in declared:
                return
            message = f"nothing declares the relationship type '{kind}'"
            for name in names:
                if not RELATIONSHIP_NAME.fullmatch(name) and re.sub("[-_]", "", name).lower() == re.sub("[-_]", "", kind):
                    message = f"the ontology's name '{name}' is not in lowercase with hyphens, as the type of a relationship has to be"
            yield "undeclared-relationship", message
            return

        def fits(end: dict | None, field: str) -> bool:
            """Whether the field allows the concept or entity. One without an entity type is not judged."""
            allowed, entity = self.statement(oid, kind, field)[0], (end or {}).get("entity")
            name = entity.get("entity_type") if isinstance(entity, dict) else None
            if not allowed or not isinstance(name, str):
                return True
            own = ontology_id(end) or oid
            if not self.can_judge(oid, own, name):
                return True
            return not (self.kinds(oid, name) | self.kinds(own, name)).isdisjoint(allowed)

        if self.settled(oid, kind, (declared or {}).get(kind))["symmetric"] and fits(concept, "to") and fits(found, "from"):
            return
        if not fits(concept, "from"):
            yield "forbidden-source", f"'{kind}' cannot start from this entity type"
        if not fits(found, "to"):
            yield "forbidden-target", f"'{kind}' cannot lead to the entity type of {target}"


def _own_strategies(data: dict) -> list[dict]:
    return (data.get("discovery") or {}).get("strategies") or []


def _followed(entry: str | dict) -> tuple[str, str]:
    """(type, direction) of an entry of `follow`."""
    return (entry["type"], entry.get("direction", "either")) if isinstance(entry, dict) else (entry, "either")


def _with_extended(traits: dict[str, dict], names: list[str] | None) -> set[str]:
    """The traits with these names, and all that they extend."""
    found, todo = set(), list(names or [])
    while todo:
        name = todo.pop()
        if name not in found:
            found.add(name)
            todo += (traits.get(name) or {}).get("extends") or []
    return found


def _checked(definition: object) -> object:
    """What a check reads of an attribute: not its matches to outside terms (10.8.9)."""
    return {key: value for key, value in definition.items() if key != "mappings"} if isinstance(definition, dict) else definition


def _same(one: object, other: object) -> bool:
    """Whether two values are equal as in JSON Schema: 1 is 1.0, and neither is `true`."""
    if one is other:  # also for `.nan`, which is not equal to itself
        return True
    if isinstance(one, dict) and isinstance(other, dict):
        return one.keys() == other.keys() and all(_same(value, other[key]) for key, value in one.items())
    if isinstance(one, list) and isinstance(other, list):
        return len(one) == len(other) and all(map(_same, one, other))
    return isinstance(one, bool) == isinstance(other, bool) and one == other


def _merge(into: dict[str, tuple[dict, frozenset]], more: dict[str, tuple[dict, frozenset]]) -> None:
    for trait, (schema, overridden) in more.items():
        into[trait] = (schema, overridden | into.get(trait, (schema, frozenset()))[1])


def _missing(target: str) -> str:
    """The words that okf_validate.py uses for such a link, so that it reports it once."""
    return f"{'unresolved' if target.startswith('urn:') else 'broken'} link -> {target}"


def ontology_id(concept: dict) -> str | None:
    """The id of the ontology that a concept names."""
    reference = concept.get("ontology")
    oid = reference.get("id") if isinstance(reference, dict) else None
    return oid if isinstance(oid, str) and oid else None
