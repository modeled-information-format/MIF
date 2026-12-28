#!/usr/bin/env python3
"""Diff-scoped guardrail against the #241 bug class recurring: a NEW raw
`L\\d+` / `L\\d+-L\\d+` line-number citation added to an ADR's Audit table.

#238 fixed ADR-012's own Audit table to cite durable anchors (job id, step
`name:`, heading text, field name) instead of raw line numbers, because a
line number into a file that keeps changing (a CI workflow, a schema, a
script) silently drifts as the file is edited -- the citation stops
pointing at what it claims to, while still reading as authoritative.
`docs/adr/README.md` documents the durable-anchor convention as the standard
going forward (see its "Creating New ADRs" section).

This script is deliberately NOT a repo-wide check of every ADR's existing
citations -- #241 catalogued 11 ADRs that still use the raw-line-number
style, and retrofitting them is real, separately-scoped work (tracked in
#241 itself), not something a blocking lint should demand overnight. This
script only looks at lines *added* by the diff being checked: it lets
existing citations be, and blocks only a *new* one from being introduced
the same way.

Does not (yet) catch ADR-019's bare-unlabeled-number citation style (a
number with no `L` prefix, e.g. "23" or "4-7") -- that pattern is far more
prone to false positives (any number in prose or a version string would
match) and needs a narrower, table-column-aware heuristic than this first
pass implements. See #241.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

from build_spec_pages import iter_lines_with_fence

ROOT = Path(__file__).parent.parent

# A markdown table row: starts with `|`, and somewhere in it a raw line-number
# citation like `L46` or `L46-L58`. Word-bounded so `SLSA` or `URL` don't match.
TABLE_ROW = re.compile(r"^\s*\|")
RAW_LINE_CITATION = re.compile(r"\bL\d+(?:-L\d+)?\b")

DIFF_HEADER = re.compile(r"^\+\+\+ b/(.+)$")
HUNK_HEADER = re.compile(r"^@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def run_diff(base: str, head: str) -> str:
    # Two pathspecs per folder, not one: 'docs/adr/*.md' alone misses nothing
    # today (ADRs are flat), but 'docs/adr/**/*.md' alone matches ZERO files
    # against that same flat layout (git's `**` requires at least one directory
    # level) -- confirmed via `git ls-files`. Passing both covers flat files
    # today and any future docs/adr/<subdir>/*.md without silently going blind
    # either way.
    #
    # The former root `adr/` folder stays in the pathspec, with `-M`: the
    # records moved from `adr/` to `docs/adr/`, and git pairs a renamed file
    # only when both its old and its new path are inside the pathspec. Without
    # the old path a diff that spans the move shows every record as a new file
    # and reports every citation the records already held.
    try:
        result = subprocess.run(
            [
                # The settings of the person who runs this must not change the headers.
                "git", "-c", "core.quotePath=false", "diff", "--no-ext-diff", "--no-color",
                "--src-prefix=a/", "--dst-prefix=b/", "-M", "--unified=0", "--inter-hunk-context=0", f"{base}...{head}", "--",
                "docs/adr/*.md", "docs/adr/**/*.md", "adr/*.md", "adr/**/*.md",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True, encoding="utf-8",
            check=True,
        )
    except subprocess.CalledProcessError as exc:
        print(f"FAIL: `git diff {base}...{head}` failed (exit {exc.returncode}).", file=sys.stderr)
        if exc.stderr:
            print(exc.stderr, file=sys.stderr)
        raise SystemExit(1) from None
    return result.stdout


def audit_lines(head: str, path: str) -> set[int]:
    """The line numbers under `## Audit` in a file. Elsewhere, `L3` is a conformance level."""
    text = subprocess.run(
        ["git", "show", f"{head}:{path}"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True
    ).stdout
    lines, inside = set(), False
    for number, (line, in_code) in enumerate(iter_lines_with_fence(text.split("\n")), 1):
        if not in_code and re.match(r"##? ", line):
            inside = bool(re.match(r"## Audit\b", line))
        elif inside:
            lines.add(number)
    return lines


def find_violations(diff_text: str, head: str) -> list[tuple[str, int, str]]:
    """Returns (file, new_line_number, line_content) for every added line in
    an Audit table of a docs/adr/*.md file that has a raw L\\d+ citation."""
    violations: list[tuple[str, int, str]] = []
    current_file = None
    audit: set[int] = set()
    next_line = 0
    in_hunk = 0  # changed lines still to come

    for line in diff_text.split("\n"):
        # Inside a hunk, a changed line can look like a header.
        header_match = None if in_hunk else DIFF_HEADER.match(line)
        if header_match:
            current_file = header_match.group(1).rstrip("\t")  # git ends a name with spaces so
            audit = audit_lines(head, current_file)
            continue

        hunk_match = None if in_hunk else HUNK_HEADER.match(line)
        if hunk_match:
            next_line = int(hunk_match.group(2))
            in_hunk = sum(1 if n is None else int(n) for n in hunk_match.group(1, 3))
            continue

        if current_file is None or not in_hunk or not line.startswith(("+", "-")):
            continue

        in_hunk -= 1
        if line.startswith("+"):
            added = line[1:]
            if next_line in audit and TABLE_ROW.match(added) and RAW_LINE_CITATION.search(added):
                violations.append((current_file, next_line, added.strip()))
            next_line += 1
        # Removed ("-") lines don't consume a new-file line number, and
        # context lines are absent entirely under --unified=0 -- both fall
        # through here with no action, which is correct.

    return violations


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="origin/main", help="base ref to diff against")
    parser.add_argument("--head", default="HEAD", help="head ref being checked")
    args = parser.parse_args()

    diff_text = run_diff(args.base, args.head)
    violations = find_violations(diff_text, args.head)

    if not violations:
        print(f"No new raw line-number citations added to docs/adr/*.md Audit tables ({args.base}...{args.head}).")
        return 0

    print(
        f"FAIL: {len(violations)} newly-added raw line-number citation(s) in "
        f"docs/adr/*.md Audit table(s) ({args.base}...{args.head}):\n"
    )
    for file, line_no, content in violations:
        print(f"  {file}:{line_no}: {content}")
    print(
        "\nCite a durable anchor instead (job id, step `name:`, heading text, "
        "field name -- something `grep -n` still finds after the file "
        "changes), per docs/adr/README.md's Audit-citation guidance. Raw line "
        "numbers into a file that keeps changing silently drift; see #238 "
        "and #241 for why this is enforced."
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
