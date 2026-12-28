#!/usr/bin/env python3
"""Regression suite: the converter, the validator, and the specification agree where
they meet."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import mif_convert  # noqa: E402  (local module, path set above)
import okf_validate  # noqa: E402  (local module, path set above)

ID = "550e8400-e29b-41d4-a716-44665544000"
PROJECTION = {
    "@context": mif_convert.CONTEXT_URL,
    "@type": "Concept",
    "@id": f"urn:mif:{ID}0",
    "conceptType": "semantic",
    "created": "2026-01-01T00:00:00Z",
    "timestamp": "2026-01-01T00:00:00Z",
    "summary": "Short",
    "description": "Short",
    "content": "Text",
}


def concept(folder, name="a", fields="", body="Text", number=0):
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.md"
    head = f"id: {ID}{number}\ntype: semantic\ncreated: 2026-01-01T00:00:00Z\n"
    path.write_text(f"---\n{head}{fields}---\n\n{body}\n", encoding="utf-8")
    return path


def config(folder, text):
    (folder / ".mif").mkdir(parents=True, exist_ok=True)
    (folder / ".mif" / "config.yaml").write_text(text, encoding="utf-8")


def related(kind, metadata=""):
    fields = f"relationships:\n- type: {kind}\n  target: /b.md\n{metadata}"
    return {"fields": fields, "body": f"## Relationships\n\n- {kind} [B](/b.md)"}


REINFORCES = """relationship_types:
- name: Reinforces
  namespace: subcog
  inverse: ReinforcedBy
  properties:
  - { name: weight, type: decimal, range: [0, 1] }
