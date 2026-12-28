#!/usr/bin/env python3
"""The ontology skill: its validator fails a wrong file, its scaffold is valid,
and the packaged copy is the current one. Needs bash, yq (version 4), and jq."""
import json
import os
import subprocess
import zipfile
from pathlib import Path

import jsonschema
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
    result = run("validate_ontology.sh", str(path), str(SCHEMA), env={**os.environ, "PYTHONPATH": str(hidden)})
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
