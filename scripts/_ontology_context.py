"""The JSON-LD context of one ontology, and the concepts that name it (SPECIFICATION.md 14.3).

The MIF context has no terms for the attributes and relationships of an ontology. This makes
a second one from the ontology and its chain. It needs PyYAML alone."""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path

from _ontology_addresses import CORE_RELATIONSHIPS, ENTITY_TERMS, MIF, Addresses, own_attributes
from _ontology_files import ontology_files, read

MIF_CONTEXT = Path(__file__).resolve().parent.parent / "schema" / "context.jsonld"
PUBLISHED = "https://mif-spec.dev/ontologies/"
SCALARS = frozenset({"string", "number", "integer", "boolean"})


def is_term(name: str) -> bool:
    """Whether JSON-LD can give the name an address. It reads "a:b" and "a/b" as addresses, and
    "@a" as a keyword."""
    return bool(name) and not re.search("[:/]", name) and not re.fullmatch("@[A-Za-z]+", name)


def _term(address: str, definitions: list[dict]) -> str | dict:
    """What the context says about an attribute. One value is a plain literal, and a list keeps
    its order. Anything else, also a name with two forms, is one JSON value, so nothing is lost."""

    def form(definition: object) -> str:
        def type_of(schema: object) -> str | None:  # `type` can also be a list, such as [string, "null"]
            found = schema.get("type") if isinstance(schema, dict) else None
            return found if isinstance(found, str) else None

        if type_of(definition) in SCALARS:
            return "one"
        return "list" if type_of(definition) == "array" and type_of(definition.get("items")) in SCALARS else "json"

    forms = {form(one) for one in definitions}
    if forms == {"one"}:
        return address
    return {"@id": address, "@container": "@list"} if forms == {"list"} else {"@id": address, "@type": "@json"}


