#!/usr/bin/env python3
"""Regression suite: a validator checks every file, names the bad one, and never
reports success when it checked nothing."""
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import _ajv_common  # noqa: E402  (local module, path set above)
import okf_validate  # noqa: E402  (local module, path set above)
from _ontology_files import ontology_files  # noqa: E402  (local module, path set above)


def run(script, *args):
    # "npm ci" puts ajv in this folder.
    env = {**os.environ, "PATH": f"{ROOT / 'node_modules/.bin'}:{os.environ['PATH']}"}
    done = subprocess.run([sys.executable, str(ROOT / "scripts" / script), *map(str, args)], capture_output=True, text=True, env=env)
    return done.returncode, done.stdout + done.stderr


def concept(folder, name, fields="", body="Text", number=1):
    folder.mkdir(parents=True, exist_ok=True)
    head = f"id: 550e8400-e29b-41d4-a716-44665544000{number}\ntype: semantic\ncreated: 2026-01-01T00:00:00Z\n"
    (folder / f"{name}.md").write_text(f"---\n{head}{fields}---\n\n{body}\n")


USES_K = "relationships:\n- type: uses\n  target: /k.md\n"


def test_a_bad_file_does_not_hide_the_others(tmp_path):
    concept(tmp_path, "z", USES_K)
    (tmp_path / "a.md").write_text("---\nid: [x\n---\n\nText\n")
    (tmp_path / "b.md").write_text("---\n- a\n---\n\nText\n")
    (tmp_path / "c.md").symlink_to(tmp_path / "nowhere")
    concept(tmp_path, "d", "extensions: { x: !!binary aGk= }\n")
    errors, _, count = okf_validate.validate_bundle(tmp_path)
    assert count == 5
    assert [sum(f"{n}.md" in e for e in errors) > 0 for n in "abcdz"] == [True] * 5


def test_an_empty_bundle_fails(tmp_path):
    (tmp_path / "empty").mkdir()
    concept(tmp_path / "full", "a")
    assert run("okf_validate.py", tmp_path / "full")[0] == 0
    code, seen = run("okf_validate.py", tmp_path / "full", tmp_path / "empty")
    assert code == 1 and "nothing was checked" in seen


@pytest.mark.parametrize("value", ["\n  type: uses\n  target: /k.md", " 5", " text"])
def test_relationships_must_be_a_list(value, tmp_path):
    concept(tmp_path, "a", f"relationships:{value}\n")
    errors, _, _ = okf_validate.validate_bundle(tmp_path, resolve_links=True)
    assert any("must be a list" in e for e in errors)


def test_each_relationship_must_have_fields(tmp_path):
    concept(tmp_path, "a", "relationships:\n- derived-from /k.md\n")
    errors, _, _ = okf_validate.validate_bundle(tmp_path)
    assert len(errors) == 1 and "relationships[0]" in errors[0]


def test_broken_links(tmp_path):
    concept(tmp_path, "a", body="[Plan [draft]](/gone.md)\n\n```\n[Text](/path/to/target.md)\n```")
    _, warnings, _ = okf_validate.validate_bundle(tmp_path)
    assert len(warnings) == 1 and warnings[0].endswith("/gone.md")


