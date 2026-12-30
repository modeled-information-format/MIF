#!/usr/bin/env python3
"""MIF 1.x Markdown <-> JSON-LD converter (markdown is canonical).

Per the 1.x specification:

- The ``.md`` concept file is the source of truth (Invariant 2).
- JSON-LD is a *derived* projection, reproducible by running this converter
  (Invariant 2) and lossless on a ``markdown -> json-ld -> markdown`` round
  trip for all conformance-level data (Invariant 4).

A 1.x concept file has YAML frontmatter with at least ``type``, ``id`` and
``created`` and a markdown body. Typed relationships are authoritative in the
frontmatter ``relationships`` array and mirrored in the body as OKF-legible
``## Relationships`` markdown links (Invariant 3); see ``okf_validate.py`` for
the synchronization check.

Usage::

    python mif_convert.py to-jsonld <concept.md> [out.jsonld]
    python mif_convert.py to-markdown <concept.jsonld> [out.md]
    python mif_convert.py roundtrip <bundle-dir> [bundle-dir ...]
    python mif_convert.py emit-jsonld <bundle-dir> --out-dir jsonld [--ontologies <folder>]

With ``--ontologies``, a concept also names the JSON-LD context of its ontology, so that its
attributes and relationships reach RDF. ``yaml2jsonld.py --context`` makes that file. An
attribute or relationship that the ontology does not define gives a warning, or an error with ``--strict``.

A top-level key that is not a MIF field is not carried into the output.
``to-jsonld``, ``to-markdown`` and ``emit-jsonld`` print a warning on standard
error that names each such key. With ``--strict`` they exit 1 instead and
write nothing. Data that MIF does not define belongs under ``extensions``,
which is carried through unchanged.

``to-markdown`` treats other data that Markdown cannot hold in the same way: a
class in ``@type``, an entry in ``@context``, and a ``description`` or
``timestamp`` that differs from the field it mirrors.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Hashable
from datetime import date, datetime
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover - environment guard
    print("Error: PyYAML required. Install with: pip install pyyaml", file=sys.stderr)
    sys.exit(1)

CONTEXT_URL = "https://mif-spec.dev/schema/context.jsonld"
FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---\n?(.*)$", re.DOTALL)
# Blank lines before the first text. Its indentation is kept: it can start a code block.
LEADING_BLANK_RE = re.compile(r"\A(?:[ \t]*\r?\n)+")
RESERVED_FILENAMES = {"index.md", "log.md"}
# The MIF context, also of one version or at the project's old address.
MIF_CONTEXT_RE = re.compile(
    r"^https?://(?:mif-spec\.dev|modeled-information-format\.github\.io/MIF)/schema/(?:[^/]+/)?context\.jsonld$"
)


def bundle_namespaces(bundle: Path) -> dict[str, str]:
    """Read bundle/.mif/config.yaml's `namespaces` map, if present (schema/
    relationship-types-config.schema.json). Best-effort: an absent or
    malformed file yields {} -- okf_validate.py is the enforcement point for
    config.yaml's correctness; this just needs a mapping to merge into
    @context, or nothing to merge if there isn't one.

    Raises ValueError for a prefix or an address that is not text, because the
    projection would not be valid JSON-LD."""
    config_path = bundle / ".mif" / "config.yaml"
    try:
        config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except (OSError, ValueError, yaml.YAMLError):  # ValueError: not UTF-8, or an impossible date
        return {}
    if not isinstance(config, dict):
        return {}
    namespaces = config.get("namespaces", {})
    if not isinstance(namespaces, dict):
        return {}
    for prefix, address in namespaces.items():
        if not isinstance(prefix, str) or not isinstance(address, str):
            raise ValueError(f"{config_path}: the namespace {prefix!r}: {address!r} is not text")
    return namespaces


# Canonical frontmatter key order for deterministic, lossless serialization.
FRONTMATTER_ORDER = [
    "id",
    "type",
    "memoryType",
    "created",
    "modified",
    "namespace",
    "title",
    "summary",
    "properties",
    "compressedAt",
    "tags",
    "aliases",
    "temporal",
    "provenance",
    "embedding",
    "relationships",
    "citations",
    "documents",
    "entities",
    "ontology",
    "entity",
    "extensions",
]


# Frontmatter keys copied unchanged into JSON-LD, and back. ``id`` and ``type``
# are carried as ``@id`` and ``conceptType``.
PASSTHROUGH_KEYS = [key for key in FRONTMATTER_ORDER if key not in ("id", "type")]

# Top-level JSON-LD keys this converter writes or reads, beside the
# passthrough keys. ``timestamp`` and ``description`` are mirrors that
# md_to_jsonld() derives from ``modified``/``created`` and ``summary``.
JSONLD_KEYS = {"@context", "@id", "@type", "conceptType", "timestamp", "description", "content"}


def unknown_frontmatter_keys(frontmatter: dict) -> list[str]:
    """Top-level frontmatter keys md_to_jsonld() does not carry, in file order."""
    return [str(key) for key in frontmatter if key not in FRONTMATTER_ORDER]


def unknown_jsonld_keys(jsonld: dict) -> list[str]:
    """Top-level JSON-LD keys jsonld_to_md() does not carry, in file order."""
    return [
        str(key)
        for key in jsonld
        if key not in JSONLD_KEYS and key not in PASSTHROUGH_KEYS
    ]


def report_unknown_keys(src: Path, keys: list[str], strict: bool) -> bool:
    """Report top-level keys that the conversion of ``src`` does not carry.

    Prints one line per key on standard error. Returns True when the caller
    must stop without writing: ``strict`` is set and there is at least one
    such key."""
    lost = [
        (f"top-level key '{key}' is not a MIF field and", "put it under 'extensions' to keep it")
        for key in keys
    ]
    return report_lost(src, lost, strict)


def report_lost(src: Path, lost: list[tuple[str, str]], strict: bool) -> bool:
    """Report data that the conversion of ``src`` does not carry, as (what, advice)
    pairs. Prints and returns as report_unknown_keys() does."""
    level = "error" if strict else "warning"
    outcome = "is not converted" if strict else "was dropped"
    for what, advice in lost:
        print(f"{level}: {src}: {what} {outcome}; {advice}", file=sys.stderr)
    return strict and bool(lost)


def lost_jsonld_values(jsonld: dict, contexts: Any = None) -> list[tuple[str, str]]:
    """Values of the JSON-LD keys that jsonld_to_md() reads past, and that Markdown
    cannot hold, as (what, advice) pairs. The context of the ontology that the concept names is
    not lost, because the converter writes it again. `contexts` says where it is for an ontology
    with an address of its own."""
    lost: list[tuple[str, str]] = []
    types = jsonld.get("@type", [])
    for name in types if isinstance(types, list) else [types]:
        if name not in ("Concept", "Memory"):
            lost.append((f"the class {name!r} in @type", "put it under 'extensions' to keep it"))
    reference = jsonld.get("ontology")
    oid = reference.get("id") if isinstance(reference, dict) else None
    own = {f"https://mif-spec.dev/ontologies/{oid}.context.jsonld"} if isinstance(oid, str) else set()
    if contexts and own and oid in contexts.by_id:
        own.add(contexts.url(oid))
    context = jsonld.get("@context", [])
    for entry in context if isinstance(context, list) else [context]:
        if isinstance(entry, dict):
            for prefix in entry:
                lost.append((
                    f"the entry '{prefix}' in @context",
                    "to keep a prefix, declare it under 'namespaces' in the bundle's .mif/config.yaml",
                ))
        elif not (isinstance(entry, str) and (entry in own or MIF_CONTEXT_RE.match(entry))):
            lost.append((f"the context {entry!r}", "Markdown has no place for it"))
    mirrors = {
        "description": ("summary", jsonld.get("summary")),
        "timestamp": ("modified' or 'created", jsonld.get("modified") or jsonld.get("created")),
    }
    for key, (field, value) in mirrors.items():
        if jsonld.get(key) is not None and jsonld[key] != value:
            lost.append((f"'{key}', which differs from '{field}',", f"put it in '{field}' to keep it"))
    return lost


def keys_not_text(value: Any, path: str = "") -> list[str]:
    """The keys below the top level that are not text, such as a number. JSON has
    text keys only, so each of them becomes text."""
    found: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            place = f"{path}.{key}" if path else str(key)
            if path and not isinstance(key, str):
                found.append(place)
            found += keys_not_text(item, place)
    elif isinstance(value, list):
        for i, item in enumerate(value):
            found += keys_not_text(item, f"{path}[{i}]")
    return found


def warn_keys_not_text(src: Path, frontmatter: dict) -> None:
    """Name each key that the projection holds as text, though the file does not."""
    carried = {key: value for key, value in frontmatter.items() if key in FRONTMATTER_ORDER}
    for key in keys_not_text(stringify_datetimes(carried)):
        print(
            f"warning: {src}: the key '{key}' is not text, and becomes text in JSON; "
            "put it in quotes to keep the round trip lossless",
            file=sys.stderr,
        )


def stringify_datetimes(obj: Any) -> Any:
    """Recursively convert datetime/date objects to ISO 8601 strings."""
    if isinstance(obj, datetime):
        return obj.isoformat().replace("+00:00", "Z")
    if isinstance(obj, date):
        return obj.isoformat()
    if isinstance(obj, dict):
        return {stringify_datetimes(k): stringify_datetimes(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [stringify_datetimes(item) for item in obj]
    return obj


def refuse_repeated_keys(loader: yaml.SafeLoader, root: yaml.Node | None, lines_before: int = 1) -> None:
    """Raise ValueError if a mapping has the same key twice. YAML does not allow it,
    and PyYAML keeps the last value without a message. `lines_before` is the number of lines
    of the file above the YAML: the "---" of a frontmatter."""
    todo, done = [root], set()
    while todo:
        node = todo.pop()
        if id(node) in done:  # an alias; it can lead back to its own parent
            continue
        done.add(id(node))
        if isinstance(node, yaml.SequenceNode):
            todo += node.value
        elif isinstance(node, yaml.MappingNode):
            seen = set()
            for key_node, value_node in node.value:
                todo += [key_node, value_node]
                if not isinstance(key_node, yaml.ScalarNode):
                    continue
                special = key_node.tag in ("tag:yaml.org,2002:merge", "tag:yaml.org,2002:value")
                key = key_node.value if special else loader.construct_object(key_node)
                if not isinstance(key, Hashable):  # "!!seq x"; construct_document() reports it
                    continue
                if key in seen:
                    # The mark counts from 0.
                    raise ValueError(f"the key '{key_node.value}' is there twice, again in line {key_node.start_mark.line + 1 + lines_before}")
                seen.add(key)


def _load_frontmatter(text: str) -> Any:
    loader = yaml.SafeLoader(text)
    try:
        root = loader.get_single_node()
        refuse_repeated_keys(loader, root)
        return loader.construct_document(root) if root else None
    finally:
        loader.dispose()


def parse_markdown(md_text: str) -> tuple[dict, str]:
    """Split a concept file into (frontmatter dict, body str).

    Raises ValueError if there is no front matter, if it is not a YAML mapping, or if
    a key is there twice."""
    # Some editors put a byte order mark before the first character.
    match = FRONTMATTER_RE.match(md_text.removeprefix("\ufeff"))
    if not match:
        raise ValueError("No YAML frontmatter found")
    try:
        frontmatter = stringify_datetimes(_load_frontmatter(match.group(1)) or {})
    except RecursionError as exc:
        raise ValueError("The frontmatter is nested too deeply, or has an alias that leads back to itself") from exc
    except (yaml.YAMLError, ValueError) as exc:  # ValueError: an impossible date
        raise ValueError(f"The frontmatter is not valid YAML: {exc}") from exc
    if not isinstance(frontmatter, dict):
        raise ValueError("The frontmatter is not a YAML mapping")
    body = match.group(2)
    return frontmatter, body


def to_json(jsonld: dict) -> str:
    """The projection as text. Raises ValueError for a value that JSON does not have, such as
    .nan, .inf, or a YAML binary."""
    try:
        return json.dumps(jsonld, indent=2, ensure_ascii=False, allow_nan=False)
    except TypeError as exc:
        raise ValueError(str(exc)) from exc


def clean_body(body: str) -> str:
    """The body without blank lines at the start and blank space at the end."""
    return LEADING_BLANK_RE.sub("", body).rstrip()


def _ordered_frontmatter(frontmatter: dict) -> dict:
    """Return frontmatter with canonical key ordering (extras appended)."""
    ordered: dict[str, Any] = {}
    for key in FRONTMATTER_ORDER:
        if key in frontmatter:
            ordered[key] = frontmatter[key]
    for key, value in frontmatter.items():
        if key not in ordered:
            ordered[key] = value
    return ordered


def serialize_markdown(frontmatter: dict, body: str) -> str:
    """Serialize frontmatter + body back into a concept file (canonical form)."""
    fm = _ordered_frontmatter(stringify_datetimes(frontmatter))
    yaml_text = yaml.safe_dump(
        fm, sort_keys=False, allow_unicode=True, default_flow_style=False
    ).strip()
    body = clean_body(body) + "\n"
    return f"---\n{yaml_text}\n---\n\n{body}"


def ontology_contexts(folder: Path | None) -> Any:
    """The contexts of the ontologies in a folder, or None without one. Raises ValueError."""
    if folder is None:
        return None
    from _ontology_context import load  # it imports this module

    return load(folder)


def report_lost_names(src: Path, contexts: Any, frontmatter: dict, strict: bool) -> tuple[str | None, bool]:
    """(address of the context of the concept's ontology, whether to stop). Names on standard
    error what the ontology gives no address in RDF."""
    if contexts is None:
        return None, False
    url, lost = contexts.for_concept(frontmatter)
    for _, reason in lost:
        print(f"{'error' if strict else 'warning'}: {src}: {reason}", file=sys.stderr)
    return url, strict and bool(lost)


def md_to_jsonld(
    frontmatter: dict, body: str, namespaces: dict[str, str] | None = None, ontology_context: str | None = None
) -> dict:
    """Project frontmatter + body into a derived JSON-LD document.

    `namespaces` (a bundle's .mif/config.yaml `namespaces` map, see
    bundle_namespaces()) is merged into @context as a second array entry,
    matching SPECIFICATION.md 8.3's own JSON-LD representation example --
    without this, a custom relationship type's "farm:breeds-with" stays an
    unexpanded compact-IRI-looking string on JSON-LD expansion rather than
    resolving to a real IRI, silently.

    `ontology_context` is the address of the context of the concept's ontology. It comes after
    the MIF context, because it adds to what that says."""
    fm = stringify_datetimes(frontmatter)
    more = [one for one in (ontology_context, namespaces) if one]
    jsonld: dict[str, Any] = {
        "@context": [CONTEXT_URL, *more] if more else CONTEXT_URL,
        "@type": "Concept",
    }
    if "id" in fm:
        jsonld["@id"] = f"urn:mif:{fm['id']}"
    # type is OKF required + MIF base type; surfaced as conceptType.
    if "type" in fm:
        jsonld["conceptType"] = fm["type"]

    for key in PASSTHROUGH_KEYS:
        if key in fm:
            jsonld[key] = fm[key]

    # OKF-recommended mirror fields.
    jsonld["timestamp"] = fm.get("modified") or fm.get("created")
    if "summary" in fm:
        jsonld["description"] = fm["summary"]

    jsonld["content"] = clean_body(body)
    return jsonld


def jsonld_to_md(jsonld: dict) -> tuple[dict, str]:
    """Recover (frontmatter, body) from a derived JSON-LD document."""
    fm: dict[str, Any] = {}
    if "@id" in jsonld:
        fm["id"] = jsonld["@id"].removeprefix("urn:mif:")
    if "conceptType" in jsonld:
        fm["type"] = jsonld["conceptType"]
    elif "memoryType" in jsonld:
        # A v0.1 document may carry only the deprecated name (#274).
        fm["type"] = jsonld["memoryType"]

    for key in PASSTHROUGH_KEYS:
        if key in jsonld:
            fm[key] = jsonld[key]

    body = jsonld.get("content", "")
    return fm, body


def normalize(md_text: str) -> str:
    """Normalize a concept file for round-trip comparison."""
    frontmatter, body = parse_markdown(md_text)
    return serialize_markdown(frontmatter, body)


def roundtrip_file(md_path: Path) -> str | None:
    """Return an error string if md -> jsonld -> md is not lossless, else None.

    No ``namespaces`` parameter: jsonld_to_md() never reads ``@context`` (it
    only consumes @id/conceptType/the fixed passthrough key list), so a
    bundle's namespace map cannot affect this check's outcome either way.
    """
    try:
        frontmatter, body = parse_markdown(md_path.read_text(encoding="utf-8"))
        # Serialize and re-parse the JSON-LD to mimic a real on-disk projection.
        jsonld = json.loads(to_json(md_to_jsonld(frontmatter, body)))
        fm2, body2 = jsonld_to_md(jsonld)
        recovered = serialize_markdown(fm2, body2)
        expected = serialize_markdown(frontmatter, body)
    except (OSError, ValueError) as exc:
        return f"{md_path}: {exc}"
    except RecursionError:
        return f"{md_path}: the frontmatter is nested too deeply"
    if recovered != expected:
        unknown = unknown_frontmatter_keys(frontmatter)
        if unknown:
            keys = ", ".join(f"'{key}'" for key in unknown)
            return (
                f"round-trip drift in {md_path}: top-level key(s) {keys} are not "
                "MIF fields and are dropped; put them under 'extensions'"
            )
        numbers = keys_not_text(stringify_datetimes(frontmatter))
        if numbers:
            keys = ", ".join(f"'{key}'" for key in numbers)
            return (
                f"round-trip drift in {md_path}: key(s) {keys} are not text, and become "
                "text in JSON; put them in quotes"
            )
        return f"round-trip drift in {md_path}"
    return None


def iter_concepts(bundle: Path):
    """Yield concept ``.md`` files in a bundle (excluding reserved filenames)."""
    for md_path in sorted(bundle.rglob("*.md")):
        if md_path.name in RESERVED_FILENAMES:
            continue
        yield md_path


def cmd_roundtrip(bundles: list[Path]) -> int:
    total = 0
    errors: list[str] = []
    for bundle in bundles:
        if not bundle.is_dir():
            errors.append(f"{bundle}: bundle directory not found")
            continue
        before = total
        for md_path in iter_concepts(bundle):
            total += 1
            err = roundtrip_file(md_path)
            if err:
                errors.append(err)
        if total == before:
            errors.append(f"{bundle}: no concept was found, so nothing was tested")
    print(f"Round-trip: tested {total} concept(s) across {len(bundles)} bundle(s)")
    if errors:
        print("ROUND-TRIP FAILED:")
        for err in errors:
            print(f"  - {err}")
        return 1
    print("Round-trip lossless: PASS")
    return 0


def write_output(out: Path | None, text: str) -> int:
    """Write the text to a file, or to standard output. Returns the exit code."""
    try:
        text.encode("utf-8")  # fails for half of a surrogate pair, before a file is emptied
        if out:
            out.write_text(text, encoding="utf-8")
            print(f"Created: {out}")
        else:
            sys.stdout.write(text)
    except (OSError, ValueError) as exc:
        print(f"error: {out or 'standard output'}: could not be written: {exc}", file=sys.stderr)
        return 1
    return 0


def cmd_to_jsonld(
    src: Path, out: Path | None, bundle: Path | None = None, strict: bool = False, ontologies: Path | None = None
) -> int:
    if bundle and not bundle.is_dir():
        print(f"error: {bundle}: bundle directory not found", file=sys.stderr)
        return 1
    try:
        frontmatter, body = parse_markdown(src.read_text(encoding="utf-8"))
        stop = report_unknown_keys(src, unknown_frontmatter_keys(frontmatter), strict)
        context, lost = report_lost_names(src, ontology_contexts(ontologies), frontmatter, strict)
        if stop or lost:
            return 1
        namespaces = bundle_namespaces(bundle) if bundle else None
        text = to_json(md_to_jsonld(frontmatter, body, namespaces, context))
    except (OSError, ValueError) as exc:
        print(f"error: {src}: {exc}", file=sys.stderr)
        return 1
    warn_keys_not_text(src, frontmatter)
    return write_output(out, text + "\n")


def cmd_to_markdown(src: Path, out: Path | None, strict: bool = False, ontologies: Path | None = None) -> int:
    try:
        contexts = ontology_contexts(ontologies)
        jsonld = json.loads(src.read_text(encoding="utf-8"))
        if not isinstance(jsonld, dict):
            raise ValueError("The file is not a JSON object")
        for key in ("@id", "content"):
            if not isinstance(jsonld.get(key, ""), str):
                raise ValueError(f"The value of {key} is not text")
    except (OSError, ValueError) as exc:
        print(f"error: {src}: {exc}", file=sys.stderr)
        return 1
    stop = report_unknown_keys(src, unknown_jsonld_keys(jsonld), strict)
    if report_lost(src, lost_jsonld_values(jsonld, contexts), strict) or stop:
        return 1
    fm, body = jsonld_to_md(jsonld)
    text = serialize_markdown(fm, body)
    return write_output(out, text)


def cmd_emit_jsonld(bundles: list[Path], out_dir: Path, strict: bool = False, ontologies: Path | None = None) -> int:
    try:
        contexts = ontology_contexts(ontologies)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    # Read and check every concept before writing any file, so that a concept that
    # cannot be converted leaves no partial output. If writing itself fails, for
    # example because the disk is full, the files written before it stay.
    pending: dict[Path, tuple[Path, str]] = {}
    stop = False
    for bundle in bundles:
        concepts = list(iter_concepts(bundle)) if bundle.is_dir() else []
        if not concepts:
            problem = "no concept was found" if bundle.is_dir() else "bundle directory not found"
            print(f"error: {bundle}: {problem}", file=sys.stderr)
            stop = True
            continue
        try:
            namespaces = bundle_namespaces(bundle)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            stop = True
            continue
        for md_path in concepts:
            try:
                frontmatter, body = parse_markdown(md_path.read_text(encoding="utf-8"))
                unknown = report_unknown_keys(md_path, unknown_frontmatter_keys(frontmatter), strict)
                context, lost = report_lost_names(md_path, contexts, frontmatter, strict)
                if unknown or lost:
                    stop = True
                    continue
                text = to_json(md_to_jsonld(frontmatter, body, namespaces, context))
                text.encode("utf-8")
                warn_keys_not_text(md_path, frontmatter)
            except (OSError, ValueError) as exc:
                print(f"error: {md_path}: {exc}", file=sys.stderr)
                stop = True
                continue
            # "." and ".." are not the name of a folder.
            name = (bundle.resolve() if bundle.name in ("", "..") else bundle).name
            dest = out_dir / name / md_path.relative_to(bundle).with_suffix(".jsonld")
            if dest in pending:
                print(f"error: {md_path} and {pending[dest][0]} have the same output file, {dest}", file=sys.stderr)
                stop = True
                continue
            pending[dest] = (md_path, text)
    if stop:
        print("Emitted nothing, because of the errors above", file=sys.stderr)
        return 1
    for written, (dest, (_, text)) in enumerate(pending.items()):
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(text + "\n", encoding="utf-8")
        except OSError as exc:
            print(f"error: {dest}: could not be written: {exc}", file=sys.stderr)
            print(f"Stopped after {written} of {len(pending)} file(s)", file=sys.stderr)
            return 1
    print(f"Emitted {len(pending)} JSON-LD projection(s) to {out_dir}")
    return 0


def use_utf8_output() -> None:
    """Print UTF-8, whatever the encoding of the computer is."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            # Without "errors", reconfigure() makes standard error stop at a character
            # that UTF-8 cannot hold, so the message would be lost.
            stream.reconfigure(encoding="utf-8", errors=stream.errors)


def main() -> None:
    parser = argparse.ArgumentParser(description="MIF 1.x markdown <-> JSON-LD")
    sub = parser.add_subparsers(dest="command", required=True)

    p_j = sub.add_parser("to-jsonld", help="Convert one .md concept to JSON-LD")
    p_j.add_argument("input")
    p_j.add_argument("output", nargs="?")
    p_j.add_argument(
        "--bundle",
        help="Bundle root to resolve .mif/config.yaml's custom namespaces from "
        "(optional; omit to convert with no namespace resolution, matching "
        "today's behavior).",
    )

    p_m = sub.add_parser("to-markdown", help="Convert one .jsonld back to markdown")
    p_m.add_argument("input")
    p_m.add_argument("output", nargs="?")

    for strict_parser in (p_j, p_m):
        strict_parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit 1 and write nothing if data would be lost, such as a top-level key "
        "that is not a MIF field. Without it, the data is dropped with a warning on "
        "standard error.",
        )

    p_r = sub.add_parser("roundtrip", help="Assert lossless round-trip over bundles")
    p_r.add_argument("bundles", nargs="+")

    p_e = sub.add_parser("emit-jsonld", help="Emit derived JSON-LD projections")
    p_e.add_argument("bundles", nargs="+")
    p_e.add_argument("--out-dir", default="jsonld")
    p_e.add_argument(
        "--strict",
        action="store_true",
        help="Exit 1 and write nothing if a top-level key is not a MIF field. "
        "Without it, each such key is dropped with a warning on standard error.",
    )

    for ontologies_parser in (p_j, p_m, p_e):
        ontologies_parser.add_argument(
            "--ontologies",
            type=Path,
            help="Folder of the ontologies that the concepts name. Each concept then also names the "
            "context of its ontology, so that its attributes and relationships reach RDF.",
        )

    args = parser.parse_args()
    use_utf8_output()

    if args.command == "to-jsonld":
        sys.exit(cmd_to_jsonld(
            Path(args.input),
            Path(args.output) if args.output else None,
            Path(args.bundle) if args.bundle else None,
            args.strict,
            args.ontologies,
        ))
    if args.command == "to-markdown":
        sys.exit(cmd_to_markdown(
            Path(args.input), Path(args.output) if args.output else None, args.strict, args.ontologies
        ))
    if args.command == "roundtrip":
        sys.exit(cmd_roundtrip([Path(b) for b in args.bundles]))
    if args.command == "emit-jsonld":
        sys.exit(cmd_emit_jsonld([Path(b) for b in args.bundles], Path(args.out_dir), args.strict, args.ontologies))


if __name__ == "__main__":
    main()
