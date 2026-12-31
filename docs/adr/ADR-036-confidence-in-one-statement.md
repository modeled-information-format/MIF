---
title: "Confidence in One Statement of a Concept"
description: "`provenance.statements` is a list in which each entry names one attribute, or one relationship by its type and target, and gives it a confidence from 0 to 1. `provenance.confidence` holds for everything that is not in the list."
type: adr
category: architecture
tags:
  - provenance
  - confidence
  - rdf
status: accepted
created: 2026-12-30
updated: 2026-12-30
author: MIF Maintainers
project: MIF
related:
  - ADR-013-provenance-lightweight-core-optional-prov-layer.md
  - ADR-025-conformance-level-of-every-field.md
  - ADR-035-json-ld-context-of-each-ontology.md
---

# ADR-036: Confidence in One Statement of a Concept

## Status

Accepted

## Context

### Background and Problem Statement

`provenance.confidence` is one number for the whole concept. A concept that holds a certain height and an
uncertain year of building can only give both the same number. An author has to split the
concept, or say too much or too little.

## Decision Drivers

### Primary Decision Drivers

1. WHEN a concept gives two statements a different confidence, THE RDF SHALL hold both numbers, each with its statement.
2. **The entity and the relationships keep their form**, so that tools that do not know the list still read them.

### Secondary Decision Drivers

1. **A mistake in the list can be found** without the ontology.

## Considered Options

### Option 1: A list under `provenance` (chosen)

**Description**: Each entry names an attribute, or a relationship by its type and target.

**Advantages**:

- Values and relationships stay as they are.
- All that is said about trust stands in one place.

**Disadvantages**:

- The name of a changed attribute or target has to be changed in two places. The validator reports it.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low: the list is optional.

### Option 2: A `confidence` beside each value

**Description**: An attribute becomes an object with `value` and `confidence`, and a relationship gets a new key.

**Advantages**:

- The number stands where the value does.

**Disadvantages**:

- An attribute has two forms, and the definitions in ontologies allow only one.
- The relationship object allows no new key.

**Disqualifying Factor**: It breaks every tool that reads attributes.

**Risk Assessment**:

- **Technical Risk**: High.
- **Schedule Risk**: Medium.
- **Ecosystem Risk**: High.

### Option 3: One concept for each uncertain statement

**Description**: Nothing changes in the format.

**Advantages**:

- No new field.

**Disadvantages**:

- One thing is spread over several concepts, and nothing says that they belong together.

**Disqualifying Factor**: It does not let one concept hold both.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Medium.

## Decision

`provenance.statements` is an optional list. Each entry has:

- `confidence`, a number from 0 to 1, and
- either `attribute`, the name of a field of the `entity` block, or `relationship`, with the `type`
  and `target` of an entry of `relationships`.

The concept has what an entry names, and no statement is named twice. The validator reports both as
errors. `provenance.confidence` holds for each statement that is not in the list. In RDF, each entry
is a node with `mif:confidence` and with `mif:aboutAttribute` or `mif:aboutRelationship`. An
attribute that the ontology does not define is named by `https://mif-spec.dev/ns/undefined/<name>`. The list
belongs to conformance Level 3.

## Consequences

### Positive

1. A certain and an uncertain statement can stand in one concept.
2. A query can leave out uncertain statements.

### Negative

1. A tool that does not know the list reads the confidence of the whole concept for every statement.
2. Two relationships with the same type and target cannot be told apart.
3. Only attributes and relationships can be named, not a sentence of the body, the title, or a tag.
4. A concept that already has `statements` under `provenance`, in another form, becomes invalid.

### Neutral

1. `trustLevel` and the source stay on the whole concept.

## Decision Outcome

Met when the case `statement-confidence` in `test/ontology-rdf/` and the tests in `scripts/test_statement_confidence.py` pass.

## Related Decisions

- [ADR-013: Provenance: Lightweight Core + Optional W3C-PROV Layer](ADR-013-provenance-lightweight-core-optional-prov-layer.md): the block that gets the list.
- [ADR-025: The Conformance Level of Every Field](ADR-025-conformance-level-of-every-field.md): proposed. It has to list this field at Level 3 if it is accepted.

## Links

- [Issue #425](https://github.com/modeled-information-format/MIF/issues/425)

## More Information

- **Date:** 2026-12-30
- **Source:** Derived from issue #425. Accepted by the owner on 2026-12-30, after its release with MIF 1.7.0.

## Audit

### 2026-12-30

The findings describe the state before this proposal.

**Audited revision:** `91818596efa44ea381b3b300473fdf1fefef05e8`

**Status:** Pending

**Findings:**

| Finding | Files | Reference | Assessment |
|---------|-------|-----------|------------|
| `confidence` is one number for the concept | `schema/mif.schema.json` | `$defs.Provenance.properties.confidence` | confirmed |
| The relationship object is closed | `schema/mif.schema.json` | `$defs.Relationship`, `additionalProperties` | confirmed |

**Summary:** The proposal is implemented on the branch that adds this record.

**Action Required:** None.
