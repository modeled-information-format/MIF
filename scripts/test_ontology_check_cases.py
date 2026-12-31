#!/usr/bin/env python3
"""The shared cases in test/ontology-check/: are they sound, and does okf_validate.py pass
them? test/ontology-check/README.md describes the format.

A case that okf_validate.py does not pass yet is on the pending list. A pending case that
passes is a failure, so that the list shrinks with the work."""
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

import jsonschema
import pytest
import yaml
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import _ontology_check  # noqa: E402  (local module, path set above)
import mif_convert  # noqa: E402  (local module, path set above)
import okf_validate  # noqa: E402  (local module, path set above)

SUITE = ROOT / "test" / "ontology-check"
FOLDERS = ("ontologies", "records")
SEVERITIES = ("error", "warning")


def _validator(name: str) -> jsonschema.Draft202012Validator:
    schemas = [json.loads(f.read_text(encoding="utf-8")) for f in (ROOT / "schema").rglob("*.schema.json")]
    registry = Registry().with_resources((s["$id"], Resource.from_contents(s)) for s in schemas)
    schema = json.loads((ROOT / "schema" / name).read_text(encoding="utf-8"))
    return jsonschema.Draft202012Validator(
        schema, registry=registry, format_checker=jsonschema.Draft202012Validator.FORMAT_CHECKER
    )


MIF = _validator("mif.schema.json")
ONTOLOGY = _validator("ontology/ontology.schema.json")


def load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def names(suite: Path) -> list[str]:
    folder = suite / "cases"
    return sorted(f.name for f in folder.iterdir() if f.is_dir()) if folder.is_dir() else []


# --- Are the cases sound? ---------------------------------------------------------------


def _ontology_faults(folder: Path, ids: set[str], missing: set[str]) -> list[str]:
    """What is wrong with the ontologies of a case. Adds their ids to `ids`. The ontologies
    in `missing` are expected to extend one that is not there."""
    faults, parents = [], []
    for path in sorted(folder.rglob("*.ontology.yaml")):
        try:
            data = load(path)
        except yaml.YAMLError:
            faults.append(f"{path.name} is not valid YAML")
            continue
        errors = [e.message for e in ONTOLOGY.iter_errors(data)]
        faults += [f"{path.name}: {e}" for e in errors]
        meta = data.get("ontology") if isinstance(data, dict) else None
        if errors or not meta:
            faults += [] if errors else [f"{path.name}: has no ontology block"]
            continue
        if path.name != f"{meta['id']}.ontology.yaml":
            faults.append(f"{path.name}: the file is not named after its id {meta['id']}")
        ids.add(meta["id"])
        parents += [(path.name, p) for p in meta.get("extends") or [] if meta["id"] not in missing]
    return faults + [f"{name}: extends {p}, which is not in the case" for name, p in parents if p not in ids]


def _record_faults(folder: Path, ids: set[str]) -> list[str]:
    """What is wrong with the records of a case, apart from their ontology. Adds their ids."""
    faults = list(okf_validate.validate_bundle(folder)[0])
    for path in sorted((folder / ".mif/entities").rglob("*.yaml")):
        try:
            entity = load(path)
        except yaml.YAMLError:
            entity = None
        if not isinstance(entity, dict) or not all(isinstance(entity.get(k), str) for k in ("id", "type", "name")):
            faults.append(f"{path.name} is not an entity with an id, a type and a name")
    for path in mif_convert.iter_concepts(folder):
        try:
            frontmatter, body = mif_convert.parse_markdown(path.read_text(encoding="utf-8"))
        except (ValueError, yaml.YAMLError):
            continue  # validate_bundle reports it
        faults += [f"{path.name}: {e.message}" for e in MIF.iter_errors(mif_convert.md_to_jsonld(frontmatter, body))]
        record = str(frontmatter.get("id"))
        if record in ids:
            faults.append(f"{path.name}: the id {record} is there twice")
        ids.add(record)
    return faults


