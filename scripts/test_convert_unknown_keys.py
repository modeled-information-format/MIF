#!/usr/bin/env python3
"""Tests for how ``mif_convert`` treats a top-level key that is not a MIF field.

The converter does not carry such a key. It must say so: a warning on standard
error by default, and exit 1 with nothing written under ``--strict`` (issue 391).

Run: ``python -m pytest scripts/test_convert_unknown_keys.py -q`` from the repo root.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import mif_convert  # noqa: E402

KNOWN_ONLY = """---
id: 3f0c2f4e-6a1b-4d57-9c1e-8b7a5d2e9f10
type: semantic
created: 2026-03-02T09:00:00Z
title: API rate limit
extensions:
  revision-history:
    head: urn:mif:revision:b2a4c6d8-1e3f-4a5b-8c7d-9e0f1a2b3c4d
---

The public API allows 900 requests per minute per key.
"""

WITH_UNKNOWN = KNOWN_ONLY.replace(
    "extensions:\n",
    "history:\n  head: urn:mif:revision:b2a4c6d8\nreviewedBy: jane\nextensions:\n",
)


def _concept(tmp_path: Path, text: str, name: str = "api-rate-limit.md") -> Path:
    path = tmp_path / "bundle" / "semantic" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


# --------------------------------------------------------------------------- #
# Which keys count as unknown.                                                 #
# --------------------------------------------------------------------------- #
def test_every_frontmatter_key_in_the_canonical_order_is_known():
    frontmatter = {key: "x" for key in mif_convert.FRONTMATTER_ORDER}
    assert mif_convert.unknown_frontmatter_keys(frontmatter) == []


def test_unknown_frontmatter_keys_are_listed_in_file_order():
    frontmatter, _ = mif_convert.parse_markdown(WITH_UNKNOWN)
    assert mif_convert.unknown_frontmatter_keys(frontmatter) == ["history", "reviewedBy"]


def test_the_converters_own_jsonld_output_has_no_unknown_key():
    # Every key md_to_jsonld() writes must be one jsonld_to_md() accounts for,
    # including the derived mirrors `timestamp` and `description`.
    frontmatter = {key: "x" for key in mif_convert.FRONTMATTER_ORDER}
    jsonld = mif_convert.md_to_jsonld(frontmatter, "body", {"farm": "https://example.org/farm#"})
    assert mif_convert.unknown_jsonld_keys(jsonld) == []


def test_unknown_jsonld_keys_are_listed():
    jsonld = {"@id": "urn:mif:x", "conceptType": "semantic", "history": {}, "content": ""}
    assert mif_convert.unknown_jsonld_keys(jsonld) == ["history"]


# --------------------------------------------------------------------------- #
# to-jsonld.                                                                   #
# --------------------------------------------------------------------------- #
def test_to_jsonld_without_an_unknown_key_prints_no_warning(tmp_path, capsys):
    src = _concept(tmp_path, KNOWN_ONLY)
    out = tmp_path / "out.jsonld"
    assert mif_convert.cmd_to_jsonld(src, out) == 0
    assert capsys.readouterr().err == ""
    # A key under `extensions` is carried through unchanged.
    assert "revision-history" in json.loads(out.read_text())["extensions"]


def test_to_jsonld_warns_once_for_each_unknown_key_and_still_converts(tmp_path, capsys):
    src = _concept(tmp_path, WITH_UNKNOWN)
    out = tmp_path / "out.jsonld"
    assert mif_convert.cmd_to_jsonld(src, out) == 0
    err = capsys.readouterr().err.splitlines()
    assert len(err) == 2
    assert err[0].startswith(f"warning: {src}: top-level key 'history' ")
    assert err[1].startswith(f"warning: {src}: top-level key 'reviewedBy' ")
    assert all("extensions" in line for line in err)
    jsonld = json.loads(out.read_text())
    assert "history" not in jsonld and "reviewedBy" not in jsonld
    assert jsonld["title"] == "API rate limit"


def test_to_jsonld_strict_exits_1_and_writes_nothing(tmp_path, capsys):
    src = _concept(tmp_path, WITH_UNKNOWN)
    out = tmp_path / "out.jsonld"
    assert mif_convert.cmd_to_jsonld(src, out, strict=True) == 1
    captured = capsys.readouterr()
    assert captured.err.startswith(f"error: {src}: top-level key 'history' ")
    assert captured.out == ""
    assert not out.exists()


def test_to_jsonld_strict_passes_when_every_key_is_known(tmp_path, capsys):
    src = _concept(tmp_path, KNOWN_ONLY)
    out = tmp_path / "out.jsonld"
    assert mif_convert.cmd_to_jsonld(src, out, strict=True) == 0
    assert capsys.readouterr().err == ""
    assert out.exists()


# --------------------------------------------------------------------------- #
# to-markdown.                                                                 #
# --------------------------------------------------------------------------- #
def _jsonld(tmp_path: Path, extra: dict) -> Path:
    frontmatter, body = mif_convert.parse_markdown(KNOWN_ONLY)
    jsonld = mif_convert.md_to_jsonld(frontmatter, body)
    jsonld.update(extra)
    path = tmp_path / "in.jsonld"
    path.write_text(json.dumps(jsonld))
    return path


def test_to_markdown_warns_for_an_unknown_key_and_still_converts(tmp_path, capsys):
    src = _jsonld(tmp_path, {"history": {"head": "x"}})
    out = tmp_path / "out.md"
    assert mif_convert.cmd_to_markdown(src, out) == 0
    err = capsys.readouterr().err
    assert err.startswith(f"warning: {src}: top-level key 'history' ")
    frontmatter, _ = mif_convert.parse_markdown(out.read_text())
    assert "history" not in frontmatter
    assert frontmatter["title"] == "API rate limit"


def test_to_markdown_strict_exits_1_and_writes_nothing(tmp_path, capsys):
    src = _jsonld(tmp_path, {"history": {"head": "x"}})
    out = tmp_path / "out.md"
    assert mif_convert.cmd_to_markdown(src, out, strict=True) == 1
    assert capsys.readouterr().err.startswith("error: ")
    assert not out.exists()


def test_to_markdown_of_the_converters_own_output_prints_no_warning(tmp_path, capsys):
    src = _jsonld(tmp_path, {})
    assert mif_convert.cmd_to_markdown(src, tmp_path / "out.md", strict=True) == 0
    assert capsys.readouterr().err == ""


# --------------------------------------------------------------------------- #
# emit-jsonld.                                                                 #
# --------------------------------------------------------------------------- #
def test_emit_jsonld_warns_and_emits_every_concept(tmp_path, capsys):
    _concept(tmp_path, KNOWN_ONLY, "clean.md")
    bad = _concept(tmp_path, WITH_UNKNOWN, "stray.md")
    out_dir = tmp_path / "jsonld"
    assert mif_convert.cmd_emit_jsonld([tmp_path / "bundle"], out_dir) == 0
    err = capsys.readouterr().err.splitlines()
    assert [line.split(": top-level")[0] for line in err] == [f"warning: {bad}"] * 2
    assert sorted(p.name for p in out_dir.rglob("*.jsonld")) == ["clean.jsonld", "stray.jsonld"]


def test_emit_jsonld_strict_exits_1_and_writes_no_file_at_all(tmp_path, capsys):
    # `clean.md` sorts before `stray.md`: it must not be written either.
    _concept(tmp_path, KNOWN_ONLY, "clean.md")
    _concept(tmp_path, WITH_UNKNOWN, "stray.md")
    out_dir = tmp_path / "jsonld"
    assert mif_convert.cmd_emit_jsonld([tmp_path / "bundle"], out_dir, strict=True) == 1
    assert "error: " in capsys.readouterr().err
    assert not out_dir.exists()


# --------------------------------------------------------------------------- #
# roundtrip names the keys.                                                    #
# --------------------------------------------------------------------------- #
def test_roundtrip_failure_names_the_unknown_keys(tmp_path):
    src = _concept(tmp_path, WITH_UNKNOWN)
    message = mif_convert.roundtrip_file(src)
    assert message is not None
    assert "'history'" in message and "'reviewedBy'" in message


def test_roundtrip_passes_when_the_data_is_under_extensions(tmp_path):
    assert mif_convert.roundtrip_file(_concept(tmp_path, KNOWN_ONLY)) is None


# --------------------------------------------------------------------------- #
# The command line accepts --strict.                                           #
# --------------------------------------------------------------------------- #
def test_command_line_strict_flag(tmp_path, monkeypatch, capsys):
    src = _concept(tmp_path, WITH_UNKNOWN)
    for argv, code in (
        (["to-jsonld", str(src)], 0),
        (["to-jsonld", str(src), "--strict"], 1),
        (["emit-jsonld", str(tmp_path / "bundle"), "--out-dir", str(tmp_path / "o"), "--strict"], 1),
    ):
        monkeypatch.setattr(sys, "argv", ["mif_convert.py", *argv])
        with pytest.raises(SystemExit) as stop:
            mif_convert.main()
        assert stop.value.code == code, argv
        capsys.readouterr()
