#!/usr/bin/env python3
"""Validate ontology YAML files: schema conformance via ajv (the repo's JSON Schema
tool, matching the JSON-LD validation job), plus entity-type subsumption integrity
(cross-ontology `subtype_of` resolution, acyclicity, substitutability) — graph checks
no JSON Schema validator can express, and the `extends` graph (a cycle is an error, an
unknown parent a warning), and what the relationships state (SPECIFICATION.md 8.2 and
10.8.7) and the discovery strategies name (10.8.4): a conflict is an error, and a statement or a name that nobody can use a warning.
It does not check traits: neither unknown ones, nor two traits that define one field
differently (SPECIFICATION.md 10.8.6)."""

import argparse
import sys
from collections import Counter
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

import yaml

import _ontology_check
from _ajv_common import ajv_validate
from _ontology_addresses import base_of
from _ontology_files import ontology_files, read


def _ajv_validate(data: dict, schema_path: Path) -> list[str]:
    """Validate `data` against `schema_path` with ajv (draft2020, formats,
    strict=false), prefixed/truncated to this script's existing error style."""
    lines = ajv_validate(schema_path, data, use_npx=False, truncate=20)
    return [f"  - schema: {ln}" for ln in lines]


def _entity_types(ontology: dict) -> list[dict]:
    """Normalize entity_types (list, or name-keyed dict) to a list of dicts. Tolerant of
    schema-invalid input (non-dict ontology, scalar entity_types) — never raises."""
    if not isinstance(ontology, dict):
        return []
    ets = ontology.get("entity_types")
    if isinstance(ets, dict):
        # The key is the authoritative name — spread first so a stray `name` in the value can't override it.
        return [{**(v if isinstance(v, dict) else {}), "name": k} for k, v in ets.items()]
    if isinstance(ets, list):
        return [et for et in ets if isinstance(et, dict)]
    return []


def repeated_names(ontology: dict) -> list[str]:
    """An error for each entity type name that one ontology defines more than once."""
    names = [et["name"] for et in _entity_types(ontology) if isinstance(et.get("name"), str)]
    return [f"  - entity_type '{n}' is defined {c} times" for n, c in Counter(names).items() if c > 1]


def repeated_ids(files: list[Path]) -> dict[Path, str]:
    """{file: error} for each file whose ontology id another file has too, or whose `base_uri`
    would give two ontologies the same addresses."""
    by_id: dict[str, list[Path]] = {}
    by_base: dict[str, list[Path]] = {}
    for f in files:
        try:
            data = read(f)
        except Exception:
            continue  # validate_ontology reports it
        ob = data.get("ontology") if isinstance(data, dict) else None
        oid = ob.get("id") if isinstance(ob, dict) else None
        if isinstance(oid, str) and oid:
            by_id.setdefault(oid, []).append(f)
            by_base.setdefault(str(base_of(data, oid)), []).append(f)
    return {
        f: f"  - {what} '{value}' is also in {', '.join(str(o) for o in same if o != f)}"
        for what, found in (("the address", by_base), ("ontology.id", by_id))
        for value, same in found.items() if len(same) > 1 for f in same
    }


def _type_info(ontology: dict) -> dict[str, dict]:
    """Map entity-type name -> {'required': set, 'subtype_of': list} for one ontology."""
    info: dict[str, dict] = {}
    for et in _entity_types(ontology):
        name = et.get("name")
        if not isinstance(name, str) or not name:
            continue
        sch = et.get("schema")
        req = (sch.get("required") if isinstance(sch, dict) else None) or []
        req = req if isinstance(req, list) else []
        sub = et.get("subtype_of") or []
        sub = sub if isinstance(sub, list) else [sub]
        info[name] = {
            # string-only: hashable + fail-closed on malformed YAML (ajv reports the bad type).
            "required": {r for r in req if isinstance(r, str)},
            # Only string parents: keeps `visible.get(p)` / `p in graph` hashable and
            # fail-closed when the YAML is malformed (the schema flags the bad type separately).
            "subtype_of": [s for s in sub if isinstance(s, str)],
        }
    return info