"""


def test_the_inverse_of_a_declared_type_is_declared(tmp_path):
    config(tmp_path, REINFORCES)
    concept(tmp_path, "b", number=1)
    concept(tmp_path, **related("subcog:reinforced-by"))
    assert okf_validate.validate_bundle(tmp_path)[:2] == ([], [])
    concept(tmp_path, **related("subcog:reinforced-by", "  metadata: { 'subcog:weight': 5 }\n"))
    errors, _, _ = okf_validate.validate_bundle(tmp_path)
    assert len(errors) == 1 and "outside the declared range" in errors[0]
    concept(tmp_path, **related("subcog:reinforced"))
    errors, _, _ = okf_validate.validate_bundle(tmp_path)
    assert len(errors) == 1 and "is not declared" in errors[0]


def test_an_inverse_with_a_declaration_of_its_own_or_of_two_types():
    own = {"name": "ReinforcedBy", "namespace": "subcog"}
    first = {"name": "Reinforces", "namespace": "subcog", "inverse": "ReinforcedBy", "properties": [{"name": "x", "type": "date"}]}
    second = {**first, "name": "Backs"}
    registry, errors = okf_validate._custom_relationship_type_registry({"relationship_types": [own, first]})
    assert errors == [] and registry["subcog:reinforced-by"] is own
    registry, errors = okf_validate._custom_relationship_type_registry({"relationship_types": [first, second]})
    assert errors == [] and registry["subcog:reinforced-by"]["properties"] == []


def test_two_concepts_with_one_id_give_a_warning(tmp_path):
    concept(tmp_path, "a")
    concept(tmp_path, "b", number=1)
    assert okf_validate.validate_bundle(tmp_path)[:2] == ([], [])
    concept(tmp_path, "c")
    errors, warnings, _ = okf_validate.validate_bundle(tmp_path)
    assert errors == [] and len(warnings) == 1
    assert "c.md" in warnings[0] and "a.md" in warnings[0]


@pytest.mark.parametrize(
    ("change", "named"),
    [
        ({"@type": ["Concept", "https://example.org/Note"]}, "https://example.org/Note"),
        ({"@context": [mif_convert.CONTEXT_URL, {"farm": "https://example.org/farm/"}]}, "'farm'"),
        ({"@context": [mif_convert.CONTEXT_URL, "https://example.org/c.jsonld"]}, "https://example.org/c.jsonld"),
        ({"description": "Other"}, "'summary'"),
        ({"timestamp": "2026-02-02T00:00:00Z"}, "'modified' or 'created'"),
    ],
    ids=["class", "prefix", "context", "description", "timestamp"],
)
def test_to_markdown_names_what_it_drops(change, named, tmp_path, capsys):
    src, out = tmp_path / "a.jsonld", tmp_path / "a.md"
    src.write_text(json.dumps({**PROJECTION, **change}), encoding="utf-8")
    assert mif_convert.cmd_to_markdown(src, out, strict=True) == 1
    assert not out.exists()
    seen = capsys.readouterr().err
    assert seen.count("error:") == 1 and named in seen
    assert mif_convert.cmd_to_markdown(src, out) == 0
    assert out.exists() and capsys.readouterr().err.count("warning:") == 1


@pytest.mark.parametrize(
    "context",
    [
        mif_convert.CONTEXT_URL,
        [mif_convert.CONTEXT_URL],
        "https://mif-spec.dev/schema/1.6.0/context.jsonld",
        "https://modeled-information-format.github.io/MIF/schema/context.jsonld",
    ],
)
def test_to_markdown_says_nothing_when_nothing_is_lost(context, tmp_path, capsys):
    src = tmp_path / "a.jsonld"
    src.write_text(json.dumps({**PROJECTION, "@context": context, "@type": ["Concept", "Memory"]}), encoding="utf-8")
    assert mif_convert.cmd_to_markdown(src, tmp_path / "a.md", strict=True) == 0
    assert capsys.readouterr().err == ""


def test_the_tools_use_utf8_on_every_computer(tmp_path):
    # Without UTF-8 mode, the C locale of this process gives ASCII, as another
    # code page does on Windows.
    text = "Caf\u00e9 \u2192 \u65e5\u672c"
    config(tmp_path / "kb", f"# {text}\nnamespaces: {{ farm: 'https://example.org/farm/' }}\n")
    src = concept(tmp_path / "kb", fields=f"title: {text}\n", body=text)
    env = {**os.environ, "LC_ALL": "C", "PYTHONUTF8": "0", "PYTHONCOERCECLOCALE": "0"}
    env.pop("PYTHONIOENCODING", None)

    def run(script, *args):
        command = [sys.executable, str(ROOT / "scripts" / script), *map(str, args)]
        done = subprocess.run(command, capture_output=True, env=env)
        assert done.returncode == 0, done.stderr.decode()
        return done.stdout.decode("utf-8")

    run("okf_validate.py", tmp_path / "kb")
    run("mif_convert.py", "roundtrip", tmp_path / "kb")
    run("mif_convert.py", "emit-jsonld", tmp_path / "kb", "--out-dir", tmp_path / "out")
    emitted = tmp_path / "out" / "kb" / "a.jsonld"
    assert json.loads(emitted.read_text(encoding="utf-8"))["content"] == text
    assert json.loads(run("mif_convert.py", "to-jsonld", src))["title"] == text
    assert text in run("mif_convert.py", "to-markdown", emitted)


def test_a_link_that_is_too_long_is_a_broken_link(tmp_path, monkeypatch):
    # Before Python 3.14, Path.exists() raises this error; later it returns False.
    exists = Path.exists

    def strict_exists(self, **options):
        if len(self.name) > 255:
            raise OSError(63, "File name too long")
        return exists(self, **options)

    monkeypatch.setattr(Path, "exists", strict_exists)
    long = "a" * 300
    concept(tmp_path, fields=f"relationships:\n- type: derived-from\n  target: /{long}.md\n",
            body=f"## Relationships\n\n- derived-from [B](/{long}.md)")
    errors, warnings, _ = okf_validate.validate_bundle(tmp_path)
    assert errors == [] and len(warnings) == 1 and "broken link" in warnings[0]


@pytest.mark.parametrize(
    ("fields", "key", "line"),
    [
        ("title: A\ntitle: B\n", "title", 6),
        ("extensions:\n  x: 1\n  y: 2\n  x: 3\n", "x", 8),
        ("tags:\n- { k: 1, 'k': 2 }\n", "k", 6),
    ],
    ids=["top-level", "nested", "in-a-list"],
)
def test_a_repeated_key_is_refused(fields, key, line, tmp_path):
    src = concept(tmp_path, fields=fields)
    with pytest.raises(ValueError, match=f"'{key}' is there twice, again in line {line}$"):
        mif_convert.parse_markdown(src.read_text(encoding="utf-8"))
    errors, _, _ = okf_validate.validate_bundle(tmp_path)
    assert len(errors) == 1 and key in errors[0]


def test_merge_keys_and_aliases_are_no_repeated_keys(tmp_path):
    src = concept(tmp_path, fields=(
        "extensions:\n  a: &a { k: 1, m: 1 }\n  b: &b { <<: *a, k: 2 }\n"
        "  c: { <<: *b, k: 3 }\n  d: *a\n"
    ))
    frontmatter, _ = mif_convert.parse_markdown(src.read_text(encoding="utf-8"))
    assert frontmatter["extensions"]["b"] == {"k": 2, "m": 1}
    assert frontmatter["extensions"]["c"] == {"k": 3, "m": 1}


def test_a_bundle_that_gives_no_usable_prefixes_stops_the_converter(tmp_path, capsys):
    src, out = concept(tmp_path / "kb"), tmp_path / "a.jsonld"
    assert mif_convert.cmd_to_jsonld(src, out, tmp_path / "nowhere") == 1
    assert "not found" in capsys.readouterr().err
    config(tmp_path / "kb", "namespaces: { farm: 5 }\n")
    assert mif_convert.cmd_to_jsonld(src, out, tmp_path / "kb") == 1
    assert "'farm'" in capsys.readouterr().err
    assert mif_convert.cmd_emit_jsonld([tmp_path / "kb"], tmp_path / "out") == 1
    assert "'farm'" in capsys.readouterr().err
    assert not out.exists() and not (tmp_path / "out").exists()


def test_output_that_cannot_be_written_is_reported(tmp_path, capsys):
    src = concept(tmp_path / "kb")
    assert mif_convert.cmd_to_jsonld(src, tmp_path / "no" / "a.jsonld") == 1
    projection = tmp_path / "a.jsonld"
    projection.write_text(json.dumps(PROJECTION), encoding="utf-8")
    assert mif_convert.cmd_to_markdown(projection, tmp_path / "no" / "a.md") == 1
    (tmp_path / "file").write_text("")
    assert mif_convert.cmd_emit_jsonld([tmp_path / "kb"], tmp_path / "file") == 1
    seen = capsys.readouterr().err
    assert seen.count("could not be written") == 3 and "Stopped after 0 of 1" in seen


def test_text_that_utf8_cannot_hold_empties_no_file(tmp_path, capsys):
    out = tmp_path / "a.md"
    out.write_text("old")
    assert mif_convert.write_output(out, "\ud800") == 1
    assert out.read_text() == "old" and "could not be written" in capsys.readouterr().err


def test_a_key_that_is_a_number_is_named(tmp_path, capsys):
    src = concept(tmp_path / "kb", fields="extensions:\n  years:\n  - { 2024: a }\n")
    assert mif_convert.cmd_to_jsonld(src, tmp_path / "a.jsonld") == 0
    assert "'extensions.years[0].2024'" in capsys.readouterr().err
    assert mif_convert.cmd_emit_jsonld([tmp_path / "kb"], tmp_path / "out") == 0
    assert "'extensions.years[0].2024'" in capsys.readouterr().err
    assert "'extensions.years[0].2024'" in mif_convert.roundtrip_file(src)


def test_a_limit_that_is_never_applied_gives_a_warning(tmp_path):
    config(tmp_path, """relationship_types:
