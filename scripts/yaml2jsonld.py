#!/usr/bin/env python3
"""
YAML to JSON-LD Converter for MIF Ontologies

Converts ontology YAML files to JSON-LD format using the MIF context.
Generates semantic web compatible output for interoperability.

Usage:
    python yaml2jsonld.py <input.yaml> [output.jsonld]
    python yaml2jsonld.py --all  # Convert all ontologies in ontologies/

    python yaml2jsonld.py --context <input.yaml> [output.context.jsonld]

--context makes the JSON-LD context of the ontology instead, which its concepts name
(mif_convert.py --ontologies).

A key that the JSON-LD has no place for is dropped, with a warning on standard error that
names it. With --strict such a file is an error, and is not written.
"""

import argparse
import json
import sys
from datetime import date, datetime
from functools import cache
from pathlib import Path
from typing import Any, Dict, Iterable, Optional
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from _ontology_addresses import CORE_RELATIONSHIPS, ENTITY_TERMS, MIF, Addresses, own_attributes  # noqa: E402  (local modules, path set above)
    from _ontology_context import Contexts  # noqa: E402
    from _ontology_files import ontology_files, read  # noqa: E402
except ImportError as exc:
    advice = "Install PyYAML with: pip install pyyaml" if exc.name == "yaml" else "The other files of scripts/ have to be beside it"
    print(f"Error: {exc}. {advice}", file=sys.stderr)
    sys.exit(1)


# The keys that the functions below carry. lost_keys() names any other one. What is under
# `schema`, `fields`, `metadata`, `phrases`, `content_patterns` and `file_patterns` is carried whole.
CARRIED = {
    "ontology": {"id", "version", "description", "schema_url", "base_uri", "extends"},
    "namespaces": {"description", "type_hint", "replaces", "children"},
    "entity_types": {
        "name", "base", "description", "aliases", "exemplars", "negative_examples", "traits",
        "subtype_of", "schema", "mappings",
    },
    "traits": {"description", "extends", "fields", "requires"},
    "relationships": {"description", "from", "to", "symmetric", "inverse", "weight", "metadata", "phrases", "mappings"},
    "discovery": {"enabled", "confidence_threshold", "content_patterns", "file_patterns", "patterns", "description", "strategies"},
}
STRATEGY_KEYS = {"name", "description", "start", "follow"}
FOLLOW_KEYS = {"type", "direction"}
PATTERN_KEYS = {"content_pattern", "file_pattern", "suggest_entity", "suggest_namespace"}


def get_context_path() -> Path:
    """Get path to the JSON-LD context file."""
    script_dir = Path(__file__).parent
    return script_dir.parent / "schema" / "ontology" / "ontology.context.jsonld"


def load_context() -> Dict[str, Any]:
    """Load the JSON-LD context."""
    context_path = get_context_path()
    if not context_path.exists():
        raise FileNotFoundError(f"Context file not found: {context_path}")

    with open(context_path, encoding="utf-8") as f:
        return json.load(f)


def transform_namespace(ns_name: str, ns_data: Dict[str, Any], parent_path: str = "") -> Dict[str, Any]:
    """Transform a namespace to JSON-LD format."""
    full_path = f"{parent_path}/{ns_name}" if parent_path else ns_name

    result = {
        "@id": f"mif:namespace/{full_path}",
        "@type": "mif:Namespace",
        "name": ns_name,
    }

    if isinstance(ns_data, str):
        result["description"] = ns_data
    elif isinstance(ns_data, dict):
        if "description" in ns_data:
            result["description"] = ns_data["description"]
        if "type_hint" in ns_data:
            result["type_hint"] = ns_data["type_hint"]
        if "replaces" in ns_data:
            result["replaces"] = f"mif:namespace/{ns_data['replaces']}"

        # Handle children (hierarchical namespaces)
        if "children" in ns_data and isinstance(ns_data["children"], dict):
            result["children"] = {
                child_name: transform_namespace(child_name, child_data, full_path)
                for child_name, child_data in ns_data["children"].items()
            }

    return result