def load_ontology_corpus(ontology_dirs: list[Path]) -> dict[str, dict]:
    """Load every ontology YAML keyed by its id: {id: {'extends': [...], 'types': {name: info}}}."""
    corpus: dict[str, dict] = {}
    for f in ontology_files(ontology_dirs):
        try:
            data = read(f)
        except Exception:
            continue
        if not isinstance(data, dict):
            continue
        ob = data.get("ontology")
        if not isinstance(ob, dict):
            continue
        oid = ob.get("id")
        if not isinstance(oid, str) or not oid:
            continue
        ext = ob.get("extends") or []
        ext = ext if isinstance(ext, list) else [ext]
        corpus[oid] = {
            "extends": [e for e in ext if isinstance(e, str)],
            "types": _type_info(data),
        }
    return corpus


def visible_types(oid: str, corpus: dict[str, dict], _seen: set | None = None) -> dict[str, dict]:
    """Type infos visible to ontology `oid`: its own ∪ those of every ontology it
    transitively `extends`. Own definitions win on a name collision."""
    _seen = _seen if _seen is not None else set()
    if oid in _seen or oid not in corpus:
        return {}
    _seen.add(oid)
    merged: dict[str, dict] = {}
    for parent in corpus[oid]["extends"]:
        merged.update(visible_types(parent, corpus, _seen))
    merged.update(corpus[oid]["types"])
    return merged


def extends_problems(oid: str, corpus: dict[str, dict]) -> tuple[list[str], list[str]]:
    """(errors, warnings) about the `extends` graph above ontology `oid`
    (SPECIFICATION.md 10.8.7): a cycle that runs through it is an error, an id that is
    not in the corpus is a warning."""
    if oid not in corpus:
        return [], []
    warnings = [
        f"  - extends '{parent}', which is not among the ontologies that were read"
        for parent in corpus[oid]["extends"]
        if parent not in corpus
    ]
    # Shortest way back to `oid`, if there is one.
    paths, seen = [[oid]], set()
    while paths:
        path = paths.pop(0)
        for parent in corpus.get(path[-1], {"extends": []})["extends"]:
            if parent == oid:
                return [f"  - extends cycle: {' -> '.join([*path, oid])}"], warnings
            if parent not in seen:
                seen.add(parent)
                paths.append([*path, parent])
    return [], warnings


def load_all(folders: list[Path]) -> tuple[_ontology_check.Ontologies, list[str]]:
    """The ontologies whose relationships can be checked, and why others cannot."""
    loaded = [_ontology_check.load(folder) for folder in folders if folder.is_dir()]
    by_id = {oid: data for ontologies, _, _ in loaded for oid, data in ontologies.by_id.items()}
    return _ontology_check.Ontologies(by_id), [e for _, errors, _ in loaded for e in errors]


def relationship_problems(oid: str, ontologies: _ontology_check.Ontologies) -> tuple[list[str], list[str]]:
    """(errors, warnings) about the relationships and strategies of ontology `oid`. One that the schema refuses
    is not among `ontologies`, and has none."""
    found: tuple[list[str], list[str]] = [], []
    for code, place, message in ontologies.problems(oid) if oid in ontologies.by_id else ():
        if place.startswith(("relationships.", "discovery.")):
            # An ontology that is not there can settle a conflict.
            unsure = code == "relationship-conflict" and not ontologies.is_whole(oid)
            found[unsure or _ontology_check.severity(code, False) == "warning"].append(f"  - {place}: {message}")
    return found


def _subtype_cycles(graph: dict[str, dict]) -> list[str]:
    """Cycle detection over the subtype_of graph via graphlib.TopologicalSorter, which
    reports the ACTUAL cycle nodes (not every type that merely depends on a cycle) and is
    iterative (no recursion limit). Self-edges are handled by the caller."""
    ts: TopologicalSorter = TopologicalSorter()
    for n, info in graph.items():
        preds = [p for p in info.get("subtype_of", []) if p in graph and p != n]
        ts.add(n, *preds)
    try:
        ts.prepare()
    except CycleError as e:
        cycle = e.args[1] if len(e.args) > 1 else []
        return [f"  - subtype_of cycle: {' -> '.join(str(c) for c in cycle)}"]
    return []