def _problem_faults(problem, codes: dict, ids: dict[str, set[str]]) -> list[str]:
    """What is wrong with one expected problem."""
    if not isinstance(problem, dict):
        return [f"the problem {problem!r} is not a mapping"]
    faults = [f"a problem has the unknown key {k}" for k in problem.keys() - {"code", "record", "ontology", "place", "severity", "strict"}]
    code = problem.get("code")
    if code not in codes:
        return [*faults, f"the code {code} is not in codes.yaml"]
    if not isinstance(problem.get("place"), str):
        faults.append(f"{code} has no place")
    for key in ("severity", "strict"):
        if problem.get(key) != codes[code].get(key):
            faults.append(f"{code}: {key} is {problem.get(key)}, and codes.yaml says {codes[code].get(key)}")
    owners = [k for k in ids if k in problem]
    if len(owners) != (0 if code.startswith("no-") or code == "repeated-entity" or str(problem.get("place")).startswith("relationship_types[") else 1):
        faults.append(f"{code} must name one record or ontology, and an empty folder, .mif/config.yaml or a repeated entity none")
    faults += [f"{code}: no {k} has the id {problem[k]}" for k in owners if problem[k] not in ids[k]]
    return faults


def case_faults(suite: Path, name: str) -> list[str]:
    """What is wrong with one case. An empty list means that it is sound."""
    case, codes = suite / "cases" / name, load(suite / "codes.yaml")
    try:
        expected = load(case / "expected.yaml")
    except (OSError, yaml.YAMLError):
        return ["expected.yaml is missing or is not valid YAML"]
    if not isinstance(expected, dict) or not isinstance(expected.get("problems"), list):
        return ["expected.yaml has no list of problems"]
    faults = [f"expected.yaml has the unknown key {k}" for k in expected.keys() - {"description", "problems", "phrases", "types", "strategies", "clean_case", "empty"}]
    if not expected.get("description"):
        faults.append("expected.yaml has no description")
    faults += [f"{f.name} does not belong in a case" for f in case.iterdir() if f.name not in (*FOLDERS, "linked", "expected.yaml")]
    for folder, pattern in zip(FOLDERS, ("*.ontology.yaml", "*.md")):
        found = any((case / folder).rglob(pattern))
        if found == (expected.get("empty") == folder):
            faults.append(f"{folder} is {'not ' if found else ''}empty, and expected.yaml does not say so")
        others = [f.name for f in (case / folder).rglob("*") if f.is_file() and not f.match(pattern) and f.parent.name != ".mif" and f.name != ".gitkeep"
                  and not (f.match("*.yaml") and (case / "records/.mif/entities") in f.parents)]
        faults += [f"{folder}/{f} does not belong in a case" for f in others]
    ids: dict[str, set[str]] = {"ontology": set(), "record": set()}
    missing = {
        p.get("ontology") for p in expected["problems"]
        if isinstance(p, dict) and p.get("code") == "ontology-not-found"
    }
    faults += _ontology_faults(case / "ontologies", ids["ontology"], missing)
    faults += _record_faults(case / "records", ids["record"])
    if (case / "linked").is_dir():
        faults += _record_faults(case / "linked", set())
    for problem in expected["problems"]:
        faults += _problem_faults(problem, codes, ids)
    clean = expected.get("clean_case")
    if bool(expected["problems"]) != bool(clean):
        faults.append("a case with problems names a clean_case, and no other case does")
    elif clean:
        path = suite / "cases" / clean / "expected.yaml"
        if not path.is_file() or load(path).get("problems") != []:
            faults.append(f"the clean_case {clean} is not there, or has problems")
    return faults


def suite_faults(suite: Path) -> list[str]:
    """What is wrong with the lists around the cases."""
    cases, codes = names(suite), load(suite / "codes.yaml")
    if not cases:
        return ["there is no case"]
    faults = [
        f"codes.yaml: {code} needs a meaning and a severity"
        for code, entry in codes.items()
        if not entry.get("meaning") or entry.get("severity") not in SEVERITIES
        or entry.get("strict", "error") not in SEVERITIES
    ]
    used = set()
    for name in cases:
        path = suite / "cases" / name / "expected.yaml"
        if path.is_file():
            used |= {p.get("code") for p in load(path).get("problems") or [] if isinstance(p, dict)}
    faults += [f"no case has the code {code}" for code in codes if code not in used]
    pending = load(suite / "pending-okf-validate.yaml") or []
    faults += [f"the pending case {name} is not there" for name in pending if name not in cases]
    return faults + [f"the pending case {name} is listed twice" for name, n in Counter(pending).items() if n > 1]


# --- Does a tool pass them? -------------------------------------------------------------


def _key(problem: dict, strict: bool) -> tuple:
    severity = problem.get("strict", problem["severity"]) if strict else problem["severity"]
    return (problem["code"], problem.get("record"), problem.get("ontology"), problem["place"], severity)


