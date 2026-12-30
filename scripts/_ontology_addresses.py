"""The addresses in RDF of what an ontology defines (SPECIFICATION.md 10.8.9).

`Addresses` works on the content of ontology files, by id. It needs no other package, so that
yaml2jsonld.py runs with PyYAML alone."""

from __future__ import annotations

from typing import Iterator
from urllib.parse import quote

MIF = "https://mif-spec.dev/ns/"
# The core relationships (SPECIFICATION.md 8.2) and their addresses, such as mif:RelatesTo.
CORE_RELATIONSHIPS = {
    name: MIF + name.title().replace("-", "")
    for name in (
        "relates-to", "derived-from", "supersedes", "conflicts-with", "part-of", "implements",
        "uses", "created", "mentioned-in",
    )
}
# The fields that every entity can have (SPECIFICATION.md 7.6) keep their MIF terms.
ENTITY_TERMS = {
    "name": "https://schema.org/name",
    "entity_type": f"{MIF}entity_type",
    "entity_id": f"{MIF}entity_id",
}


def own_attributes(data: dict) -> Iterator[tuple[str, dict]]:
    """(name, definition) of each attribute that the entity types and traits of one ontology
    define. A name can come more than once."""
    types = data.get("entity_types") or []
    for entry in types.values() if isinstance(types, dict) else types:
        yield from (((entry or {}).get("schema") or {}).get("properties") or {}).items()
    for trait in (data.get("traits") or {}).values():
        yield from ((trait or {}).get("fields") or {}).items()


def base_of(data: dict, oid: str) -> str:
    """The address under which an ontology has its relationships and attributes."""
    return (data.get("ontology", data) or {}).get("base_uri") or f"{MIF}ontology/{oid}/"


class Addresses:
    """A set of ontologies, by id. An ontology that is not there is left out of a chain."""

    def __init__(self, by_id: dict[str, dict]) -> None:
        self.by_id = by_id
        self._owners: dict[tuple[str, str], dict[str, str]] = {}

    def _parents(self, oid: str) -> list[str]:
        return (self.by_id[oid].get("ontology", self.by_id[oid]) or {}).get("extends") or []

    def _above(self, oid: str) -> dict[str, None]:
        """Every ontology that this one extends, directly or through another, also one that is
        not there."""
        found: dict[str, None] = {}
        todo = list(self._parents(oid))
        while todo:
            one = todo.pop()
            if one not in found:
                found[one] = None
                todo += self._parents(one) if one in self.by_id else []
        return found

    def missing(self, oid: str) -> list[str]:
        """The ontologies of the chain that are not there."""
        return [one for one in self._above(oid) if one not in self.by_id]

    def chain(self, oid: str) -> list[str]:
        """The ontology, and each one of its chain that is there."""
        return [oid, *(one for one in self._above(oid) if one in self.by_id and one != oid)]

    def base(self, oid: str) -> str:
        return base_of(self.by_id[oid], oid)

    def relationships(self, oid: str) -> dict[str, str]:
        """The address of each relationship of the chain, by name."""
        owners = self._owner_of_each(oid, "relationship")
        return {name: CORE_RELATIONSHIPS.get(name) or self._address(owner, "relationship", name) for name, owner in owners.items()}

    def attributes(self, oid: str) -> dict[str, str]:
        """The address of each attribute of the chain, by name."""
        owners = self._owner_of_each(oid, "attribute")
        return {name: ENTITY_TERMS.get(name) or self._address(owner, "attribute", name) for name, owner in owners.items()}

    def _address(self, oid: str, kind: str, name: str) -> str:
        return f"{self.base(oid)}{kind}/{quote(name, safe='')}"

    def _own_names(self, oid: str, kind: str) -> list[str]:
        if kind == "relationship":
            return list(self.by_id[oid].get("relationships") or {})
        return [name for name, _ in own_attributes(self.by_id[oid])]

    def _owner_of_each(self, oid: str, kind: str) -> dict[str, str]:
        """{name: the ontology that gives it its address}. A name keeps the address that it has
        in the parents. Where they give it different ones, this ontology gives it its own."""
        if (oid, kind) in self._owners:
            return self._owners[oid, kind]
        self._owners[oid, kind] = {}  # for a chain that leads back here, which is an error elsewhere
        parents = [p for p in self._parents(oid) if p in self.by_id]
        # A parent that another parent extends adds nothing: the other one has read it.
        parents = [p for p in parents if not any(p in self._above(q) and q not in self._above(p) for q in parents)]
        given: dict[str, set[str]] = {}
        for parent in parents:
            for name, owner in self._owner_of_each(parent, kind).items():
                given.setdefault(name, set()).add(owner)
        owners = {name: next(iter(found)) if len(found) == 1 else oid for name, found in given.items()}
        for name in self._own_names(oid, kind):
            owners.setdefault(name, oid)
        self._owners[oid, kind] = owners
        return owners
