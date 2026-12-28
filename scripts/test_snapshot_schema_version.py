#!/usr/bin/env python3
"""Regression suite for scripts/snapshot-schema-version.py."""
import importlib.util
import json
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent / "snapshot-schema-version.py"


def git(root: Path, *args: str) -> str:
    base = ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.org",
            "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false",
            "-c", "core.hooksPath=/dev/null"]  # not the hooks of the person who runs this
    return subprocess.run([*base, *args], check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """A repository with one released version, 1.0.0, and the module pointed at it."""
    # A Git hook sets variables such as GIT_DIR. They would send the commits below to the
    # repository of that hook.
    for name in subprocess.run(["git", "rev-parse", "--local-env-vars"], check=True, capture_output=True, text=True).stdout.split():
        monkeypatch.delenv(name, raising=False)
    spec = importlib.util.spec_from_file_location("snapshot", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "ROOT", tmp_path)
    monkeypatch.setattr(mod, "SCHEMA_ROOT", tmp_path / "public" / "schema")
    monkeypatch.setattr(mod, "SOURCE_ROOT", tmp_path / "schema")
    monkeypatch.setattr(mod, "KNOWN_MIRRORS", {})
    for rel in mod.MIRRORED_FILES:
        for root in ("schema", "public/schema"):
            f = tmp_path / root / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(rel)
    base = "https://example.org/schema/"
    (tmp_path / "public/schema/index.json").write_text(json.dumps({
        "canonicalBase": base,
        "schemas": [{"id": rel, "canonical": base + rel} for rel in mod.MIRRORED_FILES],
    }))
    git(tmp_path, "init", "-q")

    def run(*args):
        monkeypatch.setattr("sys.argv", ["snapshot", *args])
        return mod.main()

    def commit():
        git(tmp_path, "add", "-A")
        git(tmp_path, "commit", "-qm", "x")

    assert run("1.0.0") == 0
    commit()
    git(tmp_path, "tag", "v1.0.0")
    return tmp_path, run, commit, mod


def test_snapshot_then_check(repo):
    root, run, _, _ = repo
    assert run("1.7.0") == 0
    assert run("1.7.0", "--check", "--source") == 0


def test_stale_public_copy_stops_the_snapshot(repo, capsys):
    root, run, _, _ = repo
    (root / "schema/mif.schema.json").write_text("newer")
    assert run("1.7.0") == 1
    assert "copy it first" in capsys.readouterr().err
    assert not (root / "public/schema/1.7.0").exists()


def test_source_is_compared_only_on_request(repo):
    root, run, _, _ = repo
    assert run("1.7.0") == 0
    (root / "schema/mif.schema.json").write_text("newer")
    assert run("1.7.0", "--check") == 0
    assert run("1.7.0", "--check", "--source") == 1


def test_a_tagged_version_is_not_overwritten(repo, capsys):
    _, run, _, _ = repo
    assert run("1.0.0") == 1
    assert "already tagged" in capsys.readouterr().err


def test_released_mirror_must_match_its_tag(repo):
    root, run, commit, _ = repo
    assert run("--released") == 0
    (root / "public/schema/1.0.0/mif.schema.json").write_text("edited")
    assert run("--released") == 1  # before the commit too
    commit()
    assert run("--released") == 1


def test_a_shallow_checkout_is_refused(repo, tmp_path_factory, monkeypatch, capsys):
    root, run, commit, mod = repo
    (root / "note").write_text("x")
    commit()
    clone = tmp_path_factory.mktemp("shallow") / "clone"
    git(root, "clone", "-q", "--depth", "1", root.as_uri(), str(clone))
    monkeypatch.setattr(mod, "ROOT", clone)
    monkeypatch.setattr(mod, "SCHEMA_ROOT", clone / "public" / "schema")
    assert run("--released") == 1
    assert "no full history" in capsys.readouterr().err


def test_an_older_branch_does_not_need_newer_mirrors(repo):
    root, run, commit, _ = repo
    git(root, "branch", "maintenance")
    assert run("1.7.0") == 0
    commit()
    git(root, "tag", "v1.7.0")
    assert run("--released") == 0
    git(root, "checkout", "-q", "maintenance")
    assert run("--released") == 0


@pytest.mark.parametrize("unlist", [False, True])
def test_released_mirror_may_not_be_removed(repo, capsys, unlist):
    root, run, commit, _ = repo
    assert run("1.7.0") == 0
    git(root, "rm", "-rq", "--cached", "public/schema/1.0.0")
    shutil.rmtree(root / "public/schema/1.0.0")
    if unlist:
        index = json.loads((root / "public/schema/index.json").read_text())
        index["versions"].remove("1.0.0")
        (root / "public/schema/index.json").write_text(json.dumps(index))
    commit()
    assert run("--released") == 1
    assert "1.0.0 is missing" in capsys.readouterr().err


def test_newest_mirror_may_wait_for_its_tag_and_others_may_not(repo):
    _, run, commit, _ = repo
    assert run("1.7.0") == 0
    commit()
    assert run("--released") == 0
    assert run("1.8.0") == 0
    commit()
    assert run("--released") == 1  # 1.7.0 has no tag and is not the newest


def test_known_difference_is_held_at_its_recorded_state(repo, monkeypatch):
    root, run, commit, mod = repo
    (root / "public/schema/1.0.0/mif.schema.json").write_text("known")
    commit()
    tree = git(root, "rev-parse", "HEAD:public/schema/1.0.0")
    monkeypatch.setattr(mod, "KNOWN_MIRRORS", {"1.0.0": tree})
    assert run("--released") == 0
    (root / "public/schema/1.0.0/mif.schema.json").write_text("again")
    commit()
    assert run("--released") == 1


def test_a_file_that_joined_later_is_not_expected_earlier(repo):
    root, run, _, _ = repo
    name = "relationship-types-config.schema.json"
    assert not (root / "public/schema/1.0.0" / name).exists()
    assert run("1.7.0") == 0
    assert (root / "public/schema/1.7.0" / name).exists()
    index = json.loads((root / "public/schema/index.json").read_text())
    entry = next(s for s in index["schemas"] if s["id"] == name)
    assert "1.0.0" not in entry["versioned"] and "1.7.0" in entry["versioned"]
