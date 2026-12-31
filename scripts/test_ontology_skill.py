#!/usr/bin/env python3
"""The ontology skill: its validator fails a wrong file, its scaffold is valid,
and the packaged copy is the current one. Needs bash, yq (version 4), and jq.
One test needs a yq that can read merge keys by the YAML rule."""
import json
import os
import shutil
import subprocess
import zipfile
from pathlib import Path

import jsonschema
import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / ".claude" / "skills" / "ontology-manager"
SCHEMA = ROOT / "schema" / "ontology" / "ontology.schema.json"


def run(script: str, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["bash", str(SKILL / "scripts" / script), *args], capture_output=True, text=True, timeout=60, env=env
    )


def scaffold(tmp_path: Path) -> Path:
    result = run("scaffold_ontology.sh", "my-domain", "0.1.0", "--extends", "mif-base")
    assert result.returncode == 0, result.stderr
    path = tmp_path / "my-domain.ontology.yaml"
    path.write_text(result.stdout)
    return path


def test_scaffold_is_valid_and_its_relationships_are_usable(tmp_path):
    path = scaffold(tmp_path)
    ontology = yaml.safe_load(path.read_text())
    jsonschema.validate(ontology, json.loads(SCHEMA.read_text()))
    assert set(ontology["relationships"]) == {"relates-to", "derived-from"}
    result = run("validate_ontology.sh", str(path))
    assert result.returncode == 0, result.stdout


def test_the_skill_names_the_packages_of_the_validator():
    """validate-ontologies.py needs both, also where ajv checks the schema."""
    line = next(one for one in (SKILL / "SKILL.md").read_text().splitlines() if "beside ajv" in one)
    assert "pip install pyyaml jsonschema" in line


def test_validator_counts_errors_in_names_and_base_types(tmp_path):
    path = scaffold(tmp_path)
    ontology = yaml.safe_load(path.read_text())
    ontology["entity_types"] = [{"name": "Bad_Name", "base": "bogus"}, {"name": "good", "base": "semantic"}]
    path.write_text(yaml.safe_dump(ontology))
    result = run("validate_ontology.sh", str(path))
    assert result.returncode == 1
    assert "Result: 2 error(s)" in result.stdout
    assert "Status: INVALID" in result.stdout


def test_a_missing_python_package_is_not_an_error_in_the_file(tmp_path):
    path = scaffold(tmp_path)
    hidden = tmp_path / "hidden"
    hidden.mkdir()
    (hidden / "jsonschema.py").write_text("raise ImportError('hidden by the test')")
    # Only a missing package leads to ajv, so its mark shows that the package was missing.
    ajv = hidden / "ajv"
    real = shutil.which("ajv")
    check = f"exec '{real}' \"$@\"" if real else "echo 'Cannot find module'; exit 1"
    ajv.write_text(f"#!/bin/sh\ntouch '{tmp_path}/used'\n{check}\n")
    ajv.chmod(0o755)
    env = {**os.environ, "PYTHONPATH": str(hidden), "PATH": f"{hidden}:{os.environ['PATH']}"}
    result = run("validate_ontology.sh", str(path), str(SCHEMA), env=env)
    assert (tmp_path / "used").exists()
    assert result.returncode == 0, result.stdout
    assert "Traceback" not in result.stdout + result.stderr
    assert "NOT checked against the JSON Schema" in result.stdout or "JSON Schema validation passed" in result.stdout


def test_ajv_without_its_formats_is_not_an_error_in_the_file(tmp_path):
    path = scaffold(tmp_path)
    (tmp_path / "jsonschema.py").write_text("raise ImportError('hidden by the test')")
    ajv = tmp_path / "ajv"
    ajv.write_text("#!/bin/sh\necho \"error: Cannot find module 'ajv-formats'\" >&2\nexit 1\n")
    ajv.chmod(0o755)
    env = {**os.environ, "PYTHONPATH": str(tmp_path), "PATH": f"{tmp_path}:{os.environ['PATH']}"}
    result = run("validate_ontology.sh", str(path), str(SCHEMA), env=env)
    assert result.returncode == 0, result.stdout
    assert "NOT checked against the JSON Schema" in result.stdout


def test_package_holds_the_current_files():
    # The files that Git tracks: a computer adds its own, such as .DS_Store.
    listed = subprocess.run(["git", "-C", str(SKILL), "ls-files", "-z"], capture_output=True, text=True, check=True)
    current = {f"ontology-manager/{name}": (SKILL / name).read_bytes() for name in listed.stdout.split("\0") if name}
    with zipfile.ZipFile(ROOT / ".github" / "releases" / "ontology-manager.skill") as package:
        packaged = {name: package.read(name) for name in package.namelist()}
    assert packaged == current


