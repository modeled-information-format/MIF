#!/usr/bin/env python3
"""okf_validate.py --ontologies, beyond the shared cases in test/ontology-check/: the options,
the report, files that cannot be used, and chains that no shared case has."""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import _ontology_check  # noqa: E402  (local module, path set above)
import okf_validate  # noqa: E402  (local module, path set above)

HEAD = 'ontology:\n  id: {id}\n  version: "1.0.0"\n'
NAMESPACES = "namespaces:\n  semantic: {}\n"
BERTH = "entity_types:\n- name: berth\n  base: semantic\n  schema:\n    required: [name, depth]\n    properties:\n      depth: { type: number }\n      opened: { type: string, format: date }\n"
ID = "00000000-0000-4000-8000-0000000000%02d"


class Bench:
    """A folder of ontologies and a bundle to check against them."""

    def __init__(self, folder: Path):
        self.ontologies, self.records = folder / "ontologies", folder / "records"
        self.ontologies.mkdir()
        self.records.mkdir()

    def ontology(self, oid: str, text: str = "", extends: str = "", file: str = ""):
        head = HEAD.format(id=oid) + (f"  extends: [{extends}]\n" if extends else "")
        (self.ontologies / f"{file or oid}.ontology.yaml").write_text(head + text, encoding="utf-8")

    def record(self, name: str = "quay", number: int = 1, ontology: str = "harbor", entity: str = "{name: Quay, entity_type: berth, depth: 4}", links=()):
        front = [f"id: {ID % number}", "type: semantic", "created: '2026-01-01T00:00:00Z'", f"title: {name}", "namespace: semantic"]
        front += [f"ontology: {{id: {ontology}}}"] if ontology else []
        front += [f"entity: {entity}"] if entity else []
        front += ["relationships:", *(f"- {{type: {t}, target: '{to}'}}" for t, to in links)] if links else []
        body = ["", f"{name} is invented."]
        body += ["", "## Relationships", "", *(f"- {t} [{to}]({to})" for t, to in links)] if links else []
        (self.records / f"{name}.md").write_text("\n".join(["---", *front, "---", *body, ""]), encoding="utf-8")

    def codes(self, strict=False) -> list[tuple[str, str]]:
        return sorted((p["code"], p["place"]) for p in okf_validate.ontology_problems(self.records, self.ontologies, strict))

    def run(self, *args: str) -> tuple[int, str]:
        done = subprocess.run([sys.executable, str(ROOT / "scripts/okf_validate.py"), *args], capture_output=True, text=True, encoding="utf-8")
        return done.returncode, done.stdout + done.stderr


@pytest.fixture
def bench(tmp_path):
    b = Bench(tmp_path)
    b.ontology("harbor", NAMESPACES + BERTH)
    return b


# --- The options and the report ---------------------------------------------------------


def test_a_bundle_that_fits_passes(bench):
    bench.record()
    code, seen = bench.run(str(bench.records), "--ontologies", str(bench.ontologies))
    assert code == 0 and "WARN" not in seen, seen
    assert bench.run(str(bench.records), f"--ontologies={bench.ontologies}")[0] == 0


def test_an_error_names_the_file_the_place_and_the_code(bench):
    bench.record(entity="{name: Quay, entity_type: berth, depth: deep}")
    code, seen = bench.run(str(bench.records), "--ontologies", str(bench.ontologies))
    assert code == 1 and "quay.md: entity.depth: 'deep' is not of type 'number' [wrong-value]" in seen
    assert bench.run(str(bench.records))[0] == 0  # without the option, nothing is checked


def test_strict_mode_makes_an_undeclared_attribute_an_error(bench):
    bench.record(entity="{name: Quay, entity_type: berth, depth: 4, colour: red}")
    args = (str(bench.records), "--ontologies", str(bench.ontologies))
    code, seen = bench.run(*args)
    assert code == 0 and "[undeclared-attribute]" in seen
    assert bench.run(*args, "--strict-ontologies")[0] == 1


@pytest.mark.parametrize("args, needle", [
    (["--ontologies"], "needs a folder"),
    (["--ontologies", "not-there"], "needs a folder"),
    (["--ontologies=", "."], "needs a folder"),
    (["--strict-ontologies"], "needs --ontologies"),
])
def test_a_wrong_option_is_refused(bench, args, needle):
    bench.record()
    code, seen = bench.run(str(bench.records), *args)
    assert code == 1 and needle in seen


def test_a_problem_of_an_ontology_names_it(bench):
    bench.ontology("harbor", NAMESPACES + BERTH, extends="gone")
    bench.record()
    code, seen = bench.run(str(bench.records), "--ontologies", str(bench.ontologies))
    assert code == 1 and "ontology harbor: ontology.extends[0]: the ontology 'gone' is not there" in seen


def test_a_problem_of_an_ontology_is_reported_once_for_two_bundles(bench, tmp_path):
    bench.ontology("harbor", NAMESPACES + BERTH, extends="gone")
    bench.record()
    shutil.copytree(bench.records, tmp_path / "second")
    _, seen = bench.run(str(bench.records), str(tmp_path / "second"), "--ontologies", str(bench.ontologies))
    assert seen.count("ontology harbor:") == 1 and "FAILED with 1 error(s)" in seen


