#!/usr/bin/env python3
"""Regression suite: what mif_convert.py does with the body and the type."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import mif_convert  # noqa: E402  (local module, path set above)

HEAD = "---\nid: 550e8400-e29b-41d4-a716-446655440000\ntype: semantic\ncreated: 2026-01-01T00:00:00Z\n---\n"


@pytest.mark.parametrize(
    ("body", "content"),
    [
        ("\n    code line one\n    code line two\n", "    code line one\n    code line two"),
        ("\n  \n\t\nText\n", "Text"),
        ("\r\n\r\nText\r\n", "Text"),
        ("\nText  \n\n\n", "Text"),
        ("", ""),
        ("\n\n", ""),
    ],
    ids=["indented-code", "blank-lines", "crlf", "trailing-space", "empty", "only-blank"],
)
def test_body_keeps_its_first_indentation(body, content, tmp_path):
    frontmatter, parsed = mif_convert.parse_markdown(HEAD + body)
    assert mif_convert.md_to_jsonld(frontmatter, parsed)["content"] == content
    concept = tmp_path / "a.md"
    concept.write_text(HEAD + body, newline="")
    assert mif_convert.roundtrip_file(concept) is None


def test_memory_type_alone_becomes_type():
    frontmatter, _ = mif_convert.jsonld_to_md({"memoryType": "episodic", "content": "x"})
    assert frontmatter["type"] == "episodic"


def test_concept_type_wins_over_memory_type():
    frontmatter, _ = mif_convert.jsonld_to_md({"conceptType": "semantic", "memoryType": "episodic"})
    assert frontmatter["type"] == "semantic"


def bundle(root, name, **files):
    folder = root / name
    folder.mkdir(parents=True)
    for stem, text in files.items():
        (folder / f"{stem}.md").write_text(text)
    return folder


def with_field(line):
    return HEAD.replace("type: semantic\n", f"type: semantic\n{line}\n") + "\nText\n"


def test_two_bundles_with_one_folder_name_do_not_overwrite_each_other(tmp_path, capsys):
    bundles = [bundle(tmp_path / side, "kb", a=HEAD + f"\n{side}\n") for side in ("left", "right")]
    assert mif_convert.cmd_emit_jsonld(bundles, tmp_path / "out") == 1
    assert "same output file" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("text", ["---\nid: [x\n---\n\nText\n", "---\n- a\n---\n\nText\n", with_field("extensions: { x: .nan }"), with_field("extensions: { x: !!binary aGk= }")],
                         ids=["bad-yaml", "a-list", "not-a-number", "binary"])
def test_a_file_that_cannot_be_converted_is_named(text, tmp_path, capsys):
    kb = bundle(tmp_path, "kb", bad=text, good=HEAD + "\nText\n")
    assert mif_convert.cmd_roundtrip([kb]) == 1
    seen = capsys.readouterr().out
    assert "bad.md" in seen and "tested 2 concept(s)" in seen
    assert mif_convert.cmd_to_jsonld(kb / "bad.md", tmp_path / "bad.jsonld") == 1
    assert mif_convert.cmd_emit_jsonld([kb], tmp_path / "out") == 1
    assert "bad.md" in capsys.readouterr().err
    assert not (tmp_path / "bad.jsonld").exists() and not (tmp_path / "out").exists()


def test_a_round_trip_that_tests_nothing_fails(tmp_path):
    assert mif_convert.cmd_roundtrip([bundle(tmp_path, "empty")]) == 1
    kb = bundle(tmp_path, "kb", a=HEAD)
    assert mif_convert.cmd_roundtrip([kb]) == 0
    assert mif_convert.cmd_roundtrip([kb, tmp_path / "empty"]) == 1
    assert mif_convert.cmd_roundtrip([kb, tmp_path / "missing"]) == 1


def test_an_export_of_nothing_fails(tmp_path, capsys):
    kb = bundle(tmp_path, "kb", a=HEAD)
    for other in (bundle(tmp_path, "empty"), tmp_path / "missing"):
        assert mif_convert.cmd_emit_jsonld([kb, other], tmp_path / "out") == 1
        assert str(other) in capsys.readouterr().err and not (tmp_path / "out").exists()


def test_a_file_that_cannot_be_opened_is_named(tmp_path, capsys):
    kb = bundle(tmp_path, "kb", good=HEAD)
    (kb / "gone.md").symlink_to(tmp_path / "nowhere")
    assert mif_convert.cmd_roundtrip([kb]) == 1
    assert "gone.md" in capsys.readouterr().out
    assert mif_convert.cmd_emit_jsonld([kb], tmp_path / "out") == 1
    assert "gone.md" in capsys.readouterr().err


def test_to_markdown_on_the_screen_and_with_wrong_input(tmp_path, capsys):
    source, target = tmp_path / "a.jsonld", tmp_path / "a.md"
    for text in ("no JSON", "[]"):
        source.write_text(text)
        assert mif_convert.cmd_to_markdown(source, None) == 1
        assert "a.jsonld" in capsys.readouterr().err
    source.write_text(mif_convert.to_json(mif_convert.md_to_jsonld(*mif_convert.parse_markdown(HEAD + "\nText\n"))))
    mif_convert.cmd_to_markdown(source, target)
    capsys.readouterr()
    assert mif_convert.cmd_to_markdown(source, None) == 0
    assert capsys.readouterr().out == target.read_text()


def test_a_date_as_a_key_and_an_empty_modified(tmp_path):
    frontmatter, body = mif_convert.parse_markdown(with_field("modified:\nextensions: { 2026-01-01: x }"))
    projection = mif_convert.md_to_jsonld(frontmatter, body)
    assert projection["extensions"] == {"2026-01-01": "x"}
    assert projection["timestamp"] == "2026-01-01T00:00:00Z"


def test_a_byte_order_mark_is_skipped():
    assert mif_convert.parse_markdown("\ufeff" + HEAD)[0]["type"] == "semantic"


def test_a_configuration_that_is_not_utf8_gives_no_namespaces(tmp_path):
    (tmp_path / ".mif").mkdir()
    (tmp_path / ".mif/config.yaml").write_bytes(b"namespaces: \xff\n")
    assert mif_convert.bundle_namespaces(tmp_path) == {}


def test_an_impossible_date_is_named_and_gives_no_namespaces(tmp_path):
    (tmp_path / ".mif").mkdir()
    (tmp_path / ".mif/config.yaml").write_text("namespaces: { a: 2024-13-01 }\n")
    assert mif_convert.bundle_namespaces(tmp_path) == {}
    with pytest.raises(ValueError, match="not valid YAML"):
        mif_convert.parse_markdown(with_field("modified: 2024-13-01"))


@pytest.mark.parametrize("text", ['{"@id": 5}', '{"content": ["x"]}', '{"content": null}'])
def test_to_markdown_names_a_value_that_is_not_text(text, tmp_path, capsys):
    source = tmp_path / "a.jsonld"
    source.write_text(text)
    assert mif_convert.cmd_to_markdown(source, tmp_path / "a.md") == 1
    assert "a.jsonld" in capsys.readouterr().err
    assert not (tmp_path / "a.md").exists()


@pytest.mark.parametrize(("place", "given", "name"), [("b", ".", "b"), ("b/sub", "..", "b"), (".", "link", "link"), (".", "inner/..", "b")])
def test_emit_writes_to_a_folder_with_the_name_of_the_bundle(place, given, name, tmp_path, monkeypatch):
    (tmp_path / "b/sub").mkdir(parents=True)
    (tmp_path / "b/a.md").write_text(HEAD + "\nText\n")
    (tmp_path / "link").symlink_to(tmp_path / "b")
    (tmp_path / "inner").symlink_to(tmp_path / "b/sub")
    monkeypatch.chdir(tmp_path / place)
    assert mif_convert.cmd_emit_jsonld([Path(given)], tmp_path / "out") == 0
    assert [str(p.relative_to(tmp_path / "out")) for p in (tmp_path / "out").rglob("*.jsonld")] == [f"{name}/a.jsonld"]
