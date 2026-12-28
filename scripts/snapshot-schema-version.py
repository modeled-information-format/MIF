#!/usr/bin/env python3
"""Snapshot the canonical JSON Schemas into an immutable per-version mirror.

For each release `vX.Y.Z`, MIF publishes the schemas at version-pathed mirrors
under `public/schema/` (see public/schema/VERSIONING.md and ADR-016):

    public/schema/<file>            canonical, unversioned $id (ADR-007); latest
    public/schema/X.Y.Z/<file>      immutable snapshot of this release
    public/schema/latest/<file>     moving alias -> newest release
    public/schema/vMAJOR/<file>     major alias -> newest release in that major

This script makes those mirrors for a new version from the current canonical
files, and updates the machine-readable catalog `public/schema/index.json`. The
schema bytes are copied verbatim: the internal `$id` stays canonical and
unversioned, so a mirror pins the bytes without forking the identity.

Usage:
    python3 scripts/snapshot-schema-version.py X.Y.Z
    python3 scripts/snapshot-schema-version.py X.Y.Z --check   # verify only, no writes
    python3 scripts/snapshot-schema-version.py X.Y.Z --check --source
                                    # and compare schema/ with public/schema/
    python3 scripts/snapshot-schema-version.py --released      # released mirrors match their tags
    python3 scripts/snapshot-schema-version.py --aliases       # latest and vN match index.json

Run it as a release-prep step BEFORE tagging, and commit the result; the release
workflow fails closed if the mirror for the tagged version is absent. A snapshot
stops when `public/schema/` lags `schema/`, and when the version is already tagged:
a released mirror never changes.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

# Canonical schema files mirrored per version (relative to public/schema/).
# Documentation (e.g. ontology/README.md) is canonical-only and not mirrored.
MIRRORED_FILES = [
    "mif.schema.json",
    "citation.schema.json",
    "context.jsonld",
    "definitions/entity-reference.schema.json",
    "ontology/ontology.schema.json",
    "ontology/ontology.context.jsonld",
    "container.schema.json",
    "container-context.jsonld",
    "document-reference.schema.json",
    "relationship-types-config.schema.json",
]

# Files in schema/ that are not published on purpose. Empty today.
NOT_MIRRORED: set[str] = set()

# Files that joined the mirrors later. Earlier mirrors are never backfilled.
MIRRORED_AFTER = {"relationship-types-config.schema.json": "1.6.0"}

# Mirrors that differ from their release tag, or have none, with the git tree of
# their present state (public/schema/VERSIONING.md explains each). They may not
# change again either.
KNOWN_MIRRORS = {
    "0.1.0": "b7b7a03a6b3d6575bf76822610030590fc4a9baa",
    "1.3.0": "9f9aa033ed39858532726c5707c6235766f2bb01",
    "1.4.1": "efa103eabbde544842f9aec9b8c1aeb10cfebca6",
}

SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
ROOT = Path(__file__).resolve().parent.parent
SCHEMA_ROOT = ROOT / "public" / "schema"
SOURCE_ROOT = ROOT / "schema"


def _semver_key(v: str) -> tuple[int, int, int]:
    a, b, c = v.split(".")
    return (int(a), int(b), int(c))


def _files(version: str) -> list[str]:
    """The files that the mirror of this version holds."""
    return [
        rel for rel in MIRRORED_FILES
        if rel not in MIRRORED_AFTER or _semver_key(version) > _semver_key(MIRRORED_AFTER[rel])
    ]


def _git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def _git_tree(ref: str) -> str | None:
    out = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "-q", "--verify", ref], capture_output=True, text=True, encoding="utf-8")
    return out.stdout.strip() if out.returncode == 0 else None


def source_problems(version: str) -> list[str]:
    """Where the served canonical files lag schema/, which is where schemas are edited."""
    problems = []
    for rel in _files(version):
        src, served = SOURCE_ROOT / rel, SCHEMA_ROOT / rel
        if not src.exists():
            problems.append(f"source missing: schema/{rel}")
        elif not served.exists() or served.read_bytes() != src.read_bytes():
            problems.append(f"public/schema/{rel} is not the current schema/{rel}; copy it first")
    return problems


def list_problems() -> list[str]:
    """Where MIRRORED_FILES differs from the files in schema/ or the catalog in index.json."""
    listed = set(MIRRORED_FILES)
    found = {
        str(f.relative_to(SOURCE_ROOT).as_posix())
        for pattern in ("*.schema.json", "*.jsonld") for f in SOURCE_ROOT.rglob(pattern)
    }
    index = json.loads((SCHEMA_ROOT / "index.json").read_text(encoding="utf-8"))
    base = index["canonicalBase"].rstrip("/")
    catalog = {s["canonical"][len(base) + 1 :] for s in index.get("schemas", [])}
    return [
        *(f"schema/{f} is in neither MIRRORED_FILES nor NOT_MIRRORED of this script" for f in sorted(found - listed - NOT_MIRRORED)),
        *(f"index.json has no entry under 'schemas' for {f}" for f in sorted(listed - catalog)),
    ]


def _tree(folder: Path) -> dict[str, bytes]:
    return {f.relative_to(folder).as_posix(): f.read_bytes() for f in folder.rglob("*") if f.is_file() and f.name != ".DS_Store"}


def alias_problems() -> list[str]:
    """Where a folder that index.json names is gone, or an alias is not a copy of its version."""
    index = json.loads((SCHEMA_ROOT / "index.json").read_text(encoding="utf-8"))
    problems = [f"public/schema/{v} is missing" for v in index["versions"] if not (SCHEMA_ROOT / v).is_dir()]
    named = {d.name for d in SCHEMA_ROOT.iterdir() if d.is_dir() and re.fullmatch(r"latest|v\d+", d.name)}
    for alias in sorted(named | set(index["aliases"])):
        version = index["aliases"].get(alias)
        if version is None:
            problems.append(f"public/schema/{alias} is not an alias in index.json")
            continue
        have, want = _tree(SCHEMA_ROOT / alias), _tree(SCHEMA_ROOT / version)
        problems += [
            f"public/schema/{alias}/{f} is not the same as in public/schema/{version}"
            for f in sorted(have.keys() | want.keys()) if have.get(f) != want.get(f)
        ]
    for f, content in _tree(SCHEMA_ROOT / "latest").items():
        if not (SCHEMA_ROOT / f).is_file() or (SCHEMA_ROOT / f).read_bytes() != content:
            problems.append(f"public/schema/{f} is not the same as in public/schema/latest")
    problems += [
        f"public/schema/latest/{f} is missing" for f in _files(index["aliases"]["latest"])
        if (SCHEMA_ROOT / f).is_file() and not (SCHEMA_ROOT / "latest" / f).is_file()
    ]
    # A schema that no release holds yet has only its source to be compared with.
    problems += [
        f"public/schema/{f} and schema/{f} are not both there, or not the same" for f in MIRRORED_FILES
        if not (SCHEMA_ROOT / "latest" / f).is_file() and f not in _files(index["aliases"]["latest"])
        and (not (SCHEMA_ROOT / f).is_file() or not (SOURCE_ROOT / f).is_file() or (SCHEMA_ROOT / f).read_bytes() != (SOURCE_ROOT / f).read_bytes())
    ]
    return problems


def _tagged_mirrors() -> set[str]:
    """The versions whose release tag holds a mirror of that version.

    Only the tags that HEAD contains: a maintenance branch does not hold the
    mirrors of releases made after it was cut."""
    tags = subprocess.run(
        ["git", "-C", str(ROOT), "tag", "--list", "v*", "--merged", "HEAD"],
        capture_output=True, text=True, encoding="utf-8", check=True,
    ).stdout
    versions = {t[1:] for t in tags.split() if SEMVER.match(t[1:])}
    return {v for v in versions if _git_tree(f"refs/tags/v{v}:public/schema/{v}")}


def _uncommitted(version: str) -> bool:
    out = subprocess.run(
        ["git", "-C", str(ROOT), "status", "--porcelain", "--", f"public/schema/{version}"],
        capture_output=True, text=True, encoding="utf-8", check=True,
    )
    return bool(out.stdout.strip())


def released_problems() -> list[str]:
    """Mirrors that are gone, or that differ from their release tag or recorded state."""
    shallow = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "--is-shallow-repository"], capture_output=True, text=True, encoding="utf-8", check=True
    )
    if shallow.stdout.strip() == "true":
        return ["this checkout has no full history, so releases can be missed: run git fetch --unshallow --tags"]
    problems = []
    folders = {d.name for d in SCHEMA_ROOT.iterdir() if d.is_dir() and SEMVER.match(d.name)}
    listed = set(json.loads((SCHEMA_ROOT / "index.json").read_text(encoding="utf-8")).get("versions", []))
    # Not only the folders: a mirror that was deleted has none.
    mirrors = sorted(folders | listed | set(KNOWN_MIRRORS) | _tagged_mirrors(), key=_semver_key)
    for version in mirrors:
        now = _git_tree(f"HEAD:public/schema/{version}")
        if version not in folders:
            problems.append(f"public/schema/{version} is missing; a released mirror is never removed")
            continue
        if version in KNOWN_MIRRORS:
            want, source = KNOWN_MIRRORS[version], "its recorded state"
        else:
            want, source = _git_tree(f"refs/tags/v{version}:public/schema/{version}"), f"tag v{version}"
        if want is None:
            # Only a release in preparation has no tag yet, and it is the newest.
            if version != mirrors[-1]:
                problems.append(f"public/schema/{version}: tag v{version} not found, fetch the tags")
        elif now != want:
            problems.append(f"public/schema/{version} differs from {source}; a released mirror never changes")
        elif _uncommitted(version):
            problems.append(f"public/schema/{version} has uncommitted changes; a released mirror never changes")
    return problems


def _copy_set(dest_dir: Path, version: str, check: bool, missing: list[str]) -> None:
    for extra in sorted(_tree(dest_dir).keys() - set(_files(version))):
        if check:
            missing.append(f"does not belong there: {(dest_dir / extra).relative_to(SCHEMA_ROOT.parent.parent)}")
        else:
            (dest_dir / extra).unlink()
    for rel in _files(version):
        src = SCHEMA_ROOT / rel
        if not src.exists():
            missing.append(f"canonical source missing: public/schema/{rel}")
            continue
        dst = dest_dir / rel
        if check:
            if not dst.exists() or dst.read_bytes() != src.read_bytes():
                missing.append(f"out of date: {dst.relative_to(SCHEMA_ROOT.parent.parent)}")
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def _update_index(version: str, check: bool, problems: list[str]) -> None:
    index_path = SCHEMA_ROOT / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))

    versions = sorted(set(index.get("versions", [])) | {version}, key=_semver_key)
    newest = versions[-1]
    majors = sorted({v.split(".")[0] for v in versions}, key=int)
    aliases = {"latest": newest}
    for m in majors:
        aliases[f"v{m}"] = max((v for v in versions if v.split(".")[0] == m), key=_semver_key)

    desired = {
        "specVersion": newest,
        "versions": versions,
        "aliases": aliases,
    }
    # A version is no longer reserved once it exists.
    reserved = {k: v for k, v in index.get("reserved", {}).items() if k not in aliases}
    if check:
        if reserved != index.get("reserved", {}):
            problems.append(f"index.json reserved names a version that exists: {sorted(index['reserved'].keys() - reserved.keys())}")
        for key, want in desired.items():
            if index.get(key) != want:
                problems.append(f"index.json {key} is {index.get(key)!r}, expected {want!r}")
        base = index["canonicalBase"].rstrip("/")
        for schema in index.get("schemas", []):
            rel = schema["canonical"][len(base) + 1 :]
            for name in (*versions, "latest", *(f"v{m}" for m in majors)):
                actual = schema.get("versioned", {}).get(name)
                if (SCHEMA_ROOT / name / rel).is_file():
                    expected = f"{base}/{name}/{rel}"
                    if actual != expected:
                        problems.append(
                            f"index.json {schema['id']}: versioned[{name}] is {actual!r}, expected {expected!r}"
                        )
                elif actual is not None:
                    problems.append(
                        f"index.json {schema['id']}: versioned[{name}] present but public/schema/{name}/{rel} is absent"
                    )
        return

    index.update(desired)
    if reserved:
        index["reserved"] = reserved
    else:
        index.pop("reserved", None)
    base = index["canonicalBase"].rstrip("/")
    for schema in index.get("schemas", []):
        canonical = schema["canonical"]
        rel = canonical[len(base) + 1 :]  # path under /schema/
        ver = schema.setdefault("versioned", {})
        # Only map a versioned/alias URL when the file actually exists in that
        # mirror. A schema added in a later release is absent from earlier
        # immutable mirrors (mirrors are not backfilled), so emitting
        # /schema/<old>/<newfile> would point at a 404; drop any such stale key.
        for alias in (*versions, "latest", *(f"v{m}" for m in majors)):
            if (SCHEMA_ROOT / alias / rel).is_file():
                ver[alias] = f"{base}/{alias}/{rel}"
            else:
                ver.pop(alias, None)
    index_path.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("version", nargs="?", help="release version, e.g. 1.1.0 (no leading v)")
    ap.add_argument("--check", action="store_true", help="verify the mirror is present and current; write nothing")
    ap.add_argument("--source", action="store_true", help="with --check: also compare schema/ with public/schema/")
    ap.add_argument("--released", action="store_true", help="verify that every released mirror still matches its tag")
    ap.add_argument("--aliases", action="store_true", help="verify that latest and each vN are copies of the version that index.json names")
    args = ap.parse_args()

    if args.aliases:
        problems = alias_problems()
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        print("schema aliases: " + ("WRONG" if problems else "correct"))
        return 1 if problems else 0
    if args.released:
        problems = released_problems()
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        print("released schema mirrors: " + ("CHANGED" if problems else "unchanged"))
        return 1 if problems else 0
    if not args.version:
        ap.error("a version is needed, unless --released or --aliases is given")

    version = args.version.lstrip("v")
    if not SEMVER.match(version):
        print(f"error: '{version}' is not a bare X.Y.Z version", file=sys.stderr)
        return 2
    major = version.split(".")[0]

    problems: list[str] = []
    if not args.check:
        if _git_tree(f"refs/tags/v{version}"):
            problems.append(f"v{version} is already tagged, and a released mirror never changes")
        newest = max(json.loads((SCHEMA_ROOT / "index.json").read_text(encoding="utf-8")).get("versions") or [version], key=_semver_key)
        if version in KNOWN_MIRRORS:
            problems.append(f"{version} is released, and a released mirror never changes")
        elif _semver_key(version) < _semver_key(newest):
            problems.append(f"{version} is older than {newest}, the newest version here. Use a branch that does not hold {newest}")
        elif newest == version and not _git("tag", "--list", "v*") and (SCHEMA_ROOT / version).is_dir():
            problems.append("this clone has no release tags, so a released mirror cannot be told apart: run git fetch --tags")
        problems += list_problems() + source_problems(version)
        if problems:
            print("snapshot refused, nothing was written:", file=sys.stderr)
            for p in problems:
                print(f"  - {p}", file=sys.stderr)
            return 1
    elif args.source:
        problems += list_problems() + source_problems(version)
    _copy_set(SCHEMA_ROOT / version, version, args.check, problems)
    _copy_set(SCHEMA_ROOT / "latest", version, args.check, problems)
    _copy_set(SCHEMA_ROOT / f"v{major}", version, args.check, problems)
    _update_index(version, args.check, problems)

    if args.check:
        if problems:
            print(f"schema mirror for {version} is NOT up to date:", file=sys.stderr)
            for p in problems:
                print(f"  - {p}", file=sys.stderr)
            return 1
        print(f"schema mirror for {version}: present and current")
        return 0

    if problems:
        print("snapshot failed:", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        return 1
    print(f"snapshotted public/schema/{version}/, refreshed latest/ and v{major}/, updated index.json")
    print("review and commit the result before tagging the release (ADR-016)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