def _cyclic_groups(graph: dict[str, dict]) -> list[set[str]]:
    """The groups of types that reach each other through subtype_of. A type that names
    only itself is no group: check_subtype_of reports it."""
    reach: dict[str, set[str]] = {}
    for start in graph:
        seen: set[str] = set()
        todo = [start]
        while todo:
            node = todo.pop()
            for p in graph[node]["subtype_of"]:
                if p in graph and p != node and p not in seen:
                    seen.add(p)
                    todo.append(p)
        reach[start] = seen
    groups: list[set[str]] = []
    for node, seen in reach.items():
        if node in seen and not any(node in g for g in groups):
            groups.append({m for m in seen if node in reach[m]})
    return groups


def check_subtype_of(ontology: dict, visible: dict[str, dict]) -> list[str]:
    """Entity-type subsumption integrity for one ontology, resolved against `visible`
    (its own types ∪ those of every ontology it extends): every `subtype_of` parent must
    resolve to a visible type, no type may be its own subtype, a subtype's `required` set
    must include each parent's (substitutability), and the graph must be acyclic.
    """
    errors: list[str] = []
    local = _type_info(ontology)
    for name, info in local.items():
        for p in info["subtype_of"]:
            if p == name:
                errors.append(f"  - entity_type '{name}': subtype_of cannot reference itself")
                continue
            parent = visible.get(p)
            if parent is None:
                errors.append(
                    f"  - entity_type '{name}': subtype_of parent '{p}' is not a declared "
                    f"entity type in this ontology or any it extends"
                )
                continue
            missing = parent["required"] - info["required"]
            if missing:
                errors.append(
                    f"  - entity_type '{name}': subtype_of '{p}' but its required set is missing "
                    f"parent field(s) {sorted(missing)} (a subtype must require at least the parent's)"
                )
    # Cycle detection over LOCAL types only: a cycle is attributed to the ontology that
    # declares it, not re-reported by every descendant. (extends is one-way, so a cycle
    # cannot span the ancestor boundary; an ancestor-internal cycle fails when the
    # ancestor is itself validated.)
    errors.extend(_subtype_cycles(local))
    return errors


def _misses_field(name: str, parent: str, types: dict[str, dict]) -> bool:
    """Whether `name` lacks a required field of `parent` in this set of types already."""
    return name in types and parent in types and bool(types[parent]["required"] - types[name]["required"])


def check_chain_subtypes(
    ontology: dict, visible: dict[str, dict], parents: list[dict[str, dict]] | None = None
) -> list[str]:
    """`subtype_of` integrity of the chain after this ontology's own types have
    replaced inherited ones (SPECIFICATION.md 10.8.7).

    `check_subtype_of` checks the ontology's own types against their parents. This
    checks the other direction, which only replacement can break: an INHERITED type
    whose parent this ontology defines, and a cycle that runs through one of this
    ontology's types and an inherited one. A problem that lies wholly in the
    ancestors is theirs, and is reported when they are validated.

    `parents` holds the types that each extended ontology sees by itself. With two
    or more, one parent can replace a type that a subtype from another parent builds
    on. Each parent is right alone, so this ontology reports it.
    """
    errors: list[str] = []
    local = _type_info(ontology)
    for name, info in visible.items():
        if name in local:
            continue
        for p in info["subtype_of"]:
            if p not in local:
                missing = visible[p]["required"] - info["required"] if p in visible else set()
                if missing and parents and not any(_misses_field(name, p, types) for types in parents):
                    errors.append(
                        f"  - the extended ontologies do not fit together: inherited subtype "
                        f"'{name}' does not require field(s) {sorted(missing)} of the '{p}' that is "
                        f"read last (a subtype must require at least the parent's)"
                    )
                continue
            missing = local[p]["required"] - info["required"]
            if missing:
                errors.append(
                    f"  - entity_type '{p}': replaces an inherited type, and the inherited "
                    f"subtype '{name}' does not require its field(s) {sorted(missing)} "
                    f"(a subtype must require at least the parent's)"
                )
    # A cycle wholly inside `local` is reported by check_subtype_of.
    if not _subtype_cycles(local):
        # A group that one parent has by itself is that parent's to report.
        inherited = [g for types in parents or [] for g in _cyclic_groups(types)]
        for group in _cyclic_groups(visible):
            if group & local.keys() or (parents and not any(group <= g for g in inherited)):
                for line in _subtype_cycles({n: visible[n] for n in group}):
                    errors.append(line.replace("subtype_of cycle:", "subtype_of cycle across the extends chain:"))
    return errors