def test_a_warning_about_an_ontology_is_reported_once_for_two_bundles(bench, tmp_path):
    bench.ontology("harbor", NAMESPACES + BERTH + "relationships:\n  moors-at:\n    phrases: {forward: [does]}\n")
    bench.record()
    shutil.copytree(bench.records, tmp_path / "second")
    code, seen = bench.run(str(bench.records), str(tmp_path / "second"), "--ontologies", str(bench.ontologies))
    assert code == 0 and seen.count("ontology harbor:") == 1 and "relationships.moors-at.phrases.forward[0]" in seen


def test_an_empty_folder_of_ontologies_is_no_pass(bench):
    (bench.ontologies / "harbor.ontology.yaml").unlink()
    bench.record()
    code, seen = bench.run(str(bench.records), "--ontologies", str(bench.ontologies))
    assert code == 1 and "[no-ontologies]" in seen


def test_a_bundle_where_no_concept_names_an_ontology_gives_a_warning(bench):
    bench.record(ontology="")
    code, seen = bench.run(str(bench.records), "--ontologies", str(bench.ontologies))
    assert code == 0 and "no concept names an ontology" in seen


def test_an_ontology_without_a_usable_id_gives_a_warning(bench):
    bench.record()
    path = bench.records / "quay.md"
    path.write_text(path.read_text(encoding="utf-8").replace("ontology: {id: harbor}", "ontology: harbor"), encoding="utf-8")
    assert "'ontology' has no usable id" in bench.run(str(bench.records), "--ontologies", str(bench.ontologies))[1]


def test_an_empty_bundle_is_reported_once(bench):
    code, seen = bench.run(str(bench.records), "--ontologies", str(bench.ontologies))
    assert code == 1 and "FAILED with 1 error(s)" in seen


def test_a_concept_with_an_endless_alias_is_named(bench):
    bench.record()
    (bench.records / "loop.md").write_text("---\nextra: &x [*x]\n---\n\nText.\n", encoding="utf-8")
    for levels in (100, 200, 300, 400, 2000):  # reading, converting and writing each have their own limit
        text = f"---\nextra: {'[' * levels}{']' * levels}\n---\n\nText.\n"
        (bench.records / f"deep{levels}.md").write_text(text, encoding="utf-8")
    code, seen = bench.run(str(bench.records), "--ontologies", str(bench.ontologies))
    assert code == 1 and "loop.md" in seen and "deep2000.md" in seen and "Traceback" not in seen


def test_a_linked_bundle_without_any_id_is_still_read(bench, tmp_path):
    two = "entity_types:\n- {name: berth, base: semantic}\n- {name: ferry, base: semantic}\nrelationships:\n  moors-at: {to: [berth]}\n"
    bench.ontology("harbor", NAMESPACES + two)
    (tmp_path / "pier").mkdir()
    (tmp_path / "pier/quay.md").write_text("---\ntype: semantic\nentity: {name: Heron, entity_type: ferry}\n---\n\nText.\n", encoding="utf-8")
    (bench.records / ".mif").mkdir()
    (bench.records / ".mif/config.yaml").write_text("linked_bundles:\n- {name: pier, location: ../pier}\n", encoding="utf-8")
    bench.record(entity="{name: Quay, entity_type: berth}", links=[("moors-at", "../pier/quay.md")])
    assert bench.codes() == [("forbidden-target", "relationships[0]")]


def test_traits_that_extend_each_other_give_no_other_problem(bench):
    trait = "{extends: [%s], fields: {depth: {type: number}}}"
    bench.ontology("harbor", NAMESPACES + f"traits:\n  a: {trait % 'b'}\n  b: {trait % 'a'}\nentity_types:\n- {{name: berth, base: semantic, traits: [a, b]}}\n")
    bench.record()
    assert bench.codes() == []


def test_a_missing_target_is_reported_once(bench):
    bench.record(links=[("relates-to", "/gone.md"), ("relates-to", f"urn:mif:{ID % 9}")])
    code, seen = bench.run(str(bench.records), "--ontologies", str(bench.ontologies), "--resolve-links", "--strict-ontologies")
    assert code == 0 and seen.count("-> /gone.md") == 1 and seen.count(f"-> urn:mif:{ID % 9}") == 1, seen


# --- Ontology files that cannot be used -------------------------------------------------


@pytest.mark.parametrize("text, needle", [
    ("entity_types: [", "cannot be read"),
    ("entity_types:\n- name: berth\n", "'base' is a required property"),
    ("entity_types:\n- {name: berth, base: semantic}\n- {name: berth, base: semantic}\n", "'berth' is there twice"),
    ("traits:\n  a: {}\n  a: {}\n", "the key 'a' is there twice, again in line 6"),
    ("discovery: &d {patterns: [*d]}\n", "cannot be read"),
    ("traits:\n  deep:\n    fields:\n      depth: { required: 4 }\n", "traits.deep.depth is not a valid JSON Schema"),
])
def test_an_unusable_ontology_is_an_error(bench, text, needle):
    bench.ontology("coast", text)
    ontologies, errors, _ = _ontology_check.load(bench.ontologies)
    assert any(needle in e for e in errors), errors
    assert "coast" not in ontologies.by_id


def test_a_file_without_an_ontology_block_is_an_error(bench):
    (bench.ontologies / "x.ontology.yaml").write_text("entity_types: []\n", encoding="utf-8")
    bench.record()
    code, seen = bench.run(str(bench.records), "--ontologies", str(bench.ontologies))
    assert code == 1 and "there is no 'ontology' block" in seen


