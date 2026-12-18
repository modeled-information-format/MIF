---
title: "`latest` as the Version of an Ontology Reference"
description: "An ontology reference's version may be the literal `latest`, meaning the version of the ontology definition the consumer has loaded for that id. A definition's own version stays a semantic version, and a consumer that produces a durable artifact records the exact version it resolved."
type: adr
category: architecture
tags:
  - ontology
  - versioning
  - schema
status: accepted
created: 2026-12-12
updated: 2026-12-12
author: MIF Maintainers
project: MIF
technologies:
  - json-schema
audience:
  - developers
  - architects
related:
  - ADR-007-github-raw-urls-for-schema-ids.md
  - ADR-016-versioned-schema-mirror-publication.md
  - ADR-018-ontology-corpus-dedicated-repository-and-serving.md
  - ADR-023-relationship-inverse-and-weight.md
---

# ADR-022: `latest` as the Version of an Ontology Reference

## Status

Accepted (maintainer decision 2026-12-12; implemented in the same change)

## Context

### Background and Problem Statement

A concept MAY declare the ontology it conforms to (`SPECIFICATION.md` §4.3):
an `id`, an optional `version`, and an optional `uri`. The schema required a
`version`, when present, to be a semantic version.

A body of concepts that is kept in step with one ontology has no good value to
write there. The concepts and the ontology definition live together and move
together: when the definition's version rises, every concept that names the old
number is either edited, for no change in meaning, or left to disagree with the
definition it is in fact read against. Tools that compare the two then report a
mismatch on every concept.

Leaving `version` out is valid, but it says nothing. A consumer cannot tell a
concept whose author meant "whatever the definition is now" from one whose
author never thought about versions. A consumer that requires a version
statement, such as a release tool, can accept neither.

### Current Limitations

1. **A pinned number goes stale by design** when the concepts and the
   definition are maintained together.
2. **An absent version is not a statement**, so a consumer that requires one
   has nothing to accept.
3. **No way to say "follows the definition"** exists in the reference.

## Decision Drivers

### Primary Decision Drivers

1. **Say what the author means.** A concept that follows its ontology should be
   able to say so in the reference.
2. **Keep durable artifacts reproducible.** A release or export built from
   concepts must still be tied to one exact ontology version.
3. **Stay backward compatible.** Every reference that is valid today stays
   valid, with the same meaning.

### Secondary Decision Drivers

1. **No new network behavior.** Honoring the value must not require a consumer
   to fetch anything.
2. **Keep definitions strict.** An ontology definition's own version stays a
   semantic version.

## Considered Options

### Option 1: Leave the schema as it is; omit `version` to mean "current"

**Description**: Change nothing. A reference with no `version` is read as
following the loaded definition.

**Advantages**:

- No schema or specification change.

**Disadvantages**:

- Absence carries two meanings: "follows the definition" and "says nothing".
- A consumer that requires a version statement cannot require one.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Medium. Consumers would each decide what absence means.

### Option 2: A range, such as `^1` or `>=1.2`

**Description**: Let `version` hold a version requirement.

**Advantages**:

- A concept can bound the versions it accepts.

**Disadvantages**:

- A range grammar must be specified and implemented identically by every
  consumer, in every language.
- It still goes stale at the next major version, which is the editing burden
  this decision removes.

**Risk Assessment**:

- **Technical Risk**: High. Range grammars differ between ecosystems.
- **Schedule Risk**: Medium.
- **Ecosystem Risk**: High. Divergent implementations would disagree on
  validity.

### Option 3: The literal `latest` (chosen)

**Description**: `version` is a semantic version or the literal `latest`.
`latest` means the version of the ontology definition the consumer has loaded
for the reference's `id`.

**Advantages**:

- One fixed word; no grammar to implement.
- Distinct from absence, so a consumer can require a version statement.
- Additive: every existing reference is unchanged.

**Disadvantages**:

- A concept that says `latest` does not, by itself, record which version it was
  read against. A consumer that needs that must record it.
- The word also names the `/ontologies/latest/` serving alias (ADR-018); the
  specification has to say the two are unrelated.

**Risk Assessment**:

- **Technical Risk**: Low. One alternation in one pattern.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low to medium. A consumer on an earlier schema rejects
  the value until it adopts this release.

## Decision

An ontology reference's `version` takes one of three forms:

| Form | Meaning |
| --- | --- |
| A semantic version | The concept was written against that version. |
| The literal `latest` | The concept follows the ontology as it stands: the version is the one the definition loaded for this `id` declares. |
| Absent | The concept makes no statement about a version. |

`$defs.OntologyReference.version` in `schema/mif.schema.json` accepts
`^(latest|\d+\.\d+\.\d+.*)$`. The value is case-sensitive and exact.

A consumer:

- MUST NOT report a version mismatch for a reference whose `version` is
  `latest`.
- SHOULD say so when it has no definition loaded for the `id`, as for any
  reference it cannot resolve.
- SHOULD record the exact version it resolved, not the word `latest`, in any
  durable artifact it produces from the concept.

`latest` is valid only in a reference. The `version` of an ontology definition
(`schema/ontology/ontology.schema.json`) is unchanged and is always a semantic
version. `latest` does not name the `/ontologies/latest/` serving alias, and a
consumer need not fetch anything to honor it.

## Consequences

### Positive

1. Concepts maintained together with their ontology no longer need a bulk edit
   at each ontology version.
2. A consumer can require a version statement and accept `latest` as one.
3. Reproducibility is kept where it matters: in the artifact, as an exact
   version.

### Negative

1. A concept that says `latest`, read alone, does not tell which version it was
   written against. That knowledge moves to version control and to the
   artifacts built from the concept.
2. Consumers validating against a schema from before this release reject the
   value. Authors should adopt it only once their tools have.

### Neutral

1. The specification's minor version rises: the change is additive.
2. The change ships as specification 1.5.0 with its own schema mirror
   (ADR-016); released mirrors are not edited.

## Decision Outcome

Implemented in this change: the pattern and description in
`schema/mif.schema.json`, the three-form table and consumer rules in
`SPECIFICATION.md` §4.3, `docs/SCHEMA-REFERENCE.md`, a regression suite in
`scripts/test_ontology_reference_version.py` wired into
`.github/workflows/validate.yml`, one worked example that uses the value, and
the 1.5.0 schema mirror under `public/schema/`.

## Related Decisions

- [ADR-007: GitHub Raw URLs for Schema IDs](ADR-007-github-raw-urls-for-schema-ids.md): the schema `$id` is unversioned and does not change here.
- [ADR-016: Per-Version Schema Mirror Publication](ADR-016-versioned-schema-mirror-publication.md): how the changed schema reaches the served mirror at release.
- [ADR-018: Ontology Corpus: Dedicated Repository, Flat Layout, and Versioned Serving](ADR-018-ontology-corpus-dedicated-repository-and-serving.md): defines the `/ontologies/latest/` alias that this value is not.

## Links

- `SPECIFICATION.md` §4.3, "The `version` of a reference".

## More Information

- **Date:** 2026-12-12
- **Related ADRs:** ADR-007, ADR-016, ADR-018.

## Audit

### 2026-12-12

**Audited revision:** `dae45b2ec93fdf5c2a404624395a7567126ad5ad`

**Status:** Compliant

**Findings:**

| Finding | Files | Reference | Assessment |
|---------|-------|-----------|------------|
| A reference's `version` accepts a semantic version or `latest` | `schema/mif.schema.json` | `$defs.OntologyReference.properties.version.pattern` | compliant |
| A definition's own `version` is still a semantic version | `schema/ontology/ontology.schema.json` | `properties.ontology.properties.version.pattern` | compliant |
| The three forms and the consumer rules are specified | `SPECIFICATION.md` | §4.3, "The `version` of a reference" | compliant |
| Accepted and rejected values are tested | `scripts/test_ontology_reference_version.py` | step "Ontology reference version is semver or latest regression suite" in `validate.yml` | compliant |
| A worked example uses the value and passes every example gate | `docs/examples/memories/agriculture/soil-profile-example.md` | frontmatter `ontology.version` | compliant |
| The served schema and its 1.5.0 mirror carry the change | `public/schema/mif.schema.json`, `public/schema/1.5.0/mif.schema.json` | `$defs.OntologyReference.properties.version.pattern` | compliant |
| Released mirrors are unchanged | `public/schema/1.4.2/mif.schema.json` | same property; still the semantic-version-only pattern | compliant |

**Summary:** The source schema, the served schema and its 1.5.0 mirror, the
specification, the test suite, and one example carry the decision. It ships as
specification 1.5.0.

**Action Required:** None.