def passes(suite: Path, name: str, check) -> bool:
    """Whether `check(records, ontologies, strict)` reports exactly the expected problems, by
    default and in strict mode. It returns a list of problems with the keys of expected.yaml;
    `severity` is the one of the mode. No check passes no case."""
    if check is None:
        return False
    case = suite / "cases" / name
    problems = load(case / "expected.yaml")["problems"]
    return all(
        Counter(_key(p, strict) for p in problems)
        == Counter(_key(p, False) for p in check(case / "records", case / "ontologies", strict))
        for strict in (False, True)
    )


def pending_faults(suite: Path, check) -> list[str]:
    """Each case whose result is not what the pending list says."""
    pending = load(suite / "pending-okf-validate.yaml") or []
    faults = []
    for name in names(suite):
        passed = passes(suite, name, check)
        if passed and name in pending:
            faults.append(f"{name} passes now: take it off the pending list")
        if not passed and name not in pending:
            faults.append(f"{name} does not pass")
    return faults


def _plain(phrases: dict) -> dict:
    return {way: sorted(" ".join(text.lower().split()) for text in texts) for way, texts in phrases.items()}


def phrases_fault(suite: Path, name: str) -> str | None:
    """Whether _ontology_check.py uses other phrases than the case says. Order, upper case and more
    than one space do not count."""
    case, found = suite / "cases" / name, {}
    expected = load(case / "expected.yaml").get("phrases") or {}
    ontologies = _ontology_check.load(case / "ontologies")[0]
    for oid, relationships in expected.items():
        for relationship in relationships:
            used = ontologies.phrases(oid, relationship)[0]
            found.setdefault(oid, {})[relationship] = _plain(used)
    wanted = {o: {r: _plain(p) for r, p in rs.items()} for o, rs in expected.items()}
    return None if found == wanted else f"{name}: {found} is used, not {wanted}"


def types_fault(suite: Path, name: str) -> str | None:
    """Whether another `symmetric`, `inverse` or `weight` holds than the case says."""
    case = suite / "cases" / name
    wanted = load(case / "expected.yaml")["types"]
    ontologies = _ontology_check.load(case / "ontologies")[0]
    declared = okf_validate._declared_types(okf_validate._load_relationship_types_config(case / "records")[0] or {})
    found = {oid: {kind: ontologies.settled(oid, kind, declared.get(kind)) for kind in types} for oid, types in wanted.items()}
    return None if found == wanted else f"{name}: {found} holds, not {wanted}"


def test_the_fields_that_hold_for_a_type():
    with_types = [name for name in names(SUITE) if "types" in load(SUITE / "cases" / name / "expected.yaml")]
    assert with_types
    assert [fault for name in with_types if (fault := types_fault(SUITE, name))] == []


def test_a_wrong_field_of_a_type_is_reported(suite):
    replace(suite / "cases/type-fields/expected.yaml", "weight: 0.6", "weight: 0.5")
    assert "'weight': 0.5" in types_fault(suite, "type-fields")


def strategies_fault(suite: Path, name: str) -> str | None:
    """Whether other strategies are used than the case says."""
    case = suite / "cases" / name
    wanted = load(case / "expected.yaml")["strategies"]
    ontologies = _ontology_check.load(case / "ontologies")[0]
    found = {oid: ontologies.strategies(oid) for oid in wanted}
    return None if found == wanted else f"{name}: {found} is used, not {wanted}"


def test_the_strategies_that_are_used():
    with_strategies = [name for name in names(SUITE) if "strategies" in load(SUITE / "cases" / name / "expected.yaml")]
    assert with_strategies
    assert [fault for name in with_strategies if (fault := strategies_fault(SUITE, name))] == []


def test_a_wrong_direction_is_reported(suite):
    replace(suite / "cases/strategies/expected.yaml", "relates-to: either", "relates-to: incoming")
    assert "'relates-to': 'incoming'" in strategies_fault(suite, "strategies")


def test_the_phrases_that_are_used():
    with_phrases = [name for name in names(SUITE) if "phrases" in load(SUITE / "cases" / name / "expected.yaml")]
    assert with_phrases
    assert [fault for name in with_phrases if (fault := phrases_fault(SUITE, name))] == []


def test_a_wrong_phrase_is_reported(suite):
    replace(suite / "cases/phrases-valid/expected.yaml", "gives a berth to", "gives a bed to")
    assert "gives a bed to" in phrases_fault(suite, "phrases-valid")