def test_one_id_in_two_files_is_an_error(bench):
    bench.ontology("harbor", file="second")
    assert "is also in" in _ontology_check.load(bench.ontologies)[1][0]


def test_a_cycle_of_extends_is_an_error_and_ends(bench):
    bench.ontology("harbor", NAMESPACES + BERTH, extends="coast")
    bench.ontology("coast", extends="harbor")
    bench.record()
    assert len([e for e in _ontology_check.load(bench.ontologies)[1] if "extends itself" in e]) == 2
    assert bench.codes() == []


def test_an_unknown_trait_is_a_warning(bench):
    bench.ontology("coast", "entity_types:\n- {name: buoy, base: semantic, traits: [lit]}\n")
    assert "defines the trait 'lit'" in _ontology_check.load(bench.ontologies)[2][0]
    bench.ontology("coast", "entity_types:\n- {name: buoy, base: semantic, traits: [lit]}\n", extends="gone")
    assert _ontology_check.load(bench.ontologies)[2] == []


# --- Attributes and traits --------------------------------------------------------------


@pytest.mark.parametrize("form, value, right", [
    ("date", "soon", False),
    ("date-time", "soon", False),
    ("date-time", "2026-01-01T10:00:00", False),
    ("date-time", "2026-13-01T10:00:00Z", False),
    ("date-time", "2026-01-01T10:00:00.5Z", True),
    ("date-time", "2016-12-31T23:59:60Z", True),
    ("time", "10:00:00Z", True),
    ("time", "10:00:00", False),
    ("time", "24:00:00Z", False),
    ("time", "10:60:00Z", False),
    ("time", "10:00:60Z", False),
    ("time", "23:59:60Z", True),
    ("time", "05:29:60+05:30", True),
    ("date-time", "2017-01-01T05:29:60+05:30", True),
    ("date-time", "2026-01-15T23:59:60Z", False),
    ("date-time", "0001-01-01T00:00:60+05:30", False),
    ("date-time", "2026-01-01T10:00:00+05:60", False),
    ("uri", "not an address", False),
])
def test_a_format_is_checked(bench, form, value, right):
    bench.ontology("harbor", NAMESPACES + BERTH.replace("format: date ", f"format: {form} "))
    bench.record(entity=f"{{name: Quay, entity_type: berth, depth: 4, opened: '{value}'}}")
    assert bench.codes() == ([] if right else [("wrong-value", "entity.opened")])


TRAIT = "traits:\n  deep: {fields: {depth: %s}}\nentity_types:\n- {name: berth, base: semantic, traits: [deep]}\n"
OWN = "entity_types:\n- {name: berth, base: semantic, schema: {$defs: {n: {type: number}, t: {type: string}}, properties: {depth: %s}}}\n"


@pytest.mark.parametrize("text, definition, code", [
    (OWN, "{$ref: '#/$defs/n'}", []),
    (OWN, "{$ref: '#/$defs/t'}", ["wrong-value"]),
    (TRAIT, "{$defs: {n: {type: string}}, $ref: '#/$defs/n'}", ["wrong-value"]),
    (TRAIT, "{$id: 'https://example.org/depth', $defs: {n: {type: number}}, $ref: 'depth#/$defs/n'}", []),
    (OWN, "{$id: 'https://example.org/depth', $defs: {n: {type: number}}, $ref: '#/$defs/n'}", []),
    (TRAIT, "{default: {$ref: '#/nope', format: pdf}, x-ui: {$ref: '#/slider', format: pdf}}", []),
    (TRAIT, "{type: string, multipleOf: 0.5}", ["wrong-value"]),
])
def test_a_definition_is_used_as_json_schema_says(bench, text, definition, code):
    bench.ontology("harbor", NAMESPACES + text % definition)
    bench.record()
    assert [c for c, _ in bench.codes()] == code
    assert _ontology_check.load(bench.ontologies)[1:] == ([], [])


@pytest.mark.parametrize("definition", [
    "{$ref: '#/nope'}", "{enum: [deep], $ref: '#/enum/x'}", "{$ref: 'REMOTE'}", "{$dynamicRef: '#/nope'}", "{$ref: '#'}",
    "{$ref: '#/x-types/n', x-types: {n: {$ref: '#/nope'}}}", "{$ref: '#/x-types/n', x-types: {n: {type: depth}}}",
    "{$ref: '#/x-types/n', x-types: {n: {type: object, patternProperties: 5}}}",
    "{pattern: '^\\p{L}+$'}", "{pattern: 'a{99999999999}'}", f"{{pattern: '{'(' * 3000}{')' * 3000}'}}",
    "{not: {pattern: '['}}", "{oneOf: [{pattern: '['}, {const: deep}]}",
    "{$schema: 'https://json-schema.org/draft/2020-12/schema', pattern: '['}",
])
def test_a_value_is_not_checked_when_its_definition_cannot_be_used(bench, tmp_path, definition):
    (tmp_path / "remote.json").write_text('{"type": "number"}', encoding="utf-8")
    bench.ontology("harbor", NAMESPACES + TRAIT % definition.replace("REMOTE", (tmp_path / "remote.json").as_uri()))
    value = "{a: 1}" if "patternProperties" in definition else "deep"
    bench.record(entity=f"{{name: Quay, entity_type: berth, depth: {value}}}")
    assert _ontology_check.load(bench.ontologies)[1:] == ([], [])
    assert bench.codes() == []
    code, seen = bench.run(str(bench.records), "--ontologies", str(bench.ontologies), "--strict-ontologies")
    assert code == 0 and seen.count("entity.depth: this value was not checked") == 1
    assert max(map(len, seen.splitlines())) < 600