@pytest.mark.parametrize(
    ("body", "errors"),
    [
        ("- uses [K [x]](/k.md)", 0),
        ("- uses [K [x](/k.md)", 0),
        ("```markdown\n- uses [Other](/other.md)\n```\n\n- uses [K](/k.md)", 0),
        ("~~~~\n```\n- uses [Other](/other.md)\n~~~~\n- uses [K](/k.md)", 0),
        ("- ```yaml\n  a: 1\n  ```\n- uses [K](/k.md)", 0),
        ("1. ~~~\n   - uses [Other](/other.md)\n   ~~~\n- uses [K](/k.md)", 0),
        ("```\n- uses [K](/k.md)", 0),
        ("```\n- step\n    ```\n- uses [Other](/other.md)\n    ```\n```\n- uses [K](/k.md)", 0),
        ("- uses [K](/k.md)\n- uses [K](/k.md)", 1),
        ("```\n- uses [K](/k.md)\n```", 1),
        ("- uses [K](/k.md)\n\n# Notes\n\n- uses [Other](/other.md)", 0),
        ("- see:\n\n      # a comment\n\n- uses [K](/k.md)", 0),
        ("- see:\n\n      ## a comment\n\n- uses [K](/k.md)", 0),
        ("- uses [K](/k.md)\n\n   ## Notes\n\n- uses [Other](/other.md)", 0),
        ("- uses [K](/k.md)\n\n### Notes\n\n- uses [Other](/other.md)", 1),
    ],
)
def test_the_relationships_section(body, errors, tmp_path):
    concept(tmp_path, "k", number=2)
    concept(tmp_path, "a", USES_K, f"## Relationships\n\n{body}")
    found, _, _ = okf_validate.validate_bundle(tmp_path)
    assert len(found) == errors
    assert "()" not in "".join(found)


def test_configuration(tmp_path, monkeypatch):
    concept(tmp_path, "a")
    config = tmp_path / ".mif/config.yaml"
    config.parent.mkdir()
    config.write_text("# only a comment\n")
    assert okf_validate.validate_bundle(tmp_path)[:2] == ([], [])
    config.write_bytes(b"namespaces: \xff\n")
    assert "could not be read" in okf_validate.validate_bundle(tmp_path)[0][0]
    config.write_text("namespaces: { farm: 'https://example.org/farm/' }\n")
    assert okf_validate.validate_bundle(tmp_path)[:2] == ([], [])
    monkeypatch.delitem(okf_validate.jsonschema.FormatChecker.checkers, "uri")
    assert "rfc3987" in okf_validate.validate_bundle(tmp_path)[1][0]
    config.write_text("namespaces: { farm: 2024-13-01 }\n")
    assert "invalid YAML" in okf_validate.validate_bundle(tmp_path)[0][0]


def ontology(path, oid, rest=""):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"ontology:\n  id: {oid}\n  version: 1.0.0\n{rest}")


def test_ontologies(tmp_path):
    good = tmp_path / "good"
    ontology(good / "base.ontology.yaml", "base", "entity_types:\n- { name: ship, base: semantic }\n")
    ontology(good / "domain/sea.ontology.yaml", "sea", "  extends: [base]\nentity_types:\n- { name: tug, base: semantic, subtype_of: [ship] }\n")
    code, seen = run("validate-ontologies.py", "--path", good)
    assert code == 0, seen

    # The copies that vendor-ontologies.py makes, one of them old.
    for copy in ("1.0.0", "latest", "v1"):
        ontology(good / copy / "base.ontology.yaml", "base")
    code, seen = run("validate-ontologies.py", "--path", good)
    assert code == 0, seen
    assert run("validate-ontologies.py", "--path", good / "latest")[0] == 0

    # An ontology that is only in a version folder is no copy.
    ontology(good / "v2/farm.ontology.yaml", "Not Valid")
    code, seen = run("validate-ontologies.py", "--path", good)
    assert code == 1 and "farm.ontology.yaml" in seen

    # Of an ontology that is only in version folders, the newest version counts.
    old = tmp_path / "old"
    ontology(old / "0.9.0/x.ontology.yaml", "Not Valid")
    ontology(old / "0.10.0/x.ontology.yaml", "x", "extra: 2026-01-01\n")
    code, seen = run("validate-ontologies.py", "--path", old)
    assert code == 0, seen

    bad = tmp_path / "bad"
    ontology(bad / "one.ontology.yaml", "same")
    ontology(bad / "domain/two.ontology.yaml", "same")
    twice = "entity_types:\n- { name: tug, base: semantic, subtype_of: [ghost] }\n- { name: tug, base: semantic }\n"
    ontology(bad / "domain/twice.ontology.yaml", "twice", twice)
    code, seen = run("validate-ontologies.py", "--path", bad)
    assert code == 1
    assert seen.count("'same' is also in") == 2 and "'tug' is defined 2 times" in seen


