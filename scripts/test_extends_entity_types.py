#!/usr/bin/env python3
"""Test what an ontology inherits through `extends` (SPECIFICATION.md 10.8.7,
ADR-029), as `visible_types` in validate-ontologies.py resolves it.

The ontologies under test/extends/ are invented. Covers:

- an ontology offers the entity types of every ontology in its chain;
- the chain is read parents first, in the order listed, so of two parents
  that declare the same name the one listed later is the one kept;
- an ontology reached by two paths is read once: in a diamond, the base does
  not come back to overwrite what the first parent replaced;
- a chain four levels deep resolves;
- an ontology's own definition replaces an inherited one, as a whole;
- a replacement that leaves an inherited subtype without a field its parent
  now requires is refused, and so is one that makes a subtype_of cycle across
  the chain; a replacement that keeps the rules is accepted;
- a cycle in `extends` does not loop, and a parent that is not in the corpus
  does not crash.
"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
_spec = importlib.util.spec_from_file_location(
    "validate_ontologies", ROOT / "scripts" / "validate-ontologies.py"
)
assert _spec is not None and _spec.loader is not None
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

CORPUS = _mod.load_ontology_corpus([ROOT / "test" / "extends"])


def _required(oid: str) -> dict[str, list[str]]:
    """{type name: sorted required fields}, as ontology `oid` sees them."""
    return {
        name: sorted(info["required"]) for name, info in _mod.visible_types(oid, CORPUS).items()
    }


# (label, ontology id, the types it must offer and the required set of each)
CASES = [
    ("an ontology with no extends offers its own types", "ext-base",
     {"place": ["name"], "person": ["name"]}),
    ("a child offers its parent's types, and replaces one whole", "ext-mid",
     {"place": ["name"], "person": ["born", "name"]}),
    ("of two parents, the one listed later is kept", "ext-child",
     {"place": ["name"], "person": ["name", "role"], "ship": ["name"], "voyage": ["name"]}),
    ("in a diamond the base is read once, so the first parent's replacement stays", "ext-diamond",
     {"place": ["name"], "person": ["born", "name"], "ship": ["name"], "voyage": ["name"]}),
    ("a chain four levels deep resolves", "ext-deep",
     {"place": ["name"], "person": ["name", "role"], "ship": ["name"], "voyage": ["name"],
      "log-entry": ["name"]}),
    ("an ontology's own type replaces an inherited one", "ext-own",
     {"place": ["name"], "person": ["alias", "name"], "ship": ["name"]}),
    ("a cycle does not loop", "ext-cycle-a",
     {"alpha": ["name"], "beta": ["name"]}),
    ("a parent that is not in the corpus does not crash", "ext-missing-parent",
     {"gamma": ["name"]}),
]


# (label, ontology id, a text each expected error must contain; none = valid)
CHAIN_CASES = [
    ("a replacement that keeps the subtype rules is accepted", "ext-keeps-subtype", []),
    ("an ontology that replaces nothing is accepted", "ext-ranks", []),
    ("a replacement that an inherited subtype no longer satisfies is refused",
     "ext-breaks-subtype", ["inherited subtype 'officer' does not require its field(s) ['alias']"]),
    ("a replacement that makes a cycle across the chain is refused",
     "ext-makes-cycle", ["subtype_of cycle across the extends chain"]),
]


def _chain_errors(oid: str) -> list[str]:
    import yaml

    data = yaml.safe_load((ROOT / "test" / "extends" / f"{oid}.ontology.yaml").read_text())
    visible = _mod.visible_types(oid, CORPUS)
    return _mod.check_subtype_of(data, visible) + _mod.check_chain_subtypes(data, visible)


def main() -> int:
    failed = []
    if len(CORPUS) != 15:
        print(f"FAIL: expected 15 fixture ontologies, loaded {sorted(CORPUS)}")
        failed.append("corpus")
    for label, oid, needles in CHAIN_CASES:
        errs = _chain_errors(oid)
        ok = len(errs) == len(needles) and all(any(n in e for e in errs) for n in needles)
        print(f"{'PASS' if ok else 'FAIL'}: {label} ({oid}) -> {errs or 'no errors'}")
        if not ok:
            failed.append(label)
    for label, oid, expected in CASES:
        got = _required(oid)
        ok = got == expected
        print(f"{'PASS' if ok else 'FAIL'}: {label} ({oid}) -> {got}")
        if not ok:
            print(f"  expected {expected}")
            failed.append(label)
    if failed:
        print(f"\nextends test FAILED: {failed}")
        return 1
    print("\nAll extends tests passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