def _ids(data: Dict[str, Any], key: str, prefix: str) -> list:
    """The list under `key` as identifiers. An empty key counts as an empty list."""
    names = data.get(key) or []
    if not isinstance(names, list):
        raise ValueError(f"{key} must be a list, not {names!r}")
    return [f"{prefix}/{name}" for name in names]


def transform_entity_type(et_data: Dict[str, Any]) -> Dict[str, Any]:
    """Transform an entity type to JSON-LD format."""
    name = et_data.get("name", "unknown")

    result = {
        "@id": f"mif:entityType/{name}",
        "@type": "mif:EntityType",
        "name": name,
        "base": et_data.get("base", "semantic"),
    }

    if "description" in et_data:
        result["description"] = et_data["description"]
    if "aliases" in et_data:
        result["aliases"] = et_data["aliases"]
    if "exemplars" in et_data:
        result["exemplars"] = et_data["exemplars"]
    if "negative_examples" in et_data:
        result["negative_examples"] = et_data["negative_examples"]
    if "traits" in et_data:
        result["traits"] = _ids(et_data, "traits", "mif:trait")
    if "subtype_of" in et_data:
        sub = et_data["subtype_of"]
        if isinstance(sub, list):
            # Map string parents to entity-type @ids; pass any non-string item through
            # unchanged so malformed input SURFACES in the projection rather than being
            # silently dropped (validate-ontologies.py / the schema are the gate).
            result["subtype_of"] = [f"mif:entityType/{s}" if isinstance(s, str) else s for s in sub]
        else:
            result["subtype_of"] = sub
    if "schema" in et_data:
        result["schema"] = et_data["schema"]
    if "mappings" in et_data:
        result["mappings"] = et_data["mappings"]

    return result


def transform_trait(trait_name: str, trait_data: Dict[str, Any]) -> Dict[str, Any]:
    """Transform a trait to JSON-LD format."""
    trait_data = trait_data or {}  # a name without content
    result = {
        "@id": f"mif:trait/{trait_name}",
        "@type": "mif:Trait",
        "name": trait_name,
    }

    if "description" in trait_data:
        result["description"] = trait_data["description"]
    if parents := _ids(trait_data, "extends", "mif:trait"):
        result["extends"] = parents
    if "fields" in trait_data:
        result["fields"] = trait_data["fields"]
    if "requires" in trait_data:
        result["requires"] = trait_data["requires"]

    return result


def transform_relationship(rel_name: str, rel_data: Dict[str, Any], address: str) -> Dict[str, Any]:
    """Transform a relationship to JSON-LD format. `address` is what names it in RDF."""
    rel_data = rel_data or {}  # a name without content
    result = {
        "@id": address,
        "@type": "mif:Relationship",
        "name": rel_name,
    }

    if "description" in rel_data:
        result["description"] = rel_data["description"]
    if "from" in rel_data:
        result["from"] = _ids(rel_data, "from", "mif:entityType")
    if "to" in rel_data:
        result["to"] = _ids(rel_data, "to", "mif:entityType")
    if "symmetric" in rel_data:
        result["symmetric"] = rel_data["symmetric"]
    if "inverse" in rel_data:
        result["inverse"] = rel_data["inverse"]
    if "weight" in rel_data:
        result["weight"] = rel_data["weight"]
    if "metadata" in rel_data:
        result["metadata"] = rel_data["metadata"]
    if "phrases" in rel_data:
        result["phrases"] = rel_data["phrases"]
    if "mappings" in rel_data:
        result["mappings"] = rel_data["mappings"]

    return result


