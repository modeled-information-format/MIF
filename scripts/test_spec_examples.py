#!/usr/bin/env python3
"""The complete examples in SPECIFICATION.md are valid MIF.

Fragments are not checked. A complete example is a Markdown block that starts
with frontmatter holding an ``id``, or a JSON block that is one whole Concept.
"""
import json
import re
import sys
from pathlib import Path

import jsonschema
import pytest
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import mif_convert  # noqa: E402  (local modules, path set above)
import okf_validate  # noqa: E402

SPEC = (ROOT / "SPECIFICATION.md").read_text(encoding="utf-8")


def blocks(language: str) -> list[str]:
    return [m.group(1) for m in re.finditer(rf"^```{language}\n(.*?)^```", SPEC, re.MULTILINE | re.DOTALL)]


MARKDOWN = [b for b in blocks("markdown") if re.match(r"---\n(?:.*\n)*?id: \S+.*\n(?:.*\n)*?---\n", b)]
JSONLD = [json.loads(b) for b in blocks("json") if '"conceptType"' in b and "[...]" not in b]


# Written out, because the date-time check of jsonschema needs one more package.
UTC_TIME = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?Z")


def validator() -> jsonschema.Draft202012Validator:
    schemas = [json.loads(f.read_text()) for f in (ROOT / "schema").rglob("*.schema.json")]
    registry = Registry().with_resources((s["$id"], Resource.from_contents(s)) for s in schemas)
    schema = json.loads((ROOT / "schema" / "mif.schema.json").read_text())
    return jsonschema.Draft202012Validator(
        schema, registry=registry, format_checker=jsonschema.Draft202012Validator.FORMAT_CHECKER
    )


def test_the_examples_are_found():
    """§5.1, §15.3, §16.1, and §16.2 in Markdown; §6.2, §15.3, and §16.1 in JSON-LD."""
    assert len(MARKDOWN) == 4
    assert len(JSONLD) == 3


@pytest.mark.parametrize("text", MARKDOWN)
def test_markdown_example_is_valid(text, tmp_path):
    frontmatter, body = mif_convert.parse_markdown(text)
    validator().validate(mif_convert.md_to_jsonld(frontmatter, body))
    # In the text itself, because the converter writes each time in this form.
    assert UTC_TIME.fullmatch(re.search(r"^created: *(.*?) *$", text, re.MULTILINE)[1])
    in_frontmatter = okf_validate._frontmatter_relationships(frontmatter)
    assert sorted(in_frontmatter) == sorted(okf_validate._relationships_section(body))


@pytest.mark.parametrize("doc", JSONLD)
def test_jsonld_example_is_what_the_converter_writes(doc):
    validator().validate(doc)
    assert UTC_TIME.fullmatch(doc["created"])
    frontmatter, body = mif_convert.jsonld_to_md(doc)
    assert mif_convert.md_to_jsonld(frontmatter, body) == doc
    in_frontmatter = okf_validate._frontmatter_relationships(frontmatter)
    assert sorted(in_frontmatter) == sorted(okf_validate._relationships_section(body))