def ontology_file(tmp_path: Path, text: str, name: str = "a.ontology.yaml") -> Path:
    path = tmp_path / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("ontology:\n  id: a\n  version: 1.0.0\n" + text)
    return path


def check(tmp_path: Path, text: str, *args: str) -> tuple[int, str]:
    result = run("validate_ontology.sh", str(ontology_file(tmp_path, text)), *args)
    return result.returncode, result.stdout + result.stderr


def test_a_pattern_is_never_run_as_code(tmp_path):
    mark = tmp_path / "ran"
    pattern = f"''');open('{mark}','w');(r'''x"
    code, seen = check(tmp_path, yaml.safe_dump({"discovery": {"content_patterns": [{"pattern": pattern}, {"pattern": "don'"}]}}))
    assert not mark.exists()
    assert "2 checked" in seen and "don'" not in seen


def test_modules_beside_the_input_are_not_loaded(tmp_path):
    path = ontology_file(tmp_path, "discovery: { content_patterns: [{ pattern: x }] }\n")
    for name in ("json", "re", "jsonschema"):
        (tmp_path / f"{name}.py").write_text(f"open({str(tmp_path / 'ran')!r}, 'w')")
    command = ["bash", str(SKILL / "scripts/validate_ontology.sh"), str(path), str(SCHEMA)]
    result = subprocess.run(command, capture_output=True, text=True, cwd=tmp_path, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr
    assert not (tmp_path / "ran").exists()


def test_addresses_that_cannot_be_checked_count_as_a_warning(tmp_path):
    hidden = tmp_path / "hidden"
    hidden.mkdir()
    for name in ("rfc3987", "rfc3986_validator", "rfc3987_syntax"):
        (hidden / f"{name}.py").write_text("raise ImportError('hidden by the test')")
    result = run("validate_ontology.sh", str(ontology_file(tmp_path, "")), str(SCHEMA), env={**os.environ, "PYTHONPATH": str(hidden)})
    assert result.returncode == 0 and "0 error(s), 1 warning(s)" in result.stdout


def test_the_converter_beside_the_input_is_not_run(tmp_path):
    path = ontology_file(tmp_path, "")
    (tmp_path / "schema/ontology").mkdir(parents=True)
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts/yaml2jsonld.py").write_text(f"open({str(tmp_path / 'ran')!r}, 'w')")
    result = run("convert_format.sh", "yaml2jsonld", str(path))
    assert result.returncode == 0 and not (tmp_path / "ran").exists()
    exported = json.loads((tmp_path / "a.ontology.jsonld").read_text())
    assert exported["@id"] == "mif:ontology/a"


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("discovery: { file_patterns: [{ pattern: '([a' }] }\n", "Invalid regex"),
        ("entity_types: [{ base: semantic }]\n", "has no name"),
        ("entity_types: [{ name: t, base: semantic }, { base: semantic }]\n", "has no name"),
        ("traits: { ab: {} }\nentity_types: [{ name: t, base: semantic, traits: ['a.'] }]\n", "'a.' referenced"),
        ("namespaces: { semantic: { type_hint: wrong } }\n", "Invalid type_hint: 'wrong'"),
        ("---\nother: 1\n", "more than one YAML document"),
        ("discovery: { content_patterns: [text, { pattern: '(' }] }\n", "Discovery patterns cannot be read"),
        ("entity_types: [{ name: t, base: semantic, traits: audit }]\n", "Trait references cannot be read"),
        ("traits: { x: { extends: [nosuch] } }\n", "'nosuch' referenced"),
    ],
)
def test_validator_reports(text, message, tmp_path):
    code, seen = check(tmp_path, text)
    assert code == 1 and message in seen
    assert "cannot be read" not in message or f"OK:    {message.split(' cannot')[0]}" not in seen


def without(tmp_path: Path, tool: str) -> dict[str, str]:
    """An environment in which one program is missing."""
    folder = tmp_path / "bin"
    folder.mkdir(parents=True)
    for name in ("bash", "yq", "jq", "python3", "grep", "sort", "mktemp", "rm", "head", "cat"):
        if name != tool:
            (folder / name).symlink_to(shutil.which(name))
    return {**os.environ, "PATH": str(folder)}


def test_a_missing_program_is_reported(tmp_path):
    path = str(ontology_file(tmp_path, "discovery: { content_patterns: [{ pattern: x }] }\n"))
    result = run("validate_ontology.sh", path, env=without(tmp_path / "a", "jq"))
    assert result.returncode == 1 and "jq is missing" in result.stdout
    result = run("validate_ontology.sh", path, env=without(tmp_path / "b", "python3"))
    assert result.returncode == 0 and "0 error(s), 1 warning(s)" in result.stdout