def transform_attributes(yaml_data: Dict[str, Any], addresses: Dict[str, str]) -> Dict[str, Any]:
    """The attributes that the ontology itself defines, by name, each with its address and the
    matches of all its definitions. A field that every entity has is a MIF term, so it is there
    only for its matches."""
    result: Dict[str, Any] = {}
    for name, definition in own_attributes(yaml_data):
        found = definition.get("mappings") if isinstance(definition, dict) else None
        if name in ENTITY_TERMS and not found:
            continue
        node = result.setdefault(name, {"@id": addresses[name], "@type": "mif:Attribute", "name": name})
        for match, terms in (found or {}).items():
            known = node.setdefault("mappings", {}).setdefault(match, [])
            known.extend(term for term in terms if term not in known)
    return result


def transform_discovery_pattern(pattern: Dict[str, Any], index: int, ontology_id: str = "") -> Dict[str, Any]:
    """Transform a discovery pattern to JSON-LD format. With `ontology_id`, the
    identifier is different from that of a pattern in another ontology."""
    result = {
        "@id": "/".join(["mif:pattern", *([ontology_id] if ontology_id else []), str(index)]),
        "@type": "mif:DiscoveryPattern",
    }

    if "content_pattern" in pattern:
        result["content_pattern"] = pattern["content_pattern"]
    if "file_pattern" in pattern:
        result["file_pattern"] = pattern["file_pattern"]
    if "suggest_entity" in pattern:
        result["suggest_entity"] = f"mif:entityType/{pattern['suggest_entity']}"
    if "suggest_namespace" in pattern:
        result["suggest_namespace"] = pattern["suggest_namespace"]

    return result


def transform_strategy(strategy: Dict[str, Any], addresses: Dict[str, str]) -> Dict[str, Any]:
    """Transform a discovery strategy to JSON-LD format. Each entry of `follow` states its
    direction, and the last entry of a type holds. A type that nothing defines gets an address
    that says so."""
    result = {key: strategy[key] for key in ("name", "description") if key in strategy}
    if "start" in strategy:
        result["start"] = f"mif:entityType/{strategy['start']}"
    known = {**addresses, **CORE_RELATIONSHIPS}
    follow = strategy.get("follow") or []
    if not isinstance(follow, list):
        raise ValueError(f"follow must be a list, not {follow!r}")
    entries = {one["type"]: one for one in (one if isinstance(one, dict) else {"type": one} for one in follow)}
    result["follow"] = [
        {"type": known.get(one["type"], f"{MIF}undefined/{quote(str(one['type']), safe='')}"), "direction": one.get("direction", "either")}
        for one in entries.values()
    ]
    return result


