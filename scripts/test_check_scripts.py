"""Regression suite for vendor-ontologies.py, check_adr_audit_citations.py and check_vocab_term_coverage.py."""
import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).parent


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def release(tag, draft=False, pre=False):
    return {"tagName": tag, "isDraft": draft, "isPrerelease": pre}


@pytest.fixture
def vendor(tmp_path, monkeypatch):
    mod = load("vendor-ontologies")
    monkeypatch.setattr(mod, "ROOT", tmp_path)
    monkeypatch.setattr(mod, "build_html", lambda index: "")

    def fetch(tag, dest):
        dest.mkdir(parents=True, exist_ok=True)
        for ext in ("yaml", "jsonld"):
            (dest / f"a.ontology.{ext}").write_text(tag)
        (dest / "a.context.jsonld").write_text(tag)
        (dest / "README.md").write_text(tag)
        (dest / "index.json").write_text(json.dumps({"ontologies": {"a": {"version": tag}}}))

    monkeypatch.setattr(mod, "fetch_and_verify", fetch)
    return mod


def test_only_published_releases_count_and_the_highest_is_the_default(vendor, monkeypatch):
    listed = [release("v0.9.0", draft=True), release("v0.8.0-rc.1"), release("v0.8.0", pre=True),
              release("v0.5.2"), release("v0.10.0"), release("v0.6.0")]

    def gh_json(*args):
        limit = int(args[args.index("--limit") + 1])
        return listed[:limit]

    monkeypatch.setattr(vendor, "gh_json", gh_json)
    assert vendor.all_release_tags() == ["v0.5.2", "v0.10.0", "v0.6.0"]
    assert vendor.resolve_tag(None) == "v0.10.0"
    assert vendor.resolve_tag("0.6.0") == "v0.6.0"


def test_a_list_of_releases_that_may_be_cut_off_stops_the_build(vendor, monkeypatch):
    monkeypatch.setattr(vendor, "RELEASE_LIMIT", 2)
    monkeypatch.setattr(vendor, "gh_json", lambda *args: [release("v0.2.0"), release("v0.1.0")])
    with pytest.raises(SystemExit):
        vendor.all_release_tags()


def test_provenance_and_sbom_must_come_from_the_release_workflow_and_the_tag(vendor, monkeypatch):
    calls = []
    monkeypatch.setattr(vendor, "run", lambda *args: calls.append(args) or "")
    vendor.verify_attestations(Path("a.tar.gz"), "v0.6.0")
    for predicate in ("https://slsa.dev/provenance/v1", "https://cyclonedx.org/bom"):
        [call] = [c for c in calls if predicate in c]
        assert call[call.index("--signer-workflow") + 1] == "modeled-information-format/ontologies/.github/workflows/release.yml"
        assert call[call.index("--source-ref") + 1] == "refs/tags/v0.6.0"


@pytest.mark.parametrize("target", ["v0.5.0", "v1.0.0"])
def test_each_alias_holds_the_version_that_the_index_names(vendor, tmp_path, target):
    index = vendor._build(target, ["v1.0.0", "v0.5.0", "v0.4.0"])
    assert index["aliases"] == {"latest": "1.0.0", "v0": "0.5.0", "v1": "1.0.0"}
    for name, version in {**index["aliases"], **{v: v for v in index["versions"]}}.items():
        assert (tmp_path / name / "a.ontology.jsonld").read_text() == f"v{version}"
        assert name in index["ontologies"]["a"]["versioned"]
    assert (tmp_path / "a.ontology.jsonld").read_text() == target


def test_the_folder_of_a_release_never_changes(vendor, tmp_path, monkeypatch):
    def folder(site, target, tags):
        monkeypatch.setattr(vendor, "ROOT", tmp_path / site)
        vendor._build(target, tags)
        return {str(f.relative_to(tmp_path / site / "0.5.0")): f.read_text() for f in (tmp_path / site / "0.5.0").rglob("*") if f.is_file()}

    newest = folder("today", "v0.5.0", ["v0.5.0", "v0.4.0"])
    assert newest == folder("later", "v0.6.0", ["v0.6.0", "v0.5.0", "v0.4.0"])
    assert newest["a.context.jsonld"] == "v0.5.0"