@pytest.mark.parametrize("patterns, value, codes", [
    ("{'[': {}}", "{a: 1}", []),
    ("{'^x-': {type: number}, '(?i)^y-': {}}", "{x-a: text}", ["wrong-value"]),
])
def test_patterns_for_the_names_of_a_mapping(bench, patterns, value, codes):
    bench.ontology("harbor", NAMESPACES + TRAIT % f"{{patternProperties: {patterns}}}")
    bench.record(entity=f"{{name: Quay, entity_type: berth, depth: {value}}}")
    assert [c for c, _ in bench.codes()] == codes


@pytest.mark.parametrize("value", [".nan", ".inf"])
def test_a_value_that_json_does_not_have_is_no_crash(bench, value):
    bench.ontology("harbor", NAMESPACES + TRAIT % "{type: number, multipleOf: 0.5}")
    bench.record(entity=f"{{name: Quay, entity_type: berth, depth: {value}}}")
    assert "entity.depth: this value was not checked" in bench.run(str(bench.records), "--ontologies", str(bench.ontologies))[1]


def test_a_definition_that_is_nested_too_deeply_is_named(bench):
    bench.ontology("harbor", NAMESPACES + TRAIT % ("{items: " * 400 + "{}" + "}" * 400))
    errors = _ontology_check.load(bench.ontologies)[1]
    assert len(errors) == 1 and "harbor.ontology.yaml: cannot be read" in errors[0]


def test_a_fault_outside_of_an_attribute_does_not_make_its_value_wrong(bench):
    bench.ontology("harbor", NAMESPACES + OWN.replace("properties:", "allOf: [{$ref: '#/nope'}], properties:") % "{type: number}")
    bench.record()
    warnings = _ontology_check.load(bench.ontologies)[2]
    assert bench.codes() == [] and len(warnings) == 1
    assert "entity_types.berth: the keyword 'allOf' beside 'properties' is not checked" in warnings[0]


def test_a_pattern_in_one_attribute_leaves_the_others_checked(bench):
    text = "entity_types:\n- {name: berth, base: semantic, schema: {properties: {side: {pattern: '['}, depth: {type: number}}}}\n"
    bench.ontology("harbor", NAMESPACES + text)
    bench.record(entity="{name: Quay, entity_type: berth, side: x, depth: deep}")
    assert bench.codes() == [("wrong-value", "entity.depth")]


@pytest.mark.parametrize("value", ["2024", "no"])
def test_a_namespace_that_is_not_text_is_a_problem(bench, value):
    bench.record()
    path = bench.records / "quay.md"
    path.write_text(path.read_text(encoding="utf-8").replace("namespace: semantic", f"namespace: {value}"), encoding="utf-8")
    problems = okf_validate.ontology_problems(bench.records, bench.ontologies, True)
    assert [(p["code"], p["severity"]) for p in problems] == [("undeclared-namespace", "error")]
    assert "not text" in problems[0]["message"]


@pytest.mark.parametrize("keywords, count", [
    ("$ref: '#/$defs/b', $defs: {b: {}}", 1), ("anyOf: [{}]", 1), ("not: true", 1),
    ("definitions: {}, additionalProperties: true, $comment: x", 0), ("additionalProperties: {}", 0),
])
def test_a_rule_beside_the_properties_gives_a_warning(bench, keywords, count):
    bench.ontology("harbor", NAMESPACES + f"entity_types:\n- {{name: berth, base: semantic, schema: {{{keywords}, properties: {{}}}}}}\n")
    assert len(_ontology_check.load(bench.ontologies)[2]) == count


@pytest.mark.parametrize("old, new, needle", [
    ("entity: {", "entity: [], extensions: {", "'entity' is not a mapping"),
])
def test_a_field_in_the_wrong_form_gives_a_warning(bench, old, new, needle):
    bench.record()
    path = bench.records / "quay.md"
    path.write_text(path.read_text(encoding="utf-8").replace(old, new.replace(", ", "\n")), encoding="utf-8")
    seen = bench.run(str(bench.records), "--ontologies", str(bench.ontologies))[1]
    assert needle in seen


@pytest.mark.parametrize("citations, codes", [
    ("", [("missing-attribute", "citations")]), ("[]", []),
])
def test_a_required_mif_field_needs_a_value(bench, citations, codes):
    bench.ontology("harbor", NAMESPACES + "traits:\n  cited: {requires: [citations]}\nentity_types:\n- {name: berth, base: semantic, traits: [cited]}\n")
    bench.record(entity="{name: Quay, entity_type: berth}")
    path = bench.records / "quay.md"
    path.write_text(path.read_text(encoding="utf-8").replace("title: quay", f"title: quay\ncitations: {citations}"), encoding="utf-8")
    assert bench.codes() == codes


def test_attributes_without_an_entity_type_give_a_warning(bench):
    args = (str(bench.records), "--ontologies", str(bench.ontologies))
    bench.record(entity="{name: Quay, depth: deep}")
    assert "'entity' has no usable entity_type" in bench.run(*args)[1]
    bench.record(entity="{name: Quay}")
    bench.record("zed", 2, ontology="", entity="{name: Zed, depth: deep}")  # it names no ontology
    assert "WARN" not in bench.run(*args)[1]