def test_traits_of_a_parent_are_named(tmp_path):
    code, seen = check(tmp_path, "  extends: [b]\ntraits: { own: {} }\nentity_types: [{ name: t, base: semantic, traits: [own, mispelt] }]\n")
    assert code == 0 and "must define: mispelt\n" in seen


def test_text_stays_text_in_yaml(tmp_path):
    source = {"ontology": {"id": "a"}, "x": ["no", "yes", "on", "12:30:00", "1.0", "a\nb", ""], "on": {"y": 1, "2026-01-01": True}}
    path = tmp_path / "a.json"
    path.write_text(json.dumps(source))
    assert run("convert_format.sh", "json2yaml", str(path)).returncode == 0
    assert yaml.safe_load((tmp_path / "a.yaml").read_text()) == source


def test_two_documents_are_refused(tmp_path):
    path = str(ontology_file(tmp_path, "---\nother: 1\n"))
    for args in (["convert_format.sh", "yaml2json", path], ["convert_format.sh", "yaml2jsonld", path], ["inspect_ontology.sh", path]):
        result = run(*args)
        assert result.returncode == 1 and "more than one YAML document" in result.stderr
    assert len(list(tmp_path.iterdir())) == 1


def test_a_field_may_be_named_type_hint(tmp_path):
    text = "entity_types: [{ name: t, base: semantic, schema: { properties: { type_hint: { type: string } } } }]\n"
    assert check(tmp_path, text, str(SCHEMA))[0] == 0


def test_the_schema_check(tmp_path):
    assert check(tmp_path, "", str(tmp_path / "missing.json"))[0] == 1
    code, seen = check(tmp_path, "  schema_url: not an address\n", str(SCHEMA))
    assert code == 1 and "not an address" in seen


def test_conversion_names_and_equal_paths(tmp_path):
    path = ontology_file(tmp_path, "", "plain.yaml")
    assert run("convert_format.sh", "yaml2json", str(path)).returncode == 0
    json_file = tmp_path / "plain.json"
    assert json.loads(json_file.read_text())["ontology"]["id"] == "a"
    path.unlink()
    assert run("convert_format.sh", "json2yaml", str(json_file)).returncode == 0
    assert path.read_text().startswith("ontology:")
    assert run("convert_format.sh", "yaml2json", str(path), str(path)).returncode == 0
    assert json.loads(path.read_text())["ontology"]["id"] == "a"
    good = json_file.read_text()
    path.write_text("a: [\n")
    assert run("convert_format.sh", "yaml2json", str(path), str(json_file)).returncode != 0
    assert json_file.read_text() == good


def test_a_copy_outside_a_checkout_names_the_ontology_context(tmp_path):
    copy = tmp_path / "x/skills/ontology-manager/scripts/convert_format.sh"
    copy.parent.mkdir(parents=True)
    shutil.copy(SKILL / "scripts/convert_format.sh", copy)
    path = ontology_file(tmp_path, "")
    subprocess.run(["bash", str(copy), "yaml2jsonld", str(path), str(tmp_path / "o")], check=True, capture_output=True)
    assert json.loads((tmp_path / "o").read_text())["@context"].endswith("/ontology/ontology.context.jsonld")


def test_summary(tmp_path):
    text = """
namespaces: { _semantic: { type_hint: semantic, children: { x: { description: X }, y: { description: Y } } } }
discovery: { patterns: [{ content_pattern: harbor, file_pattern: "**/*.py", suggest_entity: port }] }
"""
    path = str(ontology_file(tmp_path, text))
    seen = run("inspect_ontology.sh", path).stdout
    assert "Namespaces: 1 (2 children) | Discovery: 1 patterns" in seen
    assert seen.count("_semantic") == 1 and "port <- content /harbor/ <- file **/*.py\n" in seen  # the older form is still read
    assert json.loads(run("inspect_ontology.sh", path, "--section", "namespaces", "--json").stdout)["_semantic"]
    text = """
namespaces: { semantic: { children: { x: { children: { deep: { description: D } } } } } }
traits: { a: plain text, b: { description: B } }
discovery: { content_patterns: [{ pattern: c, suggest_entity: port }], file_patterns: [{ pattern: f, suggest_entity: dock }] }
"""
    seen = run("inspect_ontology.sh", str(ontology_file(tmp_path, text))).stdout
    for line in ("    x - no description", "      deep - D", "  a\n    plain text", "  b\n    B", "    port <- /c/", "    dock <- /f/"):
        assert line + "\n" in seen
    result = run("inspect_ontology.sh", path, "--section", "entites")
    assert result.returncode == 1 and result.stdout == ""