def test_what_the_relationships_of_an_ontology_state(tmp_path):
    ontology(tmp_path / "a.ontology.yaml", "a", "relationships:\n  next-to: { weight: 0.4 }\n  uses: { symmetric: true }\n  tied_to: {}\n")
    ontology(tmp_path / "b.ontology.yaml", "b", "relationships:\n  next-to: { weight: 0.4, symmetric: true, inverse: beside }\n")
    ontology(tmp_path / "c.ontology.yaml", "c", "  extends: [a, b]\n")
    code, seen = run("validate-ontologies.py", "--path", tmp_path)
    assert code == 0, seen
    for place in ("a.ontology.yaml: relationships.uses.symmetric", "a.ontology.yaml: relationships.tied_to", "b.ontology.yaml: relationships.next-to.inverse"):
        assert seen.count(f"WARNING: {place}: ") == 1, seen
    assert seen.count("WARNING") == 3

    ontology(tmp_path / "b.ontology.yaml", "b", "relationships:\n  next-to: { weight: 0.5 }\n")
    code, seen = run("validate-ontologies.py", "--path", tmp_path)
    assert code == 1 and "c.ontology.yaml:\n  - relationships.next-to.weight: " in seen


def test_a_declaration_that_does_not_hold_is_a_warning(tmp_path):
    concept(tmp_path, "a")
    (tmp_path / ".mif").mkdir()
    config = tmp_path / ".mif/config.yaml"
    config.write_text("relationship_types:\n- { name: Uses, inverse: Serves, weight: 0.5 }\n- { name: NextTo, namespace: farm, symmetric: true, inverse: Beside }\n")
    errors, warnings, _ = okf_validate.validate_bundle(tmp_path)
    assert errors == [] and [w.split(": ")[1] for w in warnings] == ["relationship_types[0].inverse", "relationship_types[1].inverse"]
    config.write_text("relationship_types: [{ name: Uses, weight: 1.5 }]\n")
    assert "1.5 is greater than the maximum" in okf_validate.validate_bundle(tmp_path)[0][0]


def test_an_ontology_whose_relationships_cannot_be_checked_is_named(tmp_path):
    ontology(tmp_path / "a.ontology.yaml", "a", "entity_types:\n- { name: tug, base: semantic, schema: { properties: { size: { type: string, minLength: '5' } } } }\n")
    code, seen = run("validate-ontologies.py", "--path", tmp_path)
    assert code == 0 and "WARNING: a.ontology.yaml: its relationships were not checked: entity_types.tug" in seen


def test_the_types_that_a_bundle_declares():
    declared = okf_validate._declared_types({"relationship_types": [
        {"name": "MoorsAt", "symmetric": True}, {"name": "MoorsAt", "weight": 0.5},
        {"name": "Passes", "namespace": "farm", "inverse": "passed_by"},
    ]})
    assert declared == {"moors-at": {"symmetric": True, "weight": 0.5}, "farm:passes": {"inverse": "farm:passed-by"}, "farm:passed-by": {}}
    twice = {"relationship_types": [{"name": "MoorsAt"}, {"name": "MoorsAt"}, {"name": "Uses"}]}
    assert okf_validate._repeated_type_warnings(twice) == ["config.yaml relationship_types: 'moors-at' is declared more than once"]


def test_a_conflict_that_a_missing_ontology_could_settle_is_a_warning(tmp_path):
    ontology(tmp_path / "x.ontology.yaml", "x", "  extends: [m]\nrelationships:\n  next-to: { weight: 0.5 }\n")
    ontology(tmp_path / "y.ontology.yaml", "y", "relationships:\n  next-to: { weight: 0.4 }\n")
    ontology(tmp_path / "z.ontology.yaml", "z", "  extends: [x, y]\n")
    code, seen = run("validate-ontologies.py", "--path", tmp_path)
    assert code == 0 and "WARNING: z.ontology.yaml: relationships.next-to.weight: " in seen, seen