class Contexts:
    """The contexts of a set of ontologies, by id."""

    def __init__(self, by_id: dict[str, dict]) -> None:
        self.by_id = by_id
        self.addresses = Addresses(by_id)

    def url(self, oid: str) -> str:
        """Where the context of an ontology is: beside the published ontologies, or under the
        address that the ontology states."""
        base = self.by_id[oid]["ontology"].get("base_uri")
        return f"{base}context.jsonld" if base else published_context(oid)

    def unusable(self, oid: str) -> list[str]:
        """The names in the chain that cannot have a term."""
        names = [*(f"attribute '{n}'" for n in self.addresses.attributes(oid) if not is_term(n))]
        return names + [f"relationship '{n}'" for n in self.addresses.relationships(oid) if not is_term(n)]

    def context(self, oid: str) -> dict:
        """The context document. It says again what the MIF context says about `entity`,
        `relationships` and `statements`, and adds the names of the ontology."""
        definitions: dict[str, list[dict]] = {}
        for one in self.addresses.chain(oid):
            for name, definition in own_attributes(self.by_id[one]):
                definitions.setdefault(name, []).append(definition)
        attributes = {
            name: _term(address, definitions[name])
            for name, address in sorted(self.addresses.attributes(oid).items())
            if name not in ENTITY_TERMS and is_term(name)
        }
        relationships = {
            name: address for name, address in sorted(self.addresses.relationships(oid).items())
            if name not in CORE_RELATIONSHIPS and is_term(name)
        }
        mif = json.loads(MIF_CONTEXT.read_text(encoding="utf-8"))["@context"]
        terms = {name: copy.deepcopy(mif[name]) for name in ("entity", "relationships", "statements")}
        # Without the terms of MIF, a name that the ontology does not define gets no meaning.
        terms["entity"]["@context"] = [None, {"EntityData": f"{MIF}EntityData", **ENTITY_TERMS, **attributes}]
        # These names are values of `type`. One that is `type` itself also says how to read them.
        if "type" in relationships:
            relationships["type"] = {"@id": relationships["type"], "@type": "@vocab"}
        about = terms["statements"]["@context"]
        for place in (terms["relationships"], about["relationship"]):
            place["@context"]["type"]["@context"].update(relationships)
        # The same holds for the values of `attribute`. A value cannot be left out as a key can,
        # so an undefined one gets an address that says so. `attribute` itself is always here,
        # because it says how to read the value.
        names = {name: term["@id"] if isinstance(term, dict) else term for name, term in attributes.items()}
        names["attribute"] = {"@id": names.get("attribute", f"{MIF}undefined/attribute"), "@type": "@vocab"}
        about["attribute"] = {
            "@id": about["attribute"], "@type": "@vocab",
            "@context": [None, {"@vocab": f"{MIF}undefined/", **ENTITY_TERMS, **names}],
        }
        return {"@context": {"@version": 1.1, "mif": MIF, **terms}}

    def for_concept(self, concept: dict) -> tuple[str | None, list[tuple[str, str]]]:
        """(address of the context that the concept names, what gets no address of the ontology in
        RDF as (place, reason)). A concept without an ontology has neither. A relationship type with
        a prefix belongs to the bundle, unless the ontology defines it."""
        reference = concept.get("ontology")
        oid = reference.get("id") if isinstance(reference, dict) else None
        if oid is None:
            return None, []
        if not isinstance(oid, str):
            return None, [("ontology", f"the id of the ontology must be text, not {oid!r}")]
        absent = [oid] if oid not in self.by_id else self.addresses.missing(oid)
        if absent:
            return None, [("ontology", f"the ontology {', '.join(absent)} was not found, so the names of '{oid}' have no address in RDF")]
        entity, provenance = concept.get("entity"), concept.get("provenance")
        statements = provenance.get("statements") if isinstance(provenance, dict) else None
        statements = [one for one in statements if isinstance(one, dict)] if isinstance(statements, list) else []
        attributes, relationships = self.addresses.attributes(oid), self.addresses.relationships(oid)
        core = set(CORE_RELATIONSHIPS.values())
        named = [
            (f"entity.{name}", "attribute", name, attributes)
            for name in map(str, entity if isinstance(entity, dict) else {}) if name not in ENTITY_TERMS
        ]
        named += [
            (f"provenance.statements.{name}", "attribute", name, attributes)
            for name in _texts(statements, "attribute") if name not in ENTITY_TERMS and name not in (entity or {})
        ]
        # The relationships of `statements` are among these (12.4), so they need no message of their own.
        types = _texts(concept.get("relationships"), "type")
        named += [
            (f"relationships.{name}", "relationship", name, relationships) for name in types
            if name not in CORE_RELATIONSHIPS and f"{MIF}{name}" not in core and (":" not in name or name in relationships)
        ]
        return self.url(oid), [
            (place, f"the {kind} '{name}' gets no address of '{oid}' in RDF, because "
             + ("JSON-LD cannot use the name" if name in known else f"'{oid}' does not define it"))
            for place, kind, name, known in named if not (name in known and is_term(name))
        ]


def _texts(entries: object, key: str) -> list[str]:
    """The texts that some entries have under a key, each once."""
    found = [one.get(key) for one in entries if isinstance(one, dict)] if isinstance(entries, list) else []
    return list(dict.fromkeys(one for one in found if isinstance(one, str)))


def published_context(oid: str) -> str:
    return f"{PUBLISHED}{oid}.context.jsonld"


def load(folder: Path) -> Contexts:
    """The contexts of the ontologies in a folder. Raises ValueError for a file that cannot be
    used, because its names would be lost without a word."""
    if not folder.is_dir():
        raise ValueError(f"{folder}: the folder of the ontologies was not found")
    by_id: dict[str, dict] = {}
    for path in ontology_files([folder]):
        try:
            data = read(path)
        except Exception as exc:  # PyYAML raises many kinds
            raise ValueError(f"{path}: cannot be read: {exc}") from exc
        meta = data.get("ontology") if isinstance(data, dict) else None
        oid = meta.get("id") if isinstance(meta, dict) else None
        if not isinstance(oid, str):
            raise ValueError(f"{path}: it has no ontology.id")
        if oid in by_id:
            raise ValueError(f"{path}: another file has the ontology '{oid}' too")
        by_id[oid] = data
    if not by_id:
        raise ValueError(f"{folder}: there is no *.ontology.yaml file")
    return Contexts(by_id)