def test_a_wrong_address_in_a_definition_is_no_crash(bench):
    bench.ontology("harbor", NAMESPACES + TRAIT % "{$id: 'https://example.org/a', items: {$id: 'http://[x'}}")
    bench.record(entity="{name: Quay, entity_type: berth, depth: [4]}")
    assert "entity.depth: this value was not checked" in bench.run(str(bench.records), "--ontologies", str(bench.ontologies))[1]


def test_an_end_is_not_judged_when_one_ontology_names_an_unknown_supertype(bench):
    two = "entity_types:\n- {name: berth, base: semantic}\n- {name: ferry, base: semantic}\nrelationships:\n  moors-at: {from: [ferry], to: [berth]}\n"
    bench.ontology("harbor", NAMESPACES + two)
    bench.ontology("pier", NAMESPACES + "entity_types:\n- {name: ferry, base: semantic, subtype_of: [pontoon]}\n", extends="gone")
    bench.record("heron", 2, entity=FERRY, links=[("moors-at", "/otter.md")])
    bench.record("otter", 3, ontology="pier", entity=FERRY)
    assert bench.codes() == [("ontology-not-found", "ontology.extends[0]")]


def test_a_config_that_cannot_be_used_makes_no_path_a_missing_one(bench, tmp_path):
    (tmp_path / "pier.md").write_text("Text.\n", encoding="utf-8")
    (bench.records / ".mif").mkdir()
    (bench.records / ".mif/config.yaml").write_text(f"deep: {'[' * 2000}{']' * 2000}\n", encoding="utf-8")
    bench.record(links=[("relates-to", "../pier.md")])
    assert bench.codes() == []


def test_an_end_is_judged_when_one_ontology_knows_the_type(bench):
    """The target names an ontology that is not there, and the source's defines its type."""
    two = "entity_types:\n- {name: berth, base: semantic}\n- {name: ferry, base: semantic}\nrelationships:\n  moors-at: {from: [ferry], to: [berth]}\n"
    bench.ontology("harbor", NAMESPACES + two)
    bench.record("heron", 2, entity=FERRY, links=[("moors-at", "/otter.md")])
    bench.record("otter", 3, ontology="gone", entity=FERRY)
    assert ("forbidden-target", "relationships[0]") in bench.codes()


def test_a_namespace_can_have_a_number_as_its_name(bench):
    bench.ontology("harbor", "namespaces:\n  semantic: {children: {2024: {}}}\n" + BERTH)
    bench.record()
    path = bench.records / "quay.md"
    text = path.read_text(encoding="utf-8")
    for year, expected in (("2024", []), ("2025", [("undeclared-namespace", "namespace")])):
        path.write_text(text.replace("namespace: semantic", f"namespace: semantic/{year}"), encoding="utf-8")
        assert bench.codes() == expected


def test_a_required_attribute_without_a_definition_is_declared(bench):
    bench.ontology("harbor", NAMESPACES + "entity_types:\n- name: berth\n  base: semantic\n  schema: {required: [depth]}\n")
    bench.record()
    assert bench.codes() == []


@pytest.mark.parametrize("traits, codes", [
    ("cited: {requires: [citations], extends: [noted]}, noted: {requires: [tags]}", ["citations", "tags"]),
    ("cited: {extends: [left, right]}, left: {extends: [top]}, right: {extends: [top]}, top: {requires: [tags]}", ["tags"]),
    ("cited: {extends: [gone]}", []),
    ("cited: {extends: [noted]}, noted: {requires: [tags], extends: [cited]}", ["tags"]),
])
def test_a_trait_takes_over_what_the_traits_that_it_extends_require(bench, traits, codes):
    bench.ontology("harbor", NAMESPACES + f"traits: {{{traits}}}\nentity_types:\n- {{name: berth, base: semantic, traits: [cited]}}\n")
    bench.record(entity="{name: Quay, entity_type: berth}")
    assert bench.codes() == [("missing-attribute", place) for place in codes]


def test_the_body_is_the_content_that_a_trait_requires(bench):
    bench.ontology("harbor", NAMESPACES + "traits:\n  told: {requires: [content]}\nentity_types:\n- {name: berth, base: semantic, traits: [told]}\n")
    bench.record(entity="{name: Quay, entity_type: berth}")
    assert bench.codes() == []
    path = bench.records / "quay.md"
    path.write_text(path.read_text(encoding="utf-8").replace("quay is invented.", ""), encoding="utf-8")
    assert bench.codes() == [("missing-attribute", "content")]


@pytest.mark.parametrize("traits, cyclic", [
    ("  a: {extends: [b], fields: {depth: {type: number}}}\n  b: {extends: [a], fields: {depth: {type: string}}}\n", ["a", "b"]),
    ("  a: {extends: [a]}\n  b: {extends: [a]}\n", ["a"]),
])
def test_a_trait_that_extends_itself_is_an_error(bench, traits, cyclic):
    bench.ontology("harbor", NAMESPACES + "traits:\n" + traits + "entity_types:\n- {name: berth, base: semantic, traits: [a, b]}\n")
    bench.ontology("dock", extends="harbor")
    errors = _ontology_check.load(bench.ontologies)[1]
    assert [e.split("'")[1] for e in errors] == cyclic and "harbor.ontology.yaml" in errors[0]
    bench.record(entity="{name: Quay, entity_type: berth}")
    assert bench.codes() == []  # and it ends