def validate_ontology(
    ontology_path: Path, schema_path: Path, corpus: dict[str, dict], ontologies: _ontology_check.Ontologies,
    unusable: list[str],
) -> list[str]:
    """Validate a single ontology file against the schema (ajv), subsumption integrity, and
    what its relationships state. `unusable` says why that is not known for some files."""
    errors = []
    try:
        ontology = read(ontology_path)
        errors.extend(_ajv_validate(ontology, schema_path))
        errors.extend(repeated_names(ontology))
        ob = ontology.get("ontology") if isinstance(ontology, dict) else None
        oid = ob.get("id") if isinstance(ob, dict) else None
        visible = visible_types(oid, corpus) if isinstance(oid, str) and oid else _type_info(ontology)
        errors.extend(check_subtype_of(ontology, visible))
        extends = corpus[oid]["extends"] if isinstance(oid, str) and oid in corpus else []
        errors.extend(check_chain_subtypes(ontology, visible, [visible_types(p, corpus) for p in extends]))
        if isinstance(oid, str):
            found, warnings = extends_problems(oid, corpus)
            errors.extend(found)
            found, more = relationship_problems(oid, ontologies)
            errors.extend(found)
            warnings.extend(more)
            if oid not in ontologies.by_id and not errors:
                reasons = [e.removeprefix(f"{ontology_path}: ") for e in unusable if e.startswith(f"{ontology_path}: ")]
                warnings.append(f"  - its relationships were not checked: {'; '.join(reasons)}")
            for line in warnings:
                print(f"WARNING: {ontology_path.name}:{line.removeprefix('  -')}", file=sys.stderr)
    except yaml.YAMLError as e:
        errors.append(f"  - YAML parse error: {e}")
    except Exception as e:
        errors.append(f"  - Unexpected error: {e}")
    return errors


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Validate ontology YAML files against the schema and subtype_of integrity."
    )
    parser.add_argument(
        "--path",
        type=Path,
        default=None,
        help=(
            "Directory containing *.ontology.yaml files to validate (e.g. a checked-out "
            "ontologies repo, or MIF's own vendored public/ontologies/ after "
            "vendor-ontologies.py runs). Defaults to this repo's own ontologies/ and "
            "ontologies/examples/, which no longer exist here since ontology content "
            "moved to the ontologies repo (ADR-018) -- pass --path explicitly instead "
            "of relying on the default."
        ),
    )
    args = parser.parse_args()

    repo_root = Path(__file__).parent.parent
    schema_path = repo_root / "schema" / "ontology" / "ontology.schema.json"
    if args.path:
        ontology_dirs = [args.path]
    else:
        ontology_dirs = [
            repo_root / "ontologies",
            repo_root / "ontologies" / "examples",
        ]

    if not schema_path.exists():
        print(f"ERROR: Schema not found: {schema_path}")
        sys.exit(1)

    corpus = load_ontology_corpus(ontology_dirs)
    ontologies, unusable = load_all(ontology_dirs)
    all_errors = {}
    files = ontology_files(ontology_dirs)
    total_files = len(files)
    same_id = repeated_ids(files)

    for ontology_file in files:
        errors = validate_ontology(ontology_file, schema_path, corpus, ontologies, unusable)
        if ontology_file in same_id:
            errors.append(same_id[ontology_file])
        if errors:
            try:
                rel_path = ontology_file.relative_to(repo_root)
            except ValueError:
                rel_path = ontology_file
            all_errors[str(rel_path)] = errors

    if total_files == 0:
        # Fail closed: a silent "0 files, 0 errors" pass is indistinguishable
        # from a real clean corpus and has already caused a real incident
        # (this script kept reporting success after ontologies/ was removed
        # from this repo per ADR-018, when it should have said "nothing to
        # check"). Never let an empty scan look identical to a passing one.
        searched = ", ".join(str(d) for d in ontology_dirs)
        print(f"ERROR: no *.ontology.yaml files found under: {searched}")
        print("Pass --path <dir> to point at the corpus to validate.")
        sys.exit(1)

    if all_errors:
        print("Ontology validation FAILED:")
        for file_path, errors in all_errors.items():
            print(f"\n{file_path}:")
            for error in errors:
                print(error)
        sys.exit(1)
    else:
        print("All ontology files validated successfully.")
        sys.exit(0)


if __name__ == "__main__":
    main()