def yaml_to_jsonld(yaml_data: Dict[str, Any], others: Optional[Dict[str, Dict[str, Any]]] = None) -> Dict[str, Any]:
    """Convert YAML ontology data to JSON-LD format. `others` holds the ontologies that this one
    extends, by id: what it inherits from them keeps its address there."""
    context = load_context()

    # An empty section counts as absent.
    sections = ("namespaces", "entity_types", "traits", "relationships", "discovery")
    yaml_data = {k: v for k, v in yaml_data.items() if v is not None or k not in sections}

    # Build the JSON-LD document
    jsonld = {
        "@context": context["@context"],
    }

    # Transform ontology metadata
    ont_data = yaml_data.get("ontology", yaml_data)
    jsonld["@id"] = f"mif:ontology/{ont_data.get('id', 'unknown')}"
    jsonld["@type"] = "mif:Ontology"

    if "id" in ont_data:
        jsonld["identifier"] = ont_data["id"]
    if "version" in ont_data:
        jsonld["version"] = str(ont_data["version"])
    if "description" in ont_data:
        jsonld["description"] = ont_data["description"]
    if "schema_url" in ont_data:
        jsonld["schema_url"] = ont_data["schema_url"]
    if "base_uri" in ont_data:
        jsonld["base_uri"] = ont_data["base_uri"]
    if parents := _ids(ont_data, "extends", "mif:ontology"):
        jsonld["extends"] = parents

    # Transform namespaces
    if "namespaces" in yaml_data:
        jsonld["namespaces"] = {
            ns_name: transform_namespace(ns_name, ns_data)
            for ns_name, ns_data in yaml_data["namespaces"].items()
        }

    # Transform entity types
    entity_types = yaml_data.get("entity_types", [])
    if isinstance(entity_types, dict):
        entity_types = [{**(v or {}), "name": k} for k, v in entity_types.items()]
    if entity_types:
        jsonld["entity_types"] = [
            transform_entity_type(et) for et in entity_types
        ]

    # Name the attributes, which the JSON Schemas above only hold as text
    oid = str(ont_data.get("id", "unknown"))
    addresses = Addresses({**(others or {}), oid: yaml_data})
    if attributes := transform_attributes(yaml_data, addresses.attributes(oid)):
        jsonld["attributes"] = attributes

    # Transform traits
    if "traits" in yaml_data:
        jsonld["traits"] = {
            trait_name: transform_trait(trait_name, trait_data)
            for trait_name, trait_data in yaml_data["traits"].items()
        }

    # Transform relationships
    if "relationships" in yaml_data:
        relationship_addresses = addresses.relationships(oid)
        jsonld["relationships"] = {
            rel_name: transform_relationship(rel_name, rel_data, relationship_addresses[rel_name])
            for rel_name, rel_data in yaml_data["relationships"].items()
        }

    # Transform discovery config
    if "discovery" in yaml_data:
        discovery = yaml_data["discovery"]
        jsonld["discovery"] = {
            "enabled": discovery.get("enabled", False),
            "confidence_threshold": discovery.get("confidence_threshold", 0.8),
        }
        if discovery.get("strategies") is not None:
            known = addresses.relationships(oid)
            jsonld["discovery"]["strategies"] = [transform_strategy(one, known) for one in discovery["strategies"]]
        for key in ("description", "content_patterns", "file_patterns"):
            if discovery.get(key) is not None:
                jsonld["discovery"][key] = discovery[key]
        if discovery.get("patterns") is not None:
            jsonld["discovery"]["patterns"] = [
                transform_discovery_pattern(p, i, str(ont_data.get("id") or ""))
                for i, p in enumerate(discovery["patterns"])
            ]

    return jsonld


def lost_keys(yaml_data: Dict[str, Any]) -> list[tuple[str, str, str]]:
    """Each key that yaml_to_jsonld() has no place for, as (section, name of the entry, key).
    The name is empty for a key of the section itself, and both are for a top-level key."""
    lost: list[tuple[str, str, str]] = []

    def look(section: str, name: str, entry: Any, known: set[str]) -> None:
        if isinstance(entry, dict):
            lost.extend((section, name, str(key)) for key in entry if key not in known)

    sections = CARRIED.keys()
    if "ontology" in yaml_data:
        look("", "", yaml_data, sections)
        look("ontology", "", yaml_data["ontology"], CARRIED["ontology"])
    else:  # the metadata is at the top
        look("", "", yaml_data, sections | CARRIED["ontology"])

    def look_at_namespaces(tree: Any, above: str = "") -> None:
        for name, entry in tree.items():
            look("namespaces", above + name, entry, CARRIED["namespaces"])
            if entry is not None and not isinstance(entry, (str, dict)):
                lost.append(("namespaces", above, name))
            children = entry.get("children") if isinstance(entry, dict) else None
            if isinstance(children, dict):
                look_at_namespaces(children, f"{above}{name}/")
            elif children is not None:
                lost.append(("namespaces", above + name, "children"))

    look_at_namespaces(yaml_data.get("namespaces") or {})
    types = yaml_data.get("entity_types") or []
    for name, entry in types.items() if isinstance(types, dict) else ((t.get("name", "unknown"), t) for t in types):
        look("entity_types", name, entry, CARRIED["entity_types"])
    for section in ("traits", "relationships"):
        for name, entry in (yaml_data.get(section) or {}).items():
            look(section, name, entry, CARRIED[section])
    discovery = yaml_data.get("discovery") or {}
    look("discovery", "", discovery, CARRIED["discovery"])
    for i, pattern in enumerate(discovery.get("patterns") or []):
        look("discovery", f"patterns[{i}]", pattern, PATTERN_KEYS)
    for i, strategy in enumerate(discovery.get("strategies") or []):
        look("discovery", f"strategies[{i}]", strategy, STRATEGY_KEYS)
        for j, one in enumerate(strategy.get("follow") or []):
            look("discovery", f"strategies[{i}].follow[{j}]", one, FOLLOW_KEYS)
    return lost