def test_scaffold_refuses_wrong_input():
    for args in (["my-domain"], ["my-domain", "0.1.0", "--extends", "Bad Name:x"]):
        result = run("scaffold_ontology.sh", *args)
        assert result.returncode == 1 and result.stdout == "" and result.stderr
    made = yaml.safe_load(run("scaffold_ontology.sh", "null", "0.1.0", "--extends", "no, b").stdout)["ontology"]
    assert (made["id"], made["extends"]) == ("null", ["no", "b"])


def test_the_skill_behind_a_symbolic_link_uses_its_checkout(tmp_path):
    (tmp_path / "skill").symlink_to(SKILL)
    command = ["bash", str(tmp_path / "skill/scripts/convert_format.sh"), "yaml2jsonld", str(ontology_file(tmp_path, ""))]
    result = subprocess.run(command, capture_output=True, text=True, timeout=60)
    assert result.returncode == 0 and "Warning" not in result.stderr
    assert json.loads((tmp_path / "a.ontology.jsonld").read_text())["@id"] == "mif:ontology/a"


MERGE = "x-1: &one { base: semantic, name: wrong }\nx-2: &two { base: wrong }\nentity_types:\n- name: ship\n  <<: [*one, *two]\n"


def test_a_key_wins_over_a_merge_key(tmp_path):
    if subprocess.run(["yq", "--yaml-fix-merge-anchor-to-spec", "--version"], capture_output=True).returncode != 0:
        pytest.skip("this yq cannot read merge keys by the YAML rule")
    path = str(ontology_file(tmp_path, MERGE))
    assert run("convert_format.sh", "yaml2json", path).returncode == 0
    assert json.loads((tmp_path / "a.ontology.json").read_text()) == yaml.safe_load(Path(path).read_text())
    assert "  ship [semantic]\n" in run("inspect_ontology.sh", path).stdout
    result = run("validate_ontology.sh", path)
    assert result.returncode == 0, result.stdout


def test_an_old_yq_does_not_read_merge_keys(tmp_path):
    old = tmp_path / "bin/yq"
    old.parent.mkdir()
    env = {**os.environ, "PATH": f"{old.parent}:{os.environ['PATH']}"}
    old.write_text(f'#!/bin/bash\n[[ "$1" == --yaml-fix* ]] && exit 1\nexec {shutil.which("yq")} "$@"\n')
    old.chmod(0o755)
    path = str(ontology_file(tmp_path, MERGE))
    for args in (["convert_format.sh", "yaml2json", path], ["inspect_ontology.sh", path], ["validate_ontology.sh", path]):
        result = run(*args, env=env)
        assert result.returncode == 1 and "Update yq" in result.stdout + result.stderr
    assert not (tmp_path / "a.ontology.json").exists()
    # In a checkout, this conversion does not read the file with yq.
    assert run("convert_format.sh", "yaml2jsonld", path, env=env).returncode == 0
    broken = str(ontology_file(tmp_path, "x: [\n", "c.yaml"))
    for args in (["convert_format.sh", "yaml2json", broken], ["inspect_ontology.sh", broken]):
        result = run(*args, env=env)
        assert result.returncode != 0 and result.stderr and "Update yq" not in result.stderr
    plain = str(ontology_file(tmp_path, "entity_types: [{ name: ship, base: semantic }]\n", "b.yaml"))
    for args in (["convert_format.sh", "yaml2json", plain], ["inspect_ontology.sh", plain], ["validate_ontology.sh", plain]):
        assert run(*args, env=env).returncode == 0


@pytest.mark.parametrize("text", ["", " \n", '{"a": 1} {"b": 2}', '{"a":'])
def test_a_file_without_one_json_value_replaces_nothing(text, tmp_path):
    source, target = tmp_path / "a.json", tmp_path / "a.yaml"
    source.write_text(text)
    target.write_text("old: 1\n")
    result = run("convert_format.sh", "json2yaml", str(source))
    assert result.returncode == 1 and "exactly one JSON value" in result.stderr
    assert target.read_text() == "old: 1\n"


@pytest.mark.parametrize("name", ["ship\n", "ship ", " ship", "ship\ntug", "Ship", 5])
def test_the_whole_name_is_checked(name, tmp_path):
    code, seen = check(tmp_path, yaml.safe_dump({"entity_types": [{"name": name, "base": "semantic"}]}))
    assert code == 1 and "1 error(s)" in seen and "must match" in seen