- name: Feeds
  namespace: farm
  properties:
  - { name: note, type: string, range: [0, 1] }
  - { name: count, type: integer, enum: ["1"] }
  - { name: kind, type: string, enum: [a] }
  - { name: share, type: decimal, range: [0, 1] }
""")
    concept(tmp_path)
    errors, warnings, _ = okf_validate.validate_bundle(tmp_path)
    assert errors == [] and len(warnings) == 2
    assert "'range' of the property 'note'" in warnings[0] and "'enum' of the property 'count'" in warnings[1]


@pytest.mark.parametrize(
    ("value", "valid"),
    [("2025-10-15", True), ("2025-W42", False), ("2025-W42-3", False), ("20251015", False), ("2025-02-30", False)],
)
def test_a_date_has_one_form(value, valid):
    assert okf_validate._check_property_type(value, "date")[0] is valid


def test_a_message_with_a_character_that_utf8_cannot_hold_is_printed(tmp_path):
    src = tmp_path / "a.jsonld"
    src.write_text(json.dumps({**PROJECTION, "\ud800": 1}), encoding="utf-8")
    command = [sys.executable, str(ROOT / "scripts" / "mif_convert.py"), "to-markdown", str(src)]
    done = subprocess.run(command, capture_output=True)
    assert done.returncode == 0 and b"top-level key '\\ud800'" in done.stderr


@pytest.mark.parametrize("tag", ["!!seq", "!!map"])
def test_a_key_that_is_a_collection_is_reported(tag, tmp_path):
    concept(tmp_path, fields=f"extensions:\n  {tag} x: 1\n")
    errors, _, _ = okf_validate.validate_bundle(tmp_path)
    assert len(errors) == 1 and "not valid YAML" in errors[0]


def test_a_dropped_key_is_not_also_named_as_converted(tmp_path, capsys):
    src = concept(tmp_path, fields="custom: { 1: a }\n")
    assert mif_convert.cmd_to_jsonld(src, tmp_path / "a.jsonld") == 0
    seen = capsys.readouterr().err
    assert seen.count("warning:") == 1 and "was dropped" in seen
