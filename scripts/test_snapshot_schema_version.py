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


def test_every_alias_is_checked(repo, capsys):
    root, run, _, _ = repo
    assert run("2.0.0") == 0
    assert run("--aliases") == 0
    (root / "public/schema/v2/mif.schema.json").write_text("damaged")
    assert run("--aliases") == 1
    assert "v2/mif.schema.json" in capsys.readouterr().err
    shutil.rmtree(root / "public/schema/v2")
    assert run("--aliases") == 1


@pytest.mark.parametrize("name", ["latest", "v1", "1.0.0"])
def test_every_address_in_the_index_is_checked(repo, capsys, name):
    root, run, _, _ = repo
    assert run("1.7.0") == 0
    assert run("1.7.0", "--check") == 0
    path = root / "public/schema/index.json"
    index = json.loads(path.read_text())
    assert name in index["schemas"][0]["versioned"]
    index["schemas"][0]["versioned"][name] = "https://example.org/wrong"
    path.write_text(json.dumps(index))
    assert run("1.7.0", "--check") == 1
    assert f"versioned[{name}]" in capsys.readouterr().err


def test_latest_is_checked_against_the_canonical_files(repo):
    root, run, _, _ = repo
    assert run("--aliases") == 0
    (root / "public/schema/context.jsonld").write_text("other")
    assert run("--aliases") == 1


def test_an_alias_folder_that_the_index_does_not_name_is_reported(repo, capsys):
    root, run, _, _ = repo
    shutil.copytree(root / "public/schema/v1", root / "public/schema/v3")
    assert run("--aliases") == 1
    assert "v3 is not an alias" in capsys.readouterr().err


def test_the_reservation_ends_when_the_version_exists(repo, capsys):
    root, run, _, _ = repo
    path = root / "public/schema/index.json"
    reserved = {"v2": "not yet published", "v3": "not yet published"}
    path.write_text(json.dumps({**json.loads(path.read_text()), "reserved": reserved}))
    assert run("2.0.0") == 0
    assert json.loads(path.read_text())["reserved"] == {"v3": "not yet published"}
    path.write_text(json.dumps({**json.loads(path.read_text()), "reserved": reserved}))
    assert run("2.0.0", "--check") == 1
    assert "reserved names a version that exists" in capsys.readouterr().err


def test_a_schema_that_is_not_listed_is_reported(repo, capsys):
    root, run, _, _ = repo
    assert run("1.7.0") == 0
    (root / "schema/definitions/new.schema.json").write_text("{}")
    assert run("1.7.0", "--check") == 0  # an older release may be checked again
    assert run("1.7.0", "--check", "--source") == 1
    assert run("1.8.0") == 1
    assert "definitions/new.schema.json is in neither" in capsys.readouterr().err


def test_a_schema_without_an_index_entry_is_reported(repo, capsys):
    root, run, _, _ = repo
    path = root / "public/schema/index.json"
    index = json.loads(path.read_text())
    index["schemas"].pop()
    path.write_text(json.dumps(index))
    assert run("1.7.0") == 1
    assert "no entry under 'schemas'" in capsys.readouterr().err


def test_a_leftover_file_is_reported_and_removed(repo, capsys):
    root, run, _, _ = repo
    assert run("1.7.0") == 0
    stray = root / "public/schema/1.7.0/stray.json"
    stray.write_text("x")
    assert run("1.7.0", "--check") == 1
    assert "does not belong there" in capsys.readouterr().err
    assert run("1.7.0") == 0
    assert not stray.exists()


def test_an_older_version_is_refused_beside_a_newer_one(repo, capsys):
    root, run, _, _ = repo
    assert run("2.0.0") == 0
    assert run("1.0.1") == 1
    assert "older than 2.0.0" in capsys.readouterr().err
    assert not (root / "public/schema/1.0.1").exists()


def test_a_released_version_without_a_tag_is_refused(repo, monkeypatch, capsys):
    _, run, _, mod = repo
    assert run("1.7.0") == 0
    monkeypatch.setattr(mod, "KNOWN_MIRRORS", {"1.7.0": "x"})
    assert run("1.7.0") == 1
    assert "is released" in capsys.readouterr().err


def test_a_clone_without_tags_is_refused(repo, capsys):
    root, run, _, _ = repo
    git(root, "tag", "-d", "v1.0.0")
    assert run("1.0.0") == 1
    assert "no release tags" in capsys.readouterr().err


def test_a_schema_that_no_release_holds_must_match_its_source(repo):
    root, run, _, mod = repo
    name = "relationship-types-config.schema.json"
    assert run("--aliases") == 0
    (root / "schema" / name).write_text("newer")
    assert run("--aliases") == 1
    (root / "public/schema" / name).unlink()
    assert run("--aliases") == 1
    (root / "public/schema" / name).write_text("newer")
    (root / "schema" / name).unlink()
    assert run("--aliases") == 1
    (root / "schema" / name).write_text("newer")
    assert run("1.7.0") == 0
    (root / "schema" / name).write_text("newest")
    assert run("--aliases") == 0  # released now, so the public copy may lag