def invalid_faults(path: Path) -> list[str]:
    """What is wrong with a file that the schema has to refuse, because of the one key that its name starts with."""
    errors = list(ONTOLOGY.iter_errors(load(path)))
    faults = [] if errors else [f"{path.name} is valid"]
    return faults + [f"{path.name}: {e.message}" for e in errors if path.name.split("-")[0] not in e.absolute_path]


def test_the_schema_refuses_each_invalid_file(tmp_path):
    files = sorted((SUITE / "invalid").iterdir())
    assert files
    assert [fault for path in files for fault in invalid_faults(path)] == []
    # With right values in place of the wrong one, the same file is valid.
    data = load(files[0])
    data["relationships"] = {"moors-at": {"phrases": {"forward": ["moors at"]}, "inverse": "holds", "weight": 1}}
    data["discovery"] = {"description": "Ways", "strategies": [{"name": "berths", "start": "ferry", "follow": ["moors-at", {"type": "uses"}]}]}
    (tmp_path / "right.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")
    assert invalid_faults(tmp_path / "right.yaml") == ["right.yaml is valid"]


def test_the_lists_fit_the_cases():
    assert suite_faults(SUITE) == []


@pytest.mark.parametrize("name", names(SUITE))
def test_case_is_sound(name):
    assert case_faults(SUITE, name) == []


def test_okf_validate_passes_all_but_the_pending_cases():
    assert pending_faults(SUITE, okf_validate.ontology_problems) == []


# --- Does this file notice a fault? -----------------------------------------------------


@pytest.fixture
def suite(tmp_path):
    shutil.copytree(SUITE, tmp_path / "suite")
    return tmp_path / "suite"


def replace(path: Path, old: str, new: str):
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


# (case, file, old text, new text, a text in the fault)
CASE_FAULTS = [
    ("wrong-value", "expected.yaml", "problems:", "problems: [", "not valid YAML"),
    ("wrong-value", "expected.yaml", "problems:", "problem:", "no list of problems"),
    ("valid-record", "expected.yaml", "problems: []", "problems: [text]", "is not a mapping"),
    ("wrong-value", "expected.yaml", "description:", "note:", "unknown key note"),
    ("wrong-value", "expected.yaml", "description:", "note:", "no description"),
    ("wrong-value", "expected.yaml", "code: wrong-value", "code: wrong-valeu", "wrong-valeu is not in codes.yaml"),
    ("wrong-value", "expected.yaml", "place:", "where:", "unknown key where"),
    ("wrong-value", "expected.yaml", "place:", "where:", "has no place"),
    ("wrong-value", "expected.yaml", "severity: error", "severity: warning", "codes.yaml says error"),
    ("undeclared-attribute", "expected.yaml", "    strict: error\n", "", "strict is None"),
    ("wrong-value", "expected.yaml", "000000000001", "000000000009", "no record has the id"),
    ("trait-conflict", "expected.yaml", "ontology: harbor", "ontology: harbour", "no ontology has the id"),
    ("trait-conflict", "expected.yaml", "    ontology: harbor\n", "", "must name one record or ontology"),
    ("wrong-value", "expected.yaml", "clean_case: valid-record\n", "", "names a clean_case"),
    ("wrong-value", "expected.yaml", "clean_case: valid-record", "clean_case: unknown-type", "or has problems"),
    ("wrong-value", "expected.yaml", "clean_case: valid-record", "clean_case: gone", "is not there"),
    ("no-records", "expected.yaml", "empty: records\n", "", "records is empty"),
    ("wrong-value", "expected.yaml", "problems:", "empty: records\nproblems:", "records is not empty"),
    ("valid-record", "ontologies/harbor.ontology.yaml", "entity_types:", "entity_types: [", "not valid YAML"),
    ("valid-record", "ontologies/harbor.ontology.yaml", "base: semantic", "base: solid", "'solid' is not one of"),
    ("valid-record", "ontologies/harbor.ontology.yaml", "ontology:", "ontologyy:", "no ontology block"),
    ("valid-record", "ontologies/harbor.ontology.yaml", "id: harbor", "id: port", "not named after its id"),
    ("namespace-inherited", "ontologies/harbor.ontology.yaml", "[shore]", "[beach]", "extends beach"),
    ("parent-not-found", "expected.yaml", "ontology-not-found", "trait-conflict", "extends coast"),
    ("linked-target", "linked/quay.md", "type: semantic", "type: solid", "'solid' is not one of"),
    ("valid-record", "records/quay.md", "type: semantic", "type: solid", "'solid' is not one of"),
    ("valid-record", "records/quay.md", "title:", "titel:", "not MIF fields"),
    ("valid-record", "records/quay.md", "title: North Quay", "title: [", "quay.md"),
    ("entity-target", "records/.mif/entities/harbor-pilot/ada-reyes.yaml", "id:", "di:", "not an entity"),
    ("entity-target", "records/.mif/entities/harbor-pilot/ada-reyes.yaml", "id:", "id: [", "not an entity"),
    ("entity-repeated", "expected.yaml", "    place:", "    record: 00000000-0000-4000-8000-000000000002\n    place:", "a repeated entity none"),
    ("subtype-ends", "records/heron.md", "id: 00000000-0000-4000-8000-000000000002", "id: 00000000-0000-4000-8000-000000000001", "is there twice"),
]