@pytest.mark.parametrize("inverse", ["SupersededBy", "Superseded_By", "Superseded By", "superseded_by"])
def test_an_inverse_is_read_in_each_form(inverse):
    config = {"relationship_types": [{"name": "Supersedes", "inverse": inverse}]}
    assert okf_validate._declared_types(config)["supersedes"] == {"inverse": "superseded-by"}
    assert okf_validate._declaration_problems(config, okf_validate._ontology_check.Ontologies({}), set()) == []


def test_which_ontology_files_are_read(tmp_path):
    def read(*names):
        root = tmp_path / str(len(list(tmp_path.iterdir())))
        for name in names:
            ontology(root / f"{name}.ontology.yaml", "x")
        return [str(f.relative_to(root)).removesuffix(".ontology.yaml") for f in ontology_files([root, root / "sub"])]

    assert read("a", "latest/a", "1.0.0/a") == ["a"]
    assert read("1.0.0/a", "1.0.0-rc.1/a") == ["1.0.0/a"]
    assert read("1.9.0/a", "1.10.0/a") == ["1.10.0/a"]
    assert read("1.0.0/a", "v1/a", "latest/a") == ["latest/a"]
    assert read("latest/b/a", "latest/c/a", "1.0.0/c/a") == ["latest/b/a", "latest/c/a"]
    assert read("sub/a", "sub/latest/a") == ["sub/a"]


def test_containers(tmp_path):
    (tmp_path / "a.corpus.json").write_bytes(b'{"a": "\xff"}')
    (tmp_path / "b.corpus.json").write_text('{"@type": "MemoryCorpus", "records": 5}')
    (tmp_path / "c.corpus.json").write_text('{"@type": "MemoryCorpus", "records": null}')
    code, seen = run("validate_container.py", tmp_path)
    assert code == 1 and "Traceback" not in seen
    assert all(f"{n}.corpus.json" in seen for n in "abc")


def test_namespaces_are_listed(tmp_path):
    ontology(tmp_path / "domain/a.ontology.yaml", "a", "namespaces:\n  _semantic: { description: d }\n")
    code, seen = run("validate-namespaces.py", "--path", tmp_path)
    assert code == 0 and "successfully" not in seen
    assert "_procedural/lab-protocols (" in seen
    ontology(tmp_path / "b.ontology.yaml", "b", "namespaces:\n  2024: {}\n  no: {}\n  procedural: { children: { lab-protocols: {} } }\n")
    assert "_procedural/lab-protocols (" not in run("validate-namespaces.py", "--path", tmp_path)[1]


def test_an_ontology_that_cannot_be_read_is_named(tmp_path):
    ontology(tmp_path / "a.ontology.yaml", "a", "namespaces: { _procedural: { children: { lab-protocols: { children: } } } }\n")
    (tmp_path / "b.ontology.yaml").write_text("- a list\n")
    _, seen = run("validate-namespaces.py", "--path", tmp_path)
    assert "warning:" in seen and "b.ontology.yaml" in seen
    assert "_procedural/lab-protocols (" not in seen


def test_an_ontology_with_a_repeated_key_is_an_error(tmp_path):
    ontology(tmp_path / "a.ontology.yaml", "a", "relationships: {}\nrelationships: {}\n")
    code, seen = run("validate-ontologies.py", "--path", tmp_path)
    assert code == 1 and "'relationships' is there twice" in seen


def test_a_large_batch_is_checked_in_groups(monkeypatch):
    calls = []

    def fake_run(cmd, **_):
        calls.append(cmd.count("-d"))
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(_ajv_common.subprocess, "run", fake_run)
    monkeypatch.setattr(_ajv_common, "BATCH_SIZE", 2)
    names = {f"r{i}": {} for i in range(5)}
    assert _ajv_common.ajv_validate_batch(ROOT / "schema/mif.schema.json", names) == {n: [] for n in names}
    assert calls == [2, 2, 1]


