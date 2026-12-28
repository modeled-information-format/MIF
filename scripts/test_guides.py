#!/usr/bin/env python3
"""The examples in the guides give valid MIF.

GETTING-STARTED and the tutorial: every complete Markdown and JSON-LD example.
MIGRATION-GUIDE: every conversion script, run on invented data in the shape that
the guide shows. API-REFERENCE: the Python that creates and that validates.
The AI Memory profile: its complete concepts, and what each provider's record becomes.
"""
import ast
import json
import re
import runpy
import subprocess
import sys
from pathlib import Path

import jsonschema
import pytest
import yaml
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import mif_convert  # noqa: E402  (local module, path set above)

SCHEMAS = [json.loads(f.read_text()) for f in (ROOT / "schema").rglob("*.schema.json")]
REGISTRY = Registry().with_resources((s["$id"], Resource.from_contents(s)) for s in SCHEMAS)
UTC_TIME = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?Z")


def check(document: dict, schema: str = "mif.schema.json") -> None:
    jsonschema.Draft202012Validator(
        json.loads((ROOT / "schema" / schema).read_text()), registry=REGISTRY
    ).validate(document)
    # Written out, because the date-time check of jsonschema needs one more package.
    if "created" in document:
        assert UTC_TIME.fullmatch(document["created"])


def blocks(page: str, *languages: str) -> list[str]:
    text = (ROOT / "docs" / page).read_text(encoding="utf-8")
    pattern = rf"^```(?:{'|'.join(languages)})\n(.*?)^```"
    return [m.group(1) for m in re.finditer(pattern, text, re.MULTILINE | re.DOTALL)]


PROFILE = "../profiles/ai-memory/SPECIFICATION.md"
CONCEPTS = [
    (page, block)
    for page in ("GETTING-STARTED.md", "TUTORIAL-first-bundle.md", PROFILE)
    for block in blocks(page, "markdown", "yaml")
    if block.startswith("---\n")
]


def test_every_example_is_found():
    assert [page for page, _ in CONCEPTS].count("GETTING-STARTED.md") == 7
    assert [page for page, _ in CONCEPTS].count("TUTORIAL-first-bundle.md") == 2
    assert [page for page, _ in CONCEPTS].count(PROFILE) == 2


@pytest.mark.parametrize("page,text", CONCEPTS)
def test_markdown_example_is_valid(page, text):
    frontmatter, body = mif_convert.parse_markdown(text)
    check(mif_convert.md_to_jsonld(frontmatter, body))


def test_getting_started_json_and_ontology_are_valid():
    check(json.loads(blocks("GETTING-STARTED.md", "json")[0]))
    (ontology,) = [b for b in blocks("GETTING-STARTED.md", "yaml") if "\nontology:\n" in b and "entity_types" in b]
    check(yaml.safe_load(ontology), "ontology/ontology.schema.json")


@pytest.fixture(scope="module")
def guide(tmp_path_factory) -> dict:
    script = tmp_path_factory.mktemp("guide") / "migration_guide.py"
    script.write_text("\n".join(blocks("MIGRATION-GUIDE.md", "python")), encoding="utf-8")
    return runpy.run_path(str(script))


def test_single_record_scripts(guide):
    mem0 = {"id": "mem0_123abc", "memory": "Prefers tea", "metadata": {"category": "preference"}}
    zep = {
        "uuid": "zep_789xyz", "content": "Prefers tea", "created_at": "2026-01-15T10:30:00Z",
        "temporal": {"t_valid": "2026-01-15T00:00:00Z", "t_invalid": None},
        "entity_edges": [{"source": "user:jane", "target": "concept:tea", "relation": "prefers"}],
        "embedding": [0.1, 0.2],
    }
    subcog = {"id": "subcog_abc123", "content": "Use tea", "namespace": "decisions", "metadata": {}}
    for convert, record in (("mem0_to_mif", mem0), ("zep_to_mif", zep), ("subcog_to_mif", subcog)):
        check(guide[convert](record))
        assert guide[convert](record)["@id"] == guide[convert](record)["@id"]


def test_scripts_that_give_a_list(guide, tmp_path):
    source = tmp_path / "preferences.txt"
    source.write_text("drink: tea\nLikes long walks\ndrink:tea\n")
    letta = {"agent_state": {"memory": {"human": {"value": "Name: Alice Johnson. Prefers tea.", "limit": 9}}}}
    langmem = {
        "memories": [{"id": "mem_1", "text": "Prefers tea"}, {"id": "mem_2", "text": "Likes tea"}],
        "relationships": [{"source": "mem_1", "target": "mem_2", "type": "related"}],
    }
    results = {
        "text": guide["text_to_mif"](str(source), "jane"),
        "letta": guide["letta_to_mif"](letta, "agent-1"),
        "langmem": guide["langmem_to_mif"](langmem),
    }
    for name, documents in results.items():
        assert len(documents) == 2, name
        assert len({d["@id"] for d in documents}) == 2, name
        for document in documents:
            check(document)
    first, second = results["langmem"]
    assert first["relationships"][0]["target"] == second["@id"]


def test_identifiers_do_not_collide_and_do_not_move(guide, tmp_path):
    assert guide["mif_id"]("mem0", "1") != guide["mif_id"]("langmem", "1")
    source = tmp_path / "preferences.txt"
    source.write_text("drink: tea\n")
    (jane,), (john,) = (guide["text_to_mif"](str(source), name) for name in ("jane", "john"))
    assert jane["@id"] != john["@id"]
    source.write_text("Likes long walks\ndrink: tea\n")
    assert guide["text_to_mif"](str(source), "jane")[1]["@id"] == jane["@id"]


def test_no_page_pipes_a_file_to_ajv():
    """ajv takes /dev/stdin for an empty object, and calls any input valid."""
    listed = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "*.md", "*.mdx"], capture_output=True, text=True, check=True)
    pages = [ROOT / name for name in listed.stdout.split("\0") if name]
    assert [str(p) for p in pages if "-d /dev/stdin" in p.read_text(encoding="utf-8")] == []


def test_linked_data_files_name_no_xml_type():
    files = [*(ROOT / "schema").rglob("*.json*"), *(ROOT / "public/ns").rglob("*.jsonld"), ROOT / "ns/README.md"]
    assert len(files) > 5
    assert [str(f.relative_to(ROOT)) for f in files if re.search(r"xsd|XMLSchema", f.read_text(), re.I)] == []


def test_profile_mappings(guide):
    mappings = [b for b in blocks(PROFILE, "python") if "# MIF mapping" in b]
    assert len(mappings) == 4
    for block in mappings:
        mapping = block[block.index("# MIF mapping"):]
        for document in ast.literal_eval(f"[{mapping}]"):
            check(document)
            (source,) = re.findall(rf'{document["@id"]}",  # mif_id\("(.*?)", "(.*?)"\)', mapping)
            assert guide["mif_id"](*source) == document["@id"]


def test_api_reference_python(monkeypatch, capsys, tmp_path):
    monkeypatch.chdir(ROOT)
    validate, create = [b for b in blocks("API-REFERENCE.md", "python") if "def errors(" in b or "def create_mif_memory(" in b]
    script = tmp_path / "api_reference.py"
    script.write_text(validate + create, encoding="utf-8")
    names = runpy.run_path(str(script))
    document = json.loads(capsys.readouterr().out)
    check(document)
    assert names["errors"](document) == []
    entity = {"@type": "EntityReference", "entity": {"@id": "wrong"}}
    assert len(names["errors"]({**document, "entities": [entity]})) == 1