@pytest.mark.parametrize("name, file, old, new, needle", CASE_FAULTS)
def test_a_fault_in_a_case_is_reported(suite, name, file, old, new, needle):
    replace(suite / "cases" / name / file, old, new)
    faults = case_faults(suite, name)
    assert any(needle in fault for fault in faults), faults


@pytest.mark.parametrize("path", ["notes.txt", "records/notes.txt", "records/boats/notes.txt", "records/boats/quay.yaml", "ontologies/harbor.yaml"])
def test_a_file_that_does_not_belong_is_reported(suite, path):
    (suite / "cases" / "valid-record" / path).parent.mkdir(exist_ok=True)
    (suite / "cases" / "valid-record" / path).write_text("x", encoding="utf-8")
    assert [f for f in case_faults(suite, "valid-record") if "does not belong" in f]


# (file, old text, new text, a text in the fault)
SUITE_FAULTS = [
    ("codes.yaml", "unknown-type:", "unknown-typo:", "no case has the code unknown-typo"),
    ("codes.yaml", "severity: error", "severity: fatal", "needs a meaning and a severity"),
    ("pending-okf-validate.yaml", "- valid-record", "- valid-recrod", "valid-recrod is not there"),
    ("pending-okf-validate.yaml", "- valid-record", "- wrong-value", "wrong-value is listed twice"),
]


@pytest.mark.parametrize("file, old, new, needle", SUITE_FAULTS)
def test_a_fault_in_a_list_is_reported(suite, file, old, new, needle):
    if file.startswith("pending"):  # filled here, because the real list ends empty
        (suite / file).write_text("- valid-record\n- wrong-value\n", encoding="utf-8")
    replace(suite / file, old, new)
    faults = suite_faults(suite)
    assert any(needle in fault for fault in faults), faults


def test_a_suite_without_cases_is_reported(suite):
    shutil.rmtree(suite / "cases")
    assert suite_faults(suite) == ["there is no case"]


def answers(suite: Path, change=lambda problems: problems):
    """A check that gives the expected answer of each case, changed by `change`."""

    def check(records, ontologies, strict):
        problems = load(records.parent / "expected.yaml")["problems"]
        return change([{**p, "severity": _key(p, strict)[4]} for p in problems])

    return check


def test_the_pending_list_must_fit_the_results(suite):
    pending = suite / "pending-okf-validate.yaml"
    pending.write_text("[]\n", encoding="utf-8")
    assert pending_faults(suite, answers(suite)) == []
    assert len(pending_faults(suite, None)) == len(names(suite))
    pending.write_text("- wrong-value\n", encoding="utf-8")
    assert pending_faults(suite, answers(suite)) == ["wrong-value passes now: take it off the pending list"]


@pytest.mark.parametrize("change", [
    lambda problems: [],
    lambda problems: problems * 2,
    lambda problems: [{**p, "code": "unknown-type"} for p in problems],
    lambda problems: [{**p, "record": "another"} for p in problems],
    lambda problems: [{**p, "place": "title"} for p in problems],
    lambda problems: [{**p, "severity": "warning"} for p in problems],
], ids=["none", "twice", "code", "record", "place", "severity"])
def test_a_wrong_answer_does_not_pass(suite, change):
    assert passes(suite, "undeclared-attribute", answers(suite))
    assert not passes(suite, "undeclared-attribute", answers(suite, change))