def test_a_link_with_parentheses_or_an_encoded_space(tmp_path):
    concept(tmp_path, "k_(v2)", number=2)
    concept(tmp_path, "my plan", number=3)
    fields = "relationships:\n- type: derived-from\n  target: /k_(v2).md\n- type: derived-from\n  target: /my%20plan.md\n"
    body = "([K](/k_(v2).md)) and ([gone](/gone.md)) and [odd](/a%00.md)\n\n## Relationships\n\n- derived-from [K](/k_(v2).md)\n- derived-from [P](/my%20plan.md)"
    concept(tmp_path, "a", fields, body)
    errors, warnings, _ = okf_validate.validate_bundle(tmp_path)
    assert errors == []
    assert [w.split("-> ")[1] for w in warnings] == ["/gone.md", "/a%00.md"]
    later = tmp_path / "my plan.md"
    later.write_text(later.read_text().replace("2026-01-01", "2026-02-01"))
    assert any("my%20plan" in w or "my plan" in w for w in okf_validate.validate_bundle(tmp_path)[1])


def test_an_impossible_date_does_not_stop_the_list_of_namespaces(tmp_path):
    (tmp_path / "a.memory.md").write_text("---\ncreated: 2024-13-01\n---\n")
    spec = importlib.util.spec_from_file_location("namespaces", ROOT / "scripts/validate-namespaces.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.extract_frontmatter(tmp_path / "a.memory.md") is None


def test_a_container_that_cannot_be_opened_is_named(tmp_path):
    (tmp_path / "a.corpus.json").symlink_to(tmp_path / "nowhere")
    (tmp_path / "b.corpus.json").write_text("[")
    code, seen = run("validate_container.py", tmp_path)
    assert code == 1 and "Traceback" not in seen
    assert "a.corpus.json: could not be read" in seen and "b.corpus.json: invalid JSON" in seen


@pytest.mark.parametrize(
    ("older", "newer"),
    [("1.0.0-rc.9", "1.0.0-rc.10"), ("1.0.0-rc.1", "1.0.0+b1"), ("1.0.0-1", "1.0.0-alpha"), ("1.0.0-rc", "1.0.0-rc.1"),
     ("1.0.0-rc.10", "1.0.0"), ("1.0.0+b1", "1.0.1-rc.1"), ("1.9.0", "v1"), ("v1", "2.0.0-rc.1"), ("2.0.0", "latest")],
)
def test_the_newest_version_folder_is_read(older, newer, tmp_path):
    for folder in (older, newer):
        ontology(tmp_path / folder / "a.ontology.yaml", "a")
    assert ontology_files([tmp_path]) == [tmp_path / newer / "a.ontology.yaml"]


def test_a_general_message_is_no_error_of_a_valid_record(monkeypatch):
    def fake_run(cmd, **_):
        good, bad, cut, _silent = [cmd[i + 1] for i, part in enumerate(cmd) if part == "-d"]
        return subprocess.CompletedProcess(cmd, 1, f"{good} valid\n", f"npm warn something\n{bad} invalid\n[ wrong ]\n{cut} invalid\n")

    monkeypatch.setattr(_ajv_common.subprocess, "run", fake_run)
    seen = _ajv_common.ajv_validate_batch(ROOT / "schema/mif.schema.json", {"good": {}, "bad": {}, "cut": {}, "silent": {}})
    assert seen["good"] == []
    assert any("wrong" in line for line in seen["bad"]) and "npm warn something" in seen["bad"]
    for name in ("cut", "silent"):
        assert any("without an error or a valid result" in line for line in seen[name])


def test_two_ontologies_with_one_address_are_an_error(tmp_path):
    for name in ("east", "west"):
        (tmp_path / f"{name}.ontology.yaml").write_text(
            f"ontology: {{ id: {name}, version: 1.0.0, base_uri: 'https://example.org/harbor/' }}\n"
        )
    code, seen = run("validate-ontologies.py", "--path", tmp_path)
    assert code == 1 and seen.count("the address 'https://example.org/harbor/' is also in") == 2
