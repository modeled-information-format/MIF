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