def test_the_aliases_hold_the_context_of_each_ontology(vendor, tmp_path):
    vendor._build("v0.5.0", ["v0.5.0", "v0.4.0"])
    for name in ("latest", "v0"):
        assert sorted(f.name for f in (tmp_path / name).iterdir()) == ["a.context.jsonld", "a.ontology.jsonld", "a.ontology.yaml"]
    assert (tmp_path / "a.context.jsonld").read_text() == "v0.5.0"  # the address that concepts name


@pytest.mark.parametrize("setting", ["diff.noprefix=true", "diff.mnemonicPrefix=true", "core.quotePath=true", "color.ui=always", "diff.interHunkContext=9"])
def test_citations_are_found_with_any_git_settings(tmp_path, monkeypatch, setting):
    names = subprocess.run(["git", "rev-parse", "--local-env-vars"], check=True, capture_output=True, text=True).stdout
    for name in names.split():
        monkeypatch.delenv(name, raising=False)
    mod = load("check_adr_audit_citations")
    monkeypatch.setattr(mod, "ROOT", tmp_path)

    def git(*args):
        subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@example.org",
                        "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args], check=True, capture_output=True)

    git("init", "-q")
    git("commit", "-q", "--allow-empty", "-m", "a")
    adr = tmp_path / "docs" / "adr"
    adr.mkdir(parents=True)
    (adr / "ADR-000.md").write_text("one\ntwo\nthree\n")
    git("add", "-A")
    git("commit", "-q", "-m", "first")
    (adr / "ADR-000.md").write_text("ONE\ntwo\nTHREE\n")
    (adr / "ADR-001-caf\u00e9.md").write_text("| L3 | a level |\n++ b/none.md\n\n## Audit\n\n````sh\n# a comment\n~~~\n```\n````\n\n| a | L46 |\n\n## More\n\n| L2 | a level |\n")
    git("add", "-A")
    git("commit", "-q", "-m", "b")
    git("config", *setting.split("="))
    found = mod.find_violations(mod.run_diff("HEAD~1", "HEAD"), "HEAD")
    assert [(line, text) for _, line, text in found] == [(12, "| a | L46 |")]


def test_a_vocabulary_term_without_a_list_of_values_fails(monkeypatch, capsys):
    mod = load("check_vocab_term_coverage")
    assert mod.main() == 0
    real = mod._schema_enum
    monkeypatch.setattr(mod, "_schema_enum", lambda name: None if name == "trustLevel" else real(name))
    assert mod.main() == 1
    assert "FAIL: trustLevel" in capsys.readouterr().out


def test_a_term_written_as_a_full_address_must_be_defined(monkeypatch):
    mod = load("check_relationship_type_vocab_coverage")
    context = {"@vocab": "https://mif-spec.dev/ns/vocab", "mif": "https://mif-spec.dev/ns/", "a": "mif:a",
               "d": "https://mif-spec.dev/ns/foo-bar", "b": {"@id": "https://mif-spec.dev/ns/ontology#b"}, "c": "https://mif-spec.dev/ns/c"}
    assert mod._mif_iris(context) == {"mif:a", "https://mif-spec.dev/ns/ontology#b", "mif:c", "mif:foo-bar"}
    assert mod.undefined_terms() == []
    term = "https://mif-spec.dev/ns/ontology#negativeExample"
    graph = [e for e in mod.VOCABULARY["@graph"] if e["@id"] != term]
    monkeypatch.setattr(mod, "VOCABULARY", {**mod.VOCABULARY, "@graph": graph})
    assert any(term in entry for entry in mod.undefined_terms())


def test_an_empty_payload_context_is_no_crash():
    mod = load("check_container_context_drift")
    assert mod._terms_turned_off({"payload": {"@context": []}}) == set()