def _lost_messages(lost: list[tuple[str, str, str]]) -> list[str]:
    """One text for each key and section, with the entries that have it."""
    entries: Dict[tuple[str, str], list[str]] = {}
    for section, name, key in lost:
        entries.setdefault((section, key), []).append(name)
    return [
        f"the key '{key}'"
        + (f" of {section}" if section else "")
        + (f" ({', '.join(filter(None, names))})" if any(names) else "")
        for (section, key), names in entries.items()
    ]


def _date_text(value: Any) -> str:
    """An unquoted date in YAML as ISO 8601 text."""
    if isinstance(value, datetime):
        return value.isoformat().replace("+00:00", "Z")
    if isinstance(value, date):
        return value.isoformat()
    raise TypeError(f"{value!r} has no form in JSON")


@cache
def _read_once(path: Path, _changed: int) -> Any:
    try:
        return read(path)
    except Exception:  # whoever converts this file gets the message
        return None


def _others(files: Iterable[Path]) -> Dict[str, Dict[str, Any]]:
    """The content of ontology files, by id. One that comes later replaces an earlier one."""
    found = {}
    for path in files:
        data = _read_once(path, path.stat().st_mtime_ns)
        meta = data.get("ontology") if isinstance(data, dict) else None
        if isinstance(meta, dict) and isinstance(meta.get("id"), str):
            found[meta["id"]] = data
    return found


def convert_file(
    input_path: Path, output_path: Optional[Path] = None, strict: bool = False,
    ontologies: Path | Iterable[Path] | None = None,
    context: bool = False,
) -> Path:
    """Convert a single YAML file to JSON-LD. A key that would be lost gives a warning on
    standard error, and so does an ontology that it extends and that is not there. With `strict`
    they raise ValueError, and nothing is written.

    The ontologies that it extends are looked for beside the file, and in the folder or folders
    `ontologies` with their subfolders.

    With `context`, the file is the context of the ontology. It loses no key, but a name that
    JSON-LD cannot use has no term in it, which is reported in the same way."""
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    # Default output path
    if output_path is None:
        output_path = input_path.with_suffix(".jsonld")
        if context:
            output_path = input_path.with_name(f"{input_path.stem.removesuffix('.ontology')}.context.jsonld")

    # Load YAML
    yaml_data = read(Path(input_path))

    if not yaml_data:
        raise ValueError(f"Empty or invalid YAML file: {input_path}")

    lost = [] if context else _lost_messages(lost_keys(yaml_data))
    # Beside the file last, so that a version folder uses its own version of the others.
    folders = [ontologies] if isinstance(ontologies, Path) else list(ontologies or [])
    others = _others([*(path for folder in folders for path in ontology_files([folder])), *sorted(input_path.parent.glob("*.ontology.yaml"))])
    meta = yaml_data.get("ontology", yaml_data)
    oid = str(meta.get("id", "unknown"))
    contexts = Contexts({**others, oid: yaml_data})
    absent = contexts.addresses.missing(oid)
    if context:
        lost = [f"the name of the {what}" for what in contexts.unusable(oid)]
    if (lost or absent) and strict:
        raise ValueError("; ".join([
            *([f"JSON-LD has no place for {', '.join(lost)}"] if lost else []),
            *([f"it extends {', '.join(absent)}, which was not found"] if absent else []),
        ]))

    # Convert to JSON-LD
    jsonld_data = contexts.context(oid) if context else yaml_to_jsonld(yaml_data, others)

    # Make the whole text first: a failure must not leave half a file.
    text = json.dumps(jsonld_data, indent=2, allow_nan=False, default=_date_text)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(text)
    for what in lost:
        print(f"warning: {input_path}: {what} was dropped; JSON-LD has no place for it", file=sys.stderr)
    if absent:
        print(
            f"warning: {input_path}: it extends {', '.join(absent)}, which was not found, so what it "
            "inherits from there may have the wrong address; name the folder with --ontologies",
            file=sys.stderr,
        )

    return output_path