@pytest.mark.parametrize("one, other, codes", [
    ("{ const: true }", "{ const: 1 }", ["trait-conflict"]),
    ("{ enum: [0, 2] }", "{ enum: [false, 2] }", ["trait-conflict"]),
    ("{ enum: [1, 2] }", "{ enum: [1] }", ["trait-conflict"]),
    ("{ const: 1 }", "{ const: 1.0 }", []),
    ("{ type: string, maxLength: 3 }", "{ maxLength: 3, type: string }", []),
])
def test_when_two_definitions_are_the_same(bench, one, other, codes):
    traits = f"traits:\n  lit:\n    fields:\n      lamp: {one}\n  signed:\n    fields:\n      lamp: {other}\n"
    bench.ontology("harbor", NAMESPACES + traits + BERTH.replace("  base: semantic\n", "  base: semantic\n  traits: [lit, signed]\n"))
    bench.record()
    assert [c for c, _ in bench.codes()] == codes


def test_a_definition_does_not_conflict_with_itself(bench):
    traits = "traits:\n  lit:\n    fields:\n      lamp: { type: number, default: .nan }\n"
    bench.ontology("harbor", NAMESPACES + traits + BERTH.replace("  base: semantic\n", "  base: semantic\n  traits: [lit]\n"))
    bench.record(entity="{name: Quay, entity_type: berth, depth: 4, lamp: bright}")
    assert bench.codes() == [("wrong-value", "entity.lamp")]


def test_a_conflict_that_a_replaced_trait_brings_belongs_to_the_ontology_that_replaces_it(bench):
    traits = "traits:\n  a: {fields: {depth: {type: number}}}\n  b: {fields: {depth: {type: number}}}\n"
    bench.ontology("coast", NAMESPACES + traits + "entity_types:\n- {name: berth, base: semantic, traits: [a, b]}\n")
    bench.ontology("harbor", "traits:\n  b: {fields: {depth: {type: string}}}\n", extends="coast")
    bench.ontology("dock", extends="harbor")
    bench.record(ontology="dock")
    problems = okf_validate.ontology_problems(bench.records, bench.ontologies)
    assert [(p["code"], p["ontology"]) for p in problems] == [("trait-conflict", "harbor")]


# --- Relationships ----------------------------------------------------------------------


MOORS = NAMESPACES + "entity_types:\n- {name: berth, base: semantic}\n- {name: ferry, base: semantic}\nrelationships:\n  moors-at: {from: [ferry], to: [berth]}\n"
FERRY = "{name: Heron, entity_type: ferry}"


@pytest.mark.parametrize("target, expected", [
    ("/quay.md", []),
    ("quay.md", []),
    (f"urn:mif:{ID % 1}", []),
    ("https://example.org/quay", []),
    ("HTTPS://example.org/quay", []),
    ("ftp://example.org/quay", []),
    ("../outside.md", ["missing-target"]),
    ("/index.md", []),
    ("urn:mif:entity:berth:quay", ["missing-target"]),
    ("urn:mif:entity:berth", ["missing-target"]),
    ("urn:mif:agent:quay", []),
    ("urn:mif:quay", ["missing-target"]),
    ("/gone.md", ["missing-target"]),
    ("/heron.md", ["forbidden-target"]),
])
def test_each_form_of_a_target(bench, target, expected):
    bench.ontology("harbor", MOORS)
    bench.record(entity="{name: Quay, entity_type: berth}")
    bench.record("heron", 2, entity=FERRY, links=[("moors-at", target)])
    shutil.copy(bench.records / "heron.md", bench.records.parent / "outside.md")
    (bench.records / "index.md").write_text("# Index\n", encoding="utf-8")
    assert [c for c, _ in bench.codes()] == expected


def entity(bench, name: str, text: str):
    path = bench.records / ".mif/entities" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.mark.parametrize("name, token", [
    ("Berth", "berth"), ("BoardGame", "board-game"), ("board game", "board-game"), ("URLName", "url-name"), ("tug-pilot", "tug-pilot"),
])
def test_an_entity_is_found_by_its_type_with_hyphens(bench, name, token):
    bench.ontology("harbor", MOORS.replace("to: [berth]", "to: []"))
    entity(bench, "one.yaml", f"id: quay\ntype: {name}\nname: Quay\n")
    bench.record(entity=FERRY, links=[("moors-at", f"urn:mif:entity:{token}:quay"), ("moors-at", f"urn:mif:entity:{token}x:quay")])
    assert bench.codes() == [("missing-target", "relationships[1]")]


def test_an_entity_with_two_records_is_found_and_not_judged(bench):
    bench.ontology("harbor", MOORS)
    entity(bench, "one.yaml", "id: heron\ntype: Ferry\nname: Heron\n")
    bench.record(entity=FERRY, links=[("moors-at", "urn:mif:entity:ferry:heron")])
    assert bench.codes() == [("forbidden-target", "relationships[0]")]
    bench.record("heron", 2, entity="{name: Heron, entity_type: ferry, entity_id: 'urn:mif:entity:ferry:heron'}")
    assert bench.codes() == [("repeated-entity", "urn:mif:entity:ferry:heron")]


