#!/usr/bin/env python3
"""Every `mif:` term that a context or the ontology export uses is in the vocabulary.

main() checks two things: that each `mif:` IRI in the three contexts, and each class that
the ontology export writes, has an entry in `public/ns/vocabulary.jsonld`, and that the
core relationship types are classes there.
The rest of this text is about the second check, which came first.

Structural guard for the #230 bug class recurring: a `relationships[].type`
core term declared in `schema/context.jsonld` but never actually registered
in `public/ns/vocabulary.jsonld`, so it silently resolves to nothing a
JSON-LD consumer can dereference. One-directional by design -- see below.

`check_vocab_term_coverage.py` (#231) proves every `@type:@vocab` property's
schema `enum` has a matching registered JSON-LD term, by cross-referencing
`context.jsonld` against `mif.schema.json`. `relationships[].type` has no
schema `enum` -- only a free-form kebab-case `pattern`, since
`.mif/config.yaml`'s `relationship_types` registry (#232) allows custom
namespaced types by design -- so that script correctly and structurally
SKIPs it (see its own docstring). This is a genuinely different check
shape: not schema-enum-driven, but ontology-file-driven. It is deliberately
a separate script rather than a branch inside that one, so the two checks
don't have to share one `findings` schema built around an `enum` that only
one of them actually has (see #233's discussion of the two options).

This script cross-checks the OTHER source of truth for the same 9 core
relationship types: it walks `context.jsonld`'s `relationships.type.@context`
term-scoped mapping (the kebab-case-key -> `mif:PascalCase` pairs) and
confirms every target IRI is actually declared as an `rdfs:Class` in
`vocabulary.jsonld`'s `@graph`. A term present in one file but not the
other is exactly the #230 defect shape (context.jsonld's top-level term
block was declared but never wired to anything real).

Deliberately one-directional: `vocabulary.jsonld` also declares `mif:*`
classes for document types, concept types, etc. that have nothing to do
with `relationships[].type`, so there's no reliable way to detect an
"extra" relationship-type class sitting unmapped in the ontology without
also tagging *why* a given `rdfs:Class` exists -- vocabulary.jsonld doesn't
currently encode that. Catching a declared-but-unregistered term (the
actual historical bug) doesn't need that; it's covered.

Deliberately hardcoded to `relationships.type`, not a generalized
ontology-coverage framework: today it's the only `@type:@vocab` property
`check_vocab_term_coverage.py` SKIPs for lacking a schema enum. If a
second such property shows up later, generalize both scripts' discovery
then -- building that generality now, for one property, would be solving
a problem that doesn't exist yet.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
CONTEXT = json.loads((ROOT / "schema" / "context.jsonld").read_text(encoding="utf-8"))["@context"]
VOCABULARY = json.loads((ROOT / "public" / "ns" / "vocabulary.jsonld").read_text(encoding="utf-8"))


MIF_NS = "https://mif-spec.dev/ns/"

# The exporter names the classes of an ontology itself; no context has them.
EXPORTER = ROOT / "scripts" / "yaml2jsonld.py"
CONTEXT_FILES = ("context.jsonld", "container-context.jsonld", "ontology/ontology.context.jsonld")


def _mif_iris(node: object) -> set[str]:
    """Every MIF term that a context names, as `mif:x` or as a full address, at any depth.

    An address that ends in `/` or `#` is a prefix, and `@vocab` and `@base` name no term."""
    if isinstance(node, str):
        if node.startswith(MIF_NS) and not node.endswith(("/", "#")):
            local = node[len(MIF_NS):]
            return {f"mif:{local}" if not re.search(r"[/#]", local) else node}
        return {node} if node.startswith("mif:") else set()
    if isinstance(node, dict):
        return set().union(*(_mif_iris(v) for k, v in node.items() if k not in ("@vocab", "@base")))
    if isinstance(node, list):
        return set().union(*(_mif_iris(v) for v in node))
    return set()


def exported_classes() -> set[str]:
    """Every `mif:` class that the ontology export writes as an `@type`."""
    text = EXPORTER.read_text(encoding="utf-8")
    classes = re.findall(r'"@type"\]?\s*[:=]\s*"(mif:\w+)"', text)
    # A type written in another way would be missed without a word.
    if not classes or len(classes) != len(re.findall(r"""["']@type["']""", text)):
        raise SystemExit(f"FAIL: cannot read every @type in scripts/{EXPORTER.name}; update exported_classes()")
    return set(classes)


def undefined_terms() -> list[str]:
    defined = {entry.get("@id") for entry in VOCABULARY.get("@graph", [])}
    return [f"{iri} (scripts/{EXPORTER.name})" for iri in sorted(exported_classes() - defined)] + [
        f"{iri} (schema/{name})"
        for name in CONTEXT_FILES
        for iri in sorted(_mif_iris(json.loads((ROOT / "schema" / name).read_text(encoding="utf-8"))) - defined)
    ]


def _registered_class_ids() -> set[str]:
    return {
        entry["@id"]
        for entry in VOCABULARY.get("@graph", [])
        if entry.get("@type") == "rdfs:Class" and isinstance(entry.get("@id"), str)
    }


def _relationship_type_terms() -> dict[str, str]:
    """The kebab-case-key -> `mif:PascalCase` mapping term-scoped onto
    `relationships.type` in context.jsonld. Returns {} (not an error) if
    the shape has changed -- main() reports that as its own failure."""
    relationships = CONTEXT.get("relationships", {})
    type_term = relationships.get("@context", {}).get("type", {})
    return type_term.get("@context", {}) if isinstance(type_term, dict) else {}


def main() -> int:
    undefined = undefined_terms()
    if "@id" in VOCABULARY:
        print("FAIL: vocabulary.jsonld has a top-level @id, which hides its terms in a named graph")
        return 1
    if undefined:
        print("FAIL: terms that a context or the ontology export uses and public/ns/vocabulary.jsonld does not define:")
        for entry in undefined:
            print(f"  - {entry}")
        return 1
    print("Every mif: term of the three contexts and the ontology export is defined in public/ns/vocabulary.jsonld.")

    terms = _relationship_type_terms()
    if not terms:
        print(
            "FAIL: schema/context.jsonld's relationships.type.@context term "
            "mapping is missing or empty -- expected the 9 core relationship "
            "types (relates-to, derived-from, ...) to be registered there."
        )
        return 1

    registered = _registered_class_ids()
    missing = sorted(
        f"{kebab_key} -> {iri}" for kebab_key, iri in terms.items() if iri not in registered
    )

    if missing:
        print(
            f"FAIL: {len(missing)} of {len(terms)} relationship-type term(s) "
            f"declared in context.jsonld are not registered as an rdfs:Class "
            f"in public/ns/vocabulary.jsonld:"
        )
        for entry in missing:
            print(f"  - {entry}")
        return 1

    print(
        f"All {len(terms)} relationship-type terms declared in "
        f"context.jsonld's relationships.type.@context are registered in "
        f"public/ns/vocabulary.jsonld."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