def convert_all_ontologies(ontologies_dir: Path | None = None) -> list:
    """Convert all ontology YAML files under `ontologies_dir` (default: this repo's
    own ontologies/, which no longer exists since ontology content moved to the
    ontologies repo -- ADR-018). Returns the files that were written."""
    return _convert_all(ontologies_dir)[0]


def _convert_all(
    ontologies_dir: Path | None = None, strict: bool = False, ontologies: Path | None = None,
    context: bool = False,
) -> tuple[list, int]:
    """(written files, number of failures). A missing folder counts as a failure. Parents are
    looked for in the folder itself, and in `ontologies`."""
    if ontologies_dir is None:
        script_dir = Path(__file__).parent
        ontologies_dir = script_dir.parent / "ontologies"

    if not ontologies_dir.exists():
        print(f"Ontologies directory not found: {ontologies_dir}", file=sys.stderr)
        return [], 1

    folders = [*([ontologies] if ontologies else []), ontologies_dir]
    converted = []
    failed = 0

    # Find all .ontology.yaml files
    for yaml_file in ontologies_dir.rglob("*.ontology.yaml"):
        try:
            output_path = convert_file(yaml_file, strict=strict, ontologies=folders, context=context)
            print(f"Converted: {yaml_file.name} -> {output_path.name}")
            converted.append(output_path)
        except Exception as e:
            print(f"Error converting {yaml_file}: {e}", file=sys.stderr)
            failed += 1

    return converted, failed


def main():
    parser = argparse.ArgumentParser(
        description="Convert MIF ontology YAML files to JSON-LD"
    )
    parser.add_argument(
        "input",
        nargs="?",
        help="Input YAML file path"
    )
    parser.add_argument(
        "output",
        nargs="?",
        help="Output JSON-LD file path (default: same name with .jsonld extension)"
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Convert all ontology files under --path (default: ontologies/, which no longer exists here -- ADR-018)"
    )
    parser.add_argument(
        "--path",
        type=Path,
        default=None,
        help="Directory to convert all *.ontology.yaml files from, used with --all"
    )

    parser.add_argument(
        "--context",
        action="store_true",
        help="Make the JSON-LD context of the ontology, which its concepts name, in place of the ontology itself"
    )
    parser.add_argument(
        "--ontologies",
        type=Path,
        default=None,
        help="Folder with the ontologies that the input extends (always read as well: the folder of the input without subfolders, or with --all the folder of --path)"
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Do not write a file that would lose a key, or that extends an ontology that is not found, and exit 1. Without it, these give a warning"
    )

    args = parser.parse_args()

    if args.all:
        converted, failed = _convert_all(args.path, args.strict, args.ontologies, args.context)
        print(f"\nConverted {len(converted)} files")
        sys.exit(1 if failed or not converted else 0)

    if not args.input:
        parser.print_help()
        sys.exit(1)

    input_path = Path(args.input)
    output_path = Path(args.output) if args.output else None

    try:
        result = convert_file(input_path, output_path, args.strict, args.ontologies, args.context)
        print(f"Created: {result}")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