@pytest.mark.parametrize("fields, codes", [
    ("entity_type: ferry, entity_id: heron", ["forbidden-target"]),
    ("entity_type: ferry, entity_id: 'urn:mif:entity:ferry:heron'", ["forbidden-target"]),
    ("entity_type: ferry, entity_id: 'https://example.org/heron'", ["missing-target"]),
    ("entity_type: ferry, entity_id: 'urn:example:heron'", ["missing-target"]),
    ("entity_id: heron", ["missing-target"]),
    ("entity_type: ferry, entity_id: ' '", ["missing-target"]),
])
def test_what_an_entity_id_names(bench, fields, codes):
    bench.ontology("harbor", MOORS)
    bench.record(entity=FERRY, links=[("moors-at", "urn:mif:entity:ferry:heron")])
    bench.record("heron", 2, entity=f"{{name: Heron, {fields}}}")
    assert [c for c, _ in bench.codes()] == codes


def test_a_short_entity_id_can_contain_a_colon(bench):
    bench.ontology("harbor", MOORS)
    bench.record(entity=FERRY, links=[("moors-at", "urn:mif:entity:ferry:tag:001")])
    bench.record("heron", 2, entity="{name: Heron, entity_type: ferry, entity_id: 'tag:001'}")
    assert [c for c, _ in bench.codes()] == ["forbidden-target"]


def test_a_symbolic_link_is_no_second_claim(bench):
    bench.ontology("harbor", MOORS)
    entity(bench, "one.yaml", "id: heron\ntype: Ferry\nname: Heron\n")
    (bench.records / ".mif/entities/two.yaml").symlink_to("one.yaml")
    bench.record("gull", 1, entity="{name: Gull, entity_type: ferry, entity_id: gull}")
    (bench.records / "again.md").symlink_to("gull.md")
    assert bench.codes() == []


def test_a_repeated_entity_names_its_files(bench):
    bench.ontology("harbor", MOORS)
    entity(bench, "one.yaml", "id: heron\ntype: Ferry\nname: Heron\n")
    bench.record("heron", 2, ontology="", entity="{name: Heron, entity_type: ferry, entity_id: heron}")
    bench.record(entity=FERRY)
    code, output = bench.run(str(bench.records), "--ontologies", str(bench.ontologies), "--strict-ontologies")
    line = next(x for x in output.splitlines() if "[repeated-entity]" in x)
    assert "urn:mif:entity:ferry:heron" in line and "one.yaml" in line and "heron.md" in line and "ERROR" not in line


def test_a_symmetric_relationship_judges_an_entity_by_from_too(bench):
    bench.ontology("harbor", MOORS.replace("to: [berth]}", "to: [berth], symmetric: true}"))
    entity(bench, "one.yaml", "id: heron\ntype: Ferry\nname: Heron\n")
    bench.record(entity="{name: Quay, entity_type: berth}", links=[("moors-at", "urn:mif:entity:ferry:heron")])
    assert bench.codes() == []


@pytest.mark.parametrize("text", ["id: [", "- text\n", "id: quay\n", "id: 5\ntype: Berth\n"])
def test_a_file_that_is_no_entity_gives_a_warning(bench, text):
    entity(bench, "one.yaml", text)
    code, output = bench.run(str(bench.records), "--ontologies", str(bench.ontologies))
    assert "one.yaml: not used, because the record of an entity is YAML with an id and a type, both text" in output


def test_a_linked_bundle_can_be_named_by_a_path(bench):
    bench.ontology("harbor", MOORS)
    linked = Bench.__new__(Bench)
    linked.records = bench.records.parent / "pier"
    linked.records.mkdir()
    linked.record("quay", 1, entity=FERRY)
    (bench.records / ".mif").mkdir()
    (bench.records / ".mif/config.yaml").write_text("linked_bundles:\n- {name: pier, location: ../pier}\n", encoding="utf-8")
    (linked.records / "index.md").write_text("# Index\n", encoding="utf-8")
    links = [("moors-at", "../pier/quay.md"), ("moors-at", "../pier/index.md"), ("moors-at", "../pier/gone.md")]
    bench.record("heron", 2, entity=FERRY, links=links)
    assert bench.codes() == [("forbidden-target", "relationships[0]"), ("missing-target", "relationships[2]")]


def test_a_concept_that_is_a_symbolic_link_has_its_links_where_it_is(bench):
    bench.ontology("harbor", MOORS)
    bench.record(entity="{name: Quay, entity_type: berth}")
    bench.record("heron", 2, entity=FERRY, links=[("moors-at", "quay.md")])
    (bench.records / "heron.md").rename(bench.records.parent / "stored.md")
    (bench.records / "heron.md").symlink_to(bench.records.parent / "stored.md")
    assert bench.codes() == []


def test_a_config_that_cannot_be_used_brings_no_other_errors(bench):
    (bench.records / ".mif").mkdir()
    (bench.records / ".mif/config.yaml").write_text("relationship_types: 5\n", encoding="utf-8")
    bench.record(links=[("farm:breeds-with", "/quay.md"), ("relates-to", f"urn:mif:{ID % 9}"), ("sails-to", "/quay.md")])
    assert bench.codes() == []


def test_a_type_that_the_config_does_not_declare_is_reported_once(bench):
    (bench.records / ".mif").mkdir()
    (bench.records / ".mif/config.yaml").write_text("relationship_types:\n- {name: SailsTo, namespace: farm}\n", encoding="utf-8")
    bench.record(links=[("farm:breeds-with", "/quay.md")])
    code, seen = bench.run(str(bench.records), "--ontologies", str(bench.ontologies))
    assert code == 1 and "FAILED with 1 error(s)" in seen


