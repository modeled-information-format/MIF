#!/usr/bin/env python3
"""Test links to another bundle (SPECIFICATION.md 5.3.1, ADR-028), as
implemented in okf_validate.py.

The bundles under test/linked_bundles/ are invented. ``story`` declares four
linked bundles: ``universe`` and ``second`` are folders beside it, ``missing``
is a folder that is not there, and ``remote`` is a URI. Covers:

- a urn:mif:<uuid> target resolves in the bundle itself, and in a linked
  bundle, whatever the letter case of the UUID;
- a UUID that two linked bundles hold resolves to the first declared, and the
  other is reported;
- a target in no bundle is reported, as a warning and never an error;
- a reserved sub-namespace (urn:mif:entity:...) is not a concept and is left
  alone, and a urn:mif: target with a mistyped UUID is reported;
- a file in a linked bundle whose frontmatter is a list or plain text is
  left out, not a crash;
- a location that is the bundle, a folder that holds it, or the disk root is
  not read, and a location that starts with "~" is a folder name, not a home
  folder;
- a linked bundle that cannot be read is reported by name, and the bundles
  after it still resolve;
- nothing is resolved or reported without --resolve-links;
- a bundle with no .mif/config.yaml reports its out-of-bundle target;
- a name declared twice, and a malformed entry, are config errors;
- a config file that declares only linked_bundles does not turn on the check
  of namespaced relationship types;
- a location that cannot be examined or listed, or whose name is too long,
  is reported by name and is not a crash;
- another spelling of a folder that holds the bundle (a symlink, or other
  letter case where the file system ignores case) is still not read.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import okf_validate  # noqa: E402  (local module, path set above)

FIXTURES = ROOT / "test" / "linked_bundles"
UUID = "aaaaaaaa-0000-4000-8000-00000000000"


def _story(resolve_links: bool = True) -> tuple[list[str], list[str], int]:
    return okf_validate.validate_bundle(FIXTURES / "story", resolve_links=resolve_links)


def check_story_has_no_errors() -> list[str]:
    errors, _warnings, count = _story()
    problems = []
    if count != 2:
        problems.append(f"expected 2 concepts, got {count}")
    if errors:
        problems.append(f"expected no errors, got: {errors}")
    return problems


def check_exact_warnings() -> list[str]:
    """The whole list, so that an extra or a missing report fails."""
    _errors, warnings, _count = _story()
    link_warnings = sorted(w.split(": ", 1)[1] if w.startswith("test/") else w for w in warnings)
    expected = sorted([
        "linked bundle 'missing': location ../not-there is not a folder; its concepts are not resolved",
        "linked bundle 'remote': location https://example.org/bundles/house-style/ is a URI, "
        "which this validator does not read; its concepts are not resolved",
        f"urn:mif:{UUID}3 resolves to linked bundle 'universe', and is also held by 'second'",
        f"unresolved link -> urn:mif:{UUID}9 names no concept in this bundle or its linked bundles",
        f"unresolved link -> urn:mif:{UUID} is not a concept identifier (urn:mif:<uuid>) and names no concept",
    ])
    if link_warnings != expected:
        return [f"expected {expected}, got {link_warnings}"]
    return []


def check_nothing_reported_without_the_flag() -> list[str]:
    errors, warnings, _count = _story(resolve_links=False)
    if errors or warnings:
        return [f"expected no errors or warnings, got: {errors} {warnings}"]
    return []


def check_no_config_reports_the_target() -> list[str]:
    errors, warnings, _count = okf_validate.validate_bundle(
        FIXTURES / "no_config", resolve_links=True
    )
    problems = []
    if errors:
        problems.append(f"expected no errors, got: {errors}")
    matching = [w for w in warnings if "declares no linked bundles" in w and f"{UUID}2" in w]
    if len(matching) != 1 or len(warnings) != 1:
        problems.append(f"expected one unresolved-link warning, got: {warnings}")
    return problems


def check_duplicate_name_is_an_error() -> list[str]:
    problems = []
    for resolve_links in (False, True):
        errors, warnings, _count = okf_validate.validate_bundle(
            FIXTURES / "duplicate_name", resolve_links=resolve_links
        )
        matching = [e for e in errors if "'universe' is declared more than once" in e]
        if len(matching) != 1 or len(errors) != 1:
            problems.append(f"resolve_links={resolve_links}: expected one duplicate-name error, got: {errors}")
        # The first declaration of the name still resolves the target.
        if warnings:
            problems.append(f"resolve_links={resolve_links}: expected no warnings, got: {warnings}")
    return problems


def check_malformed_entries_are_config_errors() -> list[str]:
    errors, _warnings, _count = okf_validate.validate_bundle(
        FIXTURES / "malformed", resolve_links=True
    )
    problems = []
    for needle in ("'location' is a required property", "'Universe' does not match", "'extra' was unexpected"):
        if not any(needle in e for e in errors):
            problems.append(f"expected a config error containing {needle!r}, got: {errors}")
    return problems


def check_refused_locations() -> list[str]:
    """"..", "." and "/" are not read, so the tide table, which only the
    sibling bundle ``second`` holds, stays unresolved; "~name" is not
    expanded."""
    errors, warnings, _count = okf_validate.validate_bundle(
        FIXTURES / "refused_locations", resolve_links=True
    )
    got = sorted(w.split(": ", 1)[1] if w.startswith("test/") else w for w in warnings)
    not_read = "is this bundle or a folder that holds it; it is not read"
    expected = sorted([
        f"linked bundle 'parent': location .. {not_read}",
        f"linked bundle 'itself': location . {not_read}",
        f"linked bundle 'disk': location / {not_read}",
        "linked bundle 'tilde': location ~nobody-by-this-name/universe is not a folder; "
        "its concepts are not resolved",
        f"unresolved link -> urn:mif:{UUID}5 names no concept in this bundle or its linked bundles",
    ])
    problems = []
    if errors:
        problems.append(f"expected no errors, got: {errors}")
    if got != expected:
        problems.append(f"expected {expected}, got {got}")
    return problems


def check_tilde_is_not_the_home_folder() -> list[str]:
    import os
    import shutil
    import tempfile
    from unittest import mock

    with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, HOME=tmp, USERPROFILE=tmp):
        shutil.copytree(FIXTURES / "universe", Path(tmp) / "universe")
        bundle = _temp_bundle(tmp, "linked_bundles:\n  - name: home\n    location: ~/universe\n")
        _errors, warnings, _count = okf_validate.validate_bundle(bundle, resolve_links=True)
    if not any("location ~/universe is not a folder" in w for w in warnings):
        return [f"expected ~/universe to be no folder, got {warnings}"]
    return []


def check_links_only_config_leaves_custom_types_unchecked() -> list[str]:
    errors, warnings, count = okf_validate.validate_bundle(
        FIXTURES / "links_only", resolve_links=True
    )
    problems = []
    if count != 1:
        problems.append(f"expected 1 concept, got {count}")
    if errors or warnings:
        problems.append(f"expected no errors or warnings, got: {errors} {warnings}")
    return problems


def _temp_bundle(tmp: str, config: str) -> Path:
    import shutil

    bundle = Path(tmp).resolve() / "kb" / "story"
    shutil.copytree(FIXTURES / "no_config", bundle)
    (bundle / ".mif").mkdir()
    (bundle / ".mif" / "config.yaml").write_text(config)
    return bundle


def check_unreadable_locations_are_reported() -> list[str]:
    import os
    import tempfile

    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        import shutil

        base = Path(tmp).resolve()
        locked = base / "locked"
        (locked / "universe").mkdir(parents=True)
        unlisted = base / "unlisted"
        unlisted.mkdir()
        # Listable, but its files cannot be opened.
        no_search = base / "no-search"
        shutil.copytree(FIXTURES / "universe", no_search)
        # Readable at the top, with its concepts in a subfolder that is not.
        closed_inside = base / "closed-inside"
        shutil.copytree(FIXTURES / "universe", closed_inside / "people")
        long_name = "x" * 300
        bundle = _temp_bundle(
            tmp,
            "linked_bundles:\n"
            f"  - name: behind-a-locked-folder\n    location: {locked / 'universe'}\n"
            f"  - name: not-listable\n    location: {unlisted}\n"
            f"  - name: files-not-readable\n    location: {no_search}\n"
            f"  - name: subfolder-not-readable\n    location: {closed_inside}\n"
            f"  - name: name-too-long\n    location: ../{long_name}\n",
        )
        closed = [(locked, 0o000), (unlisted, 0o000), (no_search, 0o444),
                  (closed_inside / "people", 0o000)]
        for folder, mode in closed:
            folder.chmod(mode)
        try:
            errors, warnings, _count = okf_validate.validate_bundle(bundle, resolve_links=True)
        finally:
            for folder, _mode in closed:
                folder.chmod(0o700)
    if errors:
        problems.append(f"expected no errors, got: {errors}")
    # A superuser reads through the permissions, so those four are then
    # readable folders with nothing to report; the over-long name is
    # reported either way.
    expected = ["name-too-long"] if os.geteuid() == 0 else [
        "behind-a-locked-folder", "not-listable", "files-not-readable",
        "subfolder-not-readable", "name-too-long",
    ]
    for name in expected:
        if not any(w.startswith(f"linked bundle '{name}'") for w in warnings):
            problems.append(f"expected a warning naming {name!r}, got: {warnings}")
    return problems


def check_other_spellings_of_a_holding_folder_are_not_read() -> list[str]:
    import tempfile

    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        (root / "kb").mkdir()
        link = root / "link-to-kb"
        link.symlink_to(root / "kb", target_is_directory=True)
        config = f"linked_bundles:\n  - name: by-symlink\n    location: {link}\n"
        expected = ["by-symlink"]
        upper = Path(str(root / "kb").upper())
        if upper.exists():  # a file system that ignores letter case
            config += f"  - name: by-other-case\n    location: {upper}\n"
            expected.append("by-other-case")
        bundle = _temp_bundle(tmp, config)
        _errors, warnings, _count = okf_validate.validate_bundle(bundle, resolve_links=True)
    for name in expected:
        wanted = f"linked bundle '{name}'"
        if not any(w.startswith(wanted) and "it is not read" in w for w in warnings):
            problems.append(f"expected {name!r} to be refused as a holding folder, got: {warnings}")
    return problems


def check_no_file_identifiers_falls_back_to_path_text() -> list[str]:
    """Some network shares report 0 for every file identifier. Two different
    folders must not then compare as one."""
    import os
    from unittest import mock

    zero = os.stat_result((0o40755, 0, 0, 1, 0, 0, 0, 0, 0, 0))
    with mock.patch.object(okf_validate.os, "stat", return_value=zero):
        same = okf_validate._same_folder(Path("/share/story"), Path("/share/universe"))
        equal_text = okf_validate._same_folder(Path("/share/story"), Path("/share/story"))
    problems = []
    if same:
        problems.append("two folders with no file identifiers compared as one")
    if not equal_text:
        problems.append("equal paths did not compare as one folder")
    return problems


def check_unexaminable_ancestor_is_not_blamed_on_the_location() -> list[str]:
    """A parent of the bundle that cannot be examined is not the linked
    folder; the linked bundle is still read."""
    import os
    from unittest import mock

    real_stat = os.stat
    story = (FIXTURES / "story").resolve()

    def stat(path, *args, **kwargs):
        if Path(path) in story.parents and Path(path) != story.parent:
            raise PermissionError(13, "Permission denied")
        return real_stat(path, *args, **kwargs)

    with mock.patch.object(okf_validate.os, "stat", side_effect=stat):
        refused = okf_validate._is_bundle_or_holds_it((FIXTURES / "universe").resolve(), story)
    return ["a readable linked folder was refused"] if refused else []


def check_misspelt_config_key_is_reported() -> list[str]:
    problems = []
    for key, meant in (
        ("relationship-types", "relationship_types"),
        ("relationshipTypes", "relationship_types"),
        ("relationship_type", "relationship_types"),
        ("linked-bundles", "linked_bundles"),
    ):
        got = okf_validate._config_key_warnings({key: []})
        if len(got) != 1 or f"'{key}'" not in got[0] or f"'{meant}'" not in got[0]:
            problems.append(f"{key}: expected one warning naming {meant}, got: {got}")
    quiet = okf_validate._config_key_warnings(
        {"relationship_types": [], "namespaces": {}, "linked_bundles": [], "editor": {}, "types": []}
    )
    if quiet:
        problems.append(f"known and unrelated keys were reported: {quiet}")
    return problems


def check_absolute_location(tmp_name: str = "absolute") -> list[str]:
    """An absolute location is read as it is, not joined to the bundle."""
    import shutil
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        bundle = Path(tmp) / tmp_name
        shutil.copytree(FIXTURES / "no_config", bundle)
        (bundle / ".mif").mkdir()
        universe = (FIXTURES / "universe").resolve()
        (bundle / ".mif" / "config.yaml").write_text(
            f"linked_bundles:\n  - name: universe\n    location: {universe}\n"
        )
        errors, warnings, _count = okf_validate.validate_bundle(bundle, resolve_links=True)
    if errors or warnings:
        return [f"expected no errors or warnings, got: {errors} {warnings}"]
    return []


def check_command_line_flag() -> list[str]:
    """--resolve-links reaches validate_bundle, and warnings leave exit 0."""
    import subprocess

    base = [sys.executable, str(ROOT / "scripts" / "okf_validate.py"), str(FIXTURES / "story")]
    problems = []
    with_flag = subprocess.run(base + ["--resolve-links"], capture_output=True, text=True)
    if with_flag.returncode != 0:
        problems.append(f"expected exit 0 with the flag, got {with_flag.returncode}: {with_flag.stdout}")
    if with_flag.stdout.count("WARN ") != 5:
        problems.append(f"expected 5 WARN lines with the flag, got: {with_flag.stdout}")
    without = subprocess.run(base, capture_output=True, text=True)
    if without.returncode != 0 or "WARN " in without.stdout:
        problems.append(f"expected exit 0 and no WARN without the flag, got: {without.stdout}")
    return problems


CHECKS = [
    ("the story bundle has no errors", check_story_has_no_errors),
    ("the story bundle reports exactly five things", check_exact_warnings),
    ("nothing is reported without --resolve-links", check_nothing_reported_without_the_flag),
    ("a bundle with no config reports its out-of-bundle target", check_no_config_reports_the_target),
    ("a name declared twice is a config error", check_duplicate_name_is_an_error),
    ("malformed entries are config errors", check_malformed_entries_are_config_errors),
    ("locations that are not another bundle are not read", check_refused_locations),
    ("a location that starts with ~ is not in the home folder", check_tilde_is_not_the_home_folder),
    ("a config with only linked_bundles leaves custom types unchecked",
     check_links_only_config_leaves_custom_types_unchecked),
    ("locations that cannot be examined are reported, not a crash",
     check_unreadable_locations_are_reported),
    ("another spelling of a holding folder is still not read",
     check_other_spellings_of_a_holding_folder_are_not_read),
    ("no file identifiers: folders are compared by path text",
     check_no_file_identifiers_falls_back_to_path_text),
    ("a parent that cannot be examined is not blamed on the location",
     check_unexaminable_ancestor_is_not_blamed_on_the_location),
    ("a misspelt config key is reported", check_misspelt_config_key_is_reported),
    ("an absolute location is read as it is", check_absolute_location),
    ("the command-line flag", check_command_line_flag),
]


def main() -> int:
    failed = []
    for label, check in CHECKS:
        problems = check()
        if problems:
            failed.append(label)
            print(f"FAIL: {label}")
            for p in problems:
                print(f"  - {p}")
        else:
            print(f"PASS: {label}")
    if failed:
        print(f"\nlinked_bundles test FAILED: {failed}")
        return 1
    print("\nAll linked_bundles tests passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
