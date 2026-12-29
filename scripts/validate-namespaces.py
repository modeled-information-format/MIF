#!/usr/bin/env python3
"""List the namespaces that memories use, next to their declared ontologies.

This script reports no errors today: every finding is accepted, and it always exits
with 0, so do not use this script as a check. It does not follow `extends`.
A memory's `_semantic` matches an ontology's `semantic`, and not the other way round
(SPECIFICATION.md 4.3, 10.2 and 10.8.7).
"""

import argparse
import re
import sys
from pathlib import Path

import yaml

from _ontology_files import ontology_files


FRONTMATTER_PATTERN = re.compile(r"^---\n(.*?)\n---", re.DOTALL)


def load_yaml(yaml_path: Path) -> dict:
    """Load YAML file."""
    with open(yaml_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def extract_frontmatter(memory_path: Path) -> dict | None:
    """Extract YAML frontmatter from a memory file."""
    content = memory_path.read_text(encoding="utf-8")
    match = FRONTMATTER_PATTERN.match(content)
    if not match:
        return None
    try:
        return yaml.safe_load(match.group(1))
    except (yaml.YAMLError, ValueError):  # ValueError: an impossible date
        return None


def get_ontology_namespaces(ontology: dict) -> set[str]:
    """Extract all valid namespace paths from an ontology."""
    namespaces = set()

    def traverse_namespaces(ns_dict: dict, prefix: str = ""):
        for name, config in ns_dict.items():
            path = f"{prefix}{name}" if prefix else name
            namespaces.add(path)
            if isinstance(config, dict):
                traverse_namespaces(config.get("children") or {}, f"{path}/")

    traverse_namespaces(ontology.get("namespaces") or {})

    return namespaces


def load_all_ontologies(ontology_dirs: list[Path]) -> dict[str, set[str]]:
    """Load all ontologies and their namespaces."""
    ontologies = {}

    for ontology_file in ontology_files(ontology_dirs):
        try:
            data = load_yaml(ontology_file)
            ontology_id = data.get("ontology", {}).get("id", "")
            if ontology_id:
                ontologies[ontology_id] = get_ontology_namespaces(data)
        except Exception as exc:
            print(f"warning: {ontology_file} was not read: {exc}", file=sys.stderr)

    return ontologies


def used_namespace(memory_path: Path) -> str:
    """The namespace that a memory names, or an empty text."""
    frontmatter = extract_frontmatter(memory_path)
    namespace = frontmatter.get("namespace") if isinstance(frontmatter, dict) else None
    return namespace if isinstance(namespace, str) else ""


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="List the namespaces of MIF's own memory examples that no ontology declares."
    )
    parser.add_argument(
        "--path",
        type=Path,
        default=None,
        help=(
            "Directory containing *.ontology.yaml files to check memory namespaces "
            "against (e.g. a checked-out ontologies repo, or MIF's own vendored "
            "public/ontologies/ after vendor-ontologies.py runs). Defaults to this "
            "repo's own ontologies/ and ontologies/examples/, which no longer exist "
            "here since ontology content moved to the ontologies repo (ADR-018) -- "
            "pass --path explicitly, or this check has nothing to validate against."
        ),
    )
    args = parser.parse_args()

    repo_root = Path(__file__).parent.parent
    if args.path:
        ontology_dirs = [args.path]
    else:
        ontology_dirs = [
            repo_root / "ontologies",
            repo_root / "ontologies" / "examples",
        ]
    memory_dirs = [
        repo_root / "examples",
        repo_root / "profiles" / "ai-memory" / "examples",
        repo_root / "docs" / "examples" / "memories",
    ]
    reserved = {"index.md", "log.md"}

    # Load all ontologies
    ontologies = load_all_ontologies(ontology_dirs)

    if not ontologies:
        # Never claim success when there was nothing to check against (ADR-018).
        searched = ", ".join(str(d) for d in ontology_dirs)
        print(f"No ontology definitions found under: {searched}")
        print("Pass --path <dir> to check memory namespaces against a real corpus.")
        return

    declared = set().union(*ontologies.values())
    undeclared: dict[str, list[str]] = {}
    count = 0
    for memory_dir in memory_dirs:
        for memory_file in sorted(memory_dir.rglob("*.md")):
            if memory_file.name in reserved:
                continue
            namespace = used_namespace(memory_file)
            if not namespace:
                continue
            count += 1
            # Some ontologies declare a name without its underscore.
            if namespace not in declared and namespace.lstrip("_") not in declared:
                undeclared.setdefault(namespace, []).append(str(memory_file.relative_to(repo_root)))

    print(f"Read {count} memories with a namespace, and {len(ontologies)} ontologies.")
    print(f"Namespaces that no ontology declares, which is allowed: {len(undeclared)}")
    for namespace, files in sorted(undeclared.items()):
        print(f"  {namespace} ({', '.join(files)})")


if __name__ == "__main__":
    main()