def test_a_route_that_follows_an_inverse_gets_the_type_to_use(bench):
    route = "discovery:\n  strategies:\n  - {name: r, start: boat, follow: [gives-berth-to, superseded-by]}\n"
    bench.ontology("harbor", NAMESPACES + BERTH + "relationships:\n  moors-at: {inverse: gives-berth-to}\n" + route)
    bench.record()
    found = [p["message"] for p in okf_validate.ontology_problems(bench.records, bench.ontologies) if ".follow" in p["place"]]
    assert ["follow that one with 'direction: incoming'" in m for m in found] == [True, True]
    assert "'moors-at'" in found[0] and "'supersedes'" in found[1]


def test_a_name_with_an_underscore_is_named_in_the_message(bench):
    bench.ontology("harbor", MOORS.replace("moors-at", "moors_at"))
    bench.record("heron", 2, entity=FERRY, links=[("moors_at", "/heron.md")])
    problems = okf_validate.ontology_problems(bench.records, bench.ontologies)
    assert [p["code"] for p in problems] == ["undeclared-relationship", "unusable-name"] and "'moors_at' is not in lowercase with hyphens" in problems[0]["message"]


@pytest.mark.parametrize("prefix", ["", "tide:"])
def test_a_name_that_only_looks_alike_gives_no_hint_about_its_form(bench, prefix):
    bench.ontology("harbor", MOORS.replace("moors-at", f"{prefix}moors-at"))
    bench.record("heron", 2, entity=FERRY, links=[(f"{prefix}moorsat", "/heron.md")])
    problems = okf_validate.ontology_problems(bench.records, bench.ontologies)
    assert [p["message"] for p in problems] == [f"nothing declares the relationship type '{prefix}moorsat'"]


def test_an_end_without_an_entity_type_is_not_judged(bench):
    bench.ontology("harbor", MOORS)
    bench.record(entity="")
    bench.record("heron", 2, entity=FERRY, links=[("moors-at", "/quay.md")])
    assert bench.codes() == []


def test_a_target_can_have_a_subtype_that_only_its_own_ontology_defines(bench):
    bench.ontology("harbor", MOORS)
    bench.ontology("dock", "entity_types:\n- {name: jetty, base: semantic, subtype_of: [berth]}\n", extends="harbor")
    bench.record(ontology="dock", entity="{name: Quay, entity_type: jetty}")
    bench.record("heron", 2, entity=FERRY, links=[("moors-at", "/quay.md")])
    assert bench.codes() == []


def test_a_conflict_of_a_parent_is_not_reported_again(bench):
    bench.ontology("east", MOORS)
    bench.ontology("west", MOORS.replace("to: [berth]", "to: [ferry]"))
    bench.ontology("harbor", extends="east, west")
    bench.ontology("dock", extends="harbor")
    bench.record(ontology="dock", entity=FERRY)
    problems = okf_validate.ontology_problems(bench.records, bench.ontologies)
    assert [(p["code"], p.get("ontology")) for p in problems] == [("relationship-conflict", "harbor")]


@pytest.mark.parametrize("west, codes", [
    ("semantic", []),  # the same root, which the other ontology writes with the underscore
    ("episodic", [("namespace-conflict", "harbor")]),
    ("episodic}, _semantic: {description: Facts", [("namespace-conflict", "harbor")]),  # both forms
])
def test_a_type_hint_is_compared_for_both_forms_of_a_root(bench, west, codes):
    bench.ontology("east", "namespaces: {_semantic: {type_hint: semantic}}\n" + BERTH)
    bench.ontology("west", f"namespaces: {{semantic: {{type_hint: {west}}}}}\n")
    bench.ontology("harbor", extends="east, west")
    bench.ontology("dock", extends="harbor")
    bench.record(ontology="dock")
    problems = okf_validate.ontology_problems(bench.records, bench.ontologies)
    assert [(p["code"], p.get("ontology")) for p in problems] == codes
    assert {p["place"] for p in problems} <= {"namespaces.semantic.type_hint"}  # never with the underscore


@pytest.mark.parametrize("declared, used", [("semantic", "_semantic"), ("_semantic", "semantic"), ("_semantic", "_semantic")])
def test_a_record_and_an_ontology_can_each_write_either_form(bench, declared, used):
    bench.ontology("harbor", f"namespaces:\n  {declared}: {{}}\n" + BERTH)
    bench.record()
    path = bench.records / "quay.md"
    path.write_text(path.read_text(encoding="utf-8").replace("namespace: semantic", f"namespace: {used}"), encoding="utf-8")
    assert bench.codes() == []


def test_a_missing_target_is_found_without_the_ontology(bench):
    bench.record(ontology="gone", links=[("relates-to", "/quay.md"), ("relates-to", "/gone.md")])
    assert bench.codes() == [("missing-target", "relationships[1]"), ("ontology-not-found", "ontology.id")]


def test_the_place_counts_every_entry_of_the_list(bench):
    bench.record(links=[("relates-to", "/quay.md"), ("sails-to", "/quay.md")])
    path = bench.records / "quay.md"
    path.write_text(path.read_text(encoding="utf-8").replace("relationships:\n", "relationships:\n- text\n"), encoding="utf-8")
    assert bench.codes() == [("undeclared-relationship", "relationships[2]")]
