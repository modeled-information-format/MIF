---
title: "Validity of a Relationship, in its `metadata`"
description: "A relationship may state when it holds, with validFrom and validUntil in its metadata. The two keys take the values that a concept's keys of the same names take, and say when the relationship holds, apart from when its concepts hold."
type: adr
category: architecture
tags:
  - relationships
  - temporal
status: accepted
created: 2026-12-17
updated: 2026-12-30
author: MIF Maintainers
project: MIF
technologies:
  - json-schema
audience:
  - developers
  - architects
related:
  - ADR-008-decay-model-rationale.md
  - ADR-023-relationship-inverse-and-weight.md
  - ADR-025-conformance-level-of-every-field.md
  - ADR-032-declared-metadata-of-a-relationship.md
---

# ADR-027: Validity of a Relationship, in its `metadata`

## Status

Accepted

## Context

### Background and Problem Statement

A concept can say when it holds (`temporal.validFrom`, `temporal.validUntil`). A
relationship cannot. Two concepts may hold throughout while the relationship
between them does not: a person worked on a project until March, and a service
used a library before it was replaced.

An author can delete the relationship when it ends, and then no tool can answer
what held before. Or the author leaves it, and every tool reports it as
current.

### Current Limitations

1. **No defined place for a relationship's window.**
2. **`metadata` is open**, so tools may each pick names of their own.

## Decision Drivers

### Primary Decision Drivers

1. **Answer "what held on that day" for relationships too.**
2. **No change to the closed relationship object.** Its fields are fixed, and
   `metadata` is where a relationship says more.

### Secondary Decision Drivers

1. **One meaning.** The names mean what they mean in `temporal`.

## Considered Options

### Option 1: Leave it to custom properties

**Description**: A bundle declares `properties` for a custom type (§8.1).

**Advantages**:

- Possible today for custom types.

**Disadvantages**:

- Core types cannot have it.
- Each bundle picks its own names, so no general tool can use them.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: High.

### Option 2: A `temporal` object on the relationship

**Description**: Add the whole temporal model to the relationship object.

**Advantages**:

- As rich as a concept's.

**Disadvantages**:

- The closed object changes, so older validators refuse the concept.
- Decay and reinforcement of a relationship have no known use.

**Risk Assessment**:

- **Technical Risk**: Medium.
- **Schedule Risk**: Medium.
- **Ecosystem Risk**: High.

### Option 3: Two reserved keys in `metadata` (chosen)

**Description**: `validFrom` and `validUntil` without a prefix have a defined
meaning. Each takes the values that the concept's key of the same name takes.
The window is about the relationship alone.

**Advantages**:

- Every existing validator accepts them.
- Works for core and custom types.
- One value form for a concept and for a relationship.

**Disadvantages**:

- The schema can only check them in an object that stays open.
- `metadata` is open today, so a relationship may already hold either key in
  another form, such as a bare date. It is valid today and fails the new
  schema.
- In JSON-LD, `metadata` is a JSON literal, so the keys are not expanded to
  terms.
- A relationship to a concept that has ended still holds unless it has a
  window of its own.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low.

### Option 4: As Option 3, and a relationship holds only while both concepts hold

**Description**: The window of a relationship is also cut by the windows of its
two concepts: when either concept has ended, the relationship does not hold.

**Advantages**:

- An author ends a concept once, and its relationships end with it.

**Disadvantages**:

- It removes the relationships whose target is expected to have ended. When B
  `supersedes` A and A gets a `validUntil`, the relationship from B to A would
  stop holding, and a consumer could no longer say what B replaced. The same
  goes for `derived-from`.
- Exempting some types needs a list of them in the specification, and a rule
  for custom types.

**Risk Assessment**:

- **Technical Risk**: Medium.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Medium. History is lost in tools that apply the rule.

Not chosen.

### Option 5: As Option 3, with dates and with times that have no zone

**Description**: A key may also be a bare date, which means its start, or a
date-time without a zone, read as Coordinated Universal Time.

**Advantages**:

- Shorter to write.

**Disadvantages**:

- A concept's `validFrom` and `validUntil` accept neither: the schema requires
  `format: date-time`. The same value would be valid on a relationship and
  refused on the concept beside it.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Medium. Two value forms for one name.

Not chosen. If dates are wanted, they belong in a decision that changes §9.1
and the concept schema as well.

### Option 6: Add a context term so that the keys expand in JSON-LD

**Description**: As Option 3, and `schema/context.jsonld` changes so that
`validFrom` and `validUntil` inside a relationship's `metadata` expand to
`mif:validFrom` and `mif:validUntil`.

**Advantages**:

- A JSON-LD consumer can query the window as a term.

**Disadvantages**:

- `metadata` is typed `@json` as a whole. Making two of its keys terms means
  that it stops being a JSON literal, which changes how every other key in it
  is read, the prefixed properties of custom types included (§8.3).

**Risk Assessment**:

- **Technical Risk**: Medium.
- **Schedule Risk**: Medium.
- **Ecosystem Risk**: Medium. Existing projections expand differently.

Not chosen.

### Option 7: As Option 3, with the value form checked by a validator's report only

**Description**: The two keys have the same meaning and the same value form.
The schema does not constrain them. `scripts/okf_validate.py` reports a value
in another form, and a consumer treats such a key as absent.

**Advantages**:

- Nothing that is valid today fails the schema, so the change is an addition
  and nothing else.

**Disadvantages**:

- The schema accepts on a relationship a value that it refuses on the concept
  beside it, which is the defect of Option 5 in a weaker form.
- A consumer needs a rule for a value that it cannot read.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low to medium. Tools that validate by the schema alone
  do not see a wrong value.

Not chosen. It is the way to have the two keys in a minor version with no
break at all, should the owner of the specification decide that the check of
Option 3 needs a major version (Neutral 1).

## Decision

The keys `validFrom` and `validUntil` in a relationship's `metadata` are
reserved. Each takes the values that a concept's `temporal.validFrom` and
`temporal.validUntil` take: a date-time with a zone, as the schema's
`format: date-time` requires, or null.

- The relationship holds from `validFrom`, inclusive, until `validUntil`,
  exclusive. An absent or null key is no limit on that side.
- Where both keys are set, `validUntil` SHOULD be later than `validFrom`. A
  window that does not end after it begins holds at no time, by the rule
  above. A validator SHOULD report it.
- §9.1 calls a concept's `validUntil` the time "when fact expires" and does not
  say whether that instant is still inside the window. This decision reads it
  as outside, and proposes the same sentence for §9.1, so that a concept and a
  relationship cannot differ.
- The window is about the relationship alone. It does not change when either
  concept holds, and the windows of the two concepts do not change when the
  relationship holds. A relationship to a concept that has ended still holds,
  so `supersedes` and `derived-from` keep pointing at what was replaced or
  used.
- The two keys are part of `metadata` and are carried with it. ADR-025, which
  is proposed, places a relationship's `metadata` at Level 2.
- A consumer that answers for a point in time SHOULD leave out relationships
  whose own window does not include that time. Whether it also leaves out
  concepts that do not hold then is a separate question, which §9 answers for
  each concept. A consumer that ignores the keys behaves as it does today.
- A custom type SHOULD NOT declare a property named `validFrom` or
  `validUntil`. Such a property is carried as `<namespace>:validFrom`
  (§8.3), which would give the relationship a second window. A validator
  SHOULD report the declaration. A consumer takes the window from the two keys
  without a prefix only; a prefixed key of either name has no meaning under
  this decision.
- This decision adds no MUST.

### In Markdown

```yaml
relationships:
  - type: uses
    target: /semantic/old-library.md
    metadata:
      validFrom: 2026-02-01T00:00:00Z
      validUntil: 2026-06-01T00:00:00Z
```

The mirrored line in the body does not change. The frontmatter is
authoritative (§5.3).

### In JSON-LD

```json
"relationships": [
  {
    "type": "uses",
    "target": "/semantic/old-library.md",
    "metadata": {
      "validFrom": "2026-02-01T00:00:00Z",
      "validUntil": "2026-06-01T00:00:00Z"
    }
  }
]
```

The projection carries the two keys unchanged. `schema/context.jsonld` types a
relationship's `metadata` as `@json`, so everything under it is one JSON
literal: the keys are not expanded, and the terms `validFrom` and `validUntil`
that the context has for a concept's `temporal` do not apply to them. A
JSON-LD consumer reads the window from the literal, as it reads any other
`metadata` key. A query for `mif:validFrom` on a relationship finds nothing.
No context term is added (see Option 6).

### Decided by the owner on 2026-12-18

Review of this record raised these questions. The owner of the specification
answered each on 2026-12-18, and accepted the record on 2026-12-30 for MIF 1.9.0.

1. The window and the two concepts: a relationship's window is its own. `supersedes` goes on pointing at a concept that has ended.
2. How the two keys are checked: the schema checks their form. A concept with another form there, such as a bare date, becomes invalid and is corrected.
3. Version: the next minor version, with the change named under "Changed" in the changelog. Not held for a major version. Version 1.6.0 was released without it, so this now means a minor version after the record is accepted.

### Decided by the owner on 2026-12-30

`validFrom` and `validUntil` are always allowed in a relationship's `metadata`. That also holds where
an ontology lists the keys that the relationship takes (ADR-032) and does not name them, with an empty list,
and in strict mode. This settles what ADR-032 left open.

## Consequences

### Positive

1. Past relationships can be kept and told from current ones.
2. A validator that uses a released schema accepts a concept that has them,
   since `metadata` is open there.

### Negative

1. A tool that does not know the keys still reports an ended relationship as
   current.
2. A consumer of the expanded JSON-LD does not find the window as a term. It
   has to read the `metadata` literal.
3. `metadata` is open today, so a bundle may already hold a `validFrom` or
   `validUntil` there in another form, such as a bare date. Once the schema
   checks the two keys, such a concept fails validation against the new
   schema, with no change on its side. No example in this repository has
   either key in a relationship's `metadata`. Bundles outside it were not
   checked.

### Neutral

1. The decision adds no MUST. It adds two optional keys and one clarifying
   sentence, and a relationship that has neither key stays valid. On that
   basis it is proposed for a minor version of the specification, with a
   schema mirror of its own (ADR-016). Released mirrors are not edited. The
   change is not only an addition: the schema begins to check two keys that
   it leaves open today, and a concept that holds one in another form stops
   being valid (Negative 3). `CONTRIBUTING.md` ("Backward Compatibility") asks a major
   version for a breaking change. The owner of the specification decided on 2026-12-18 that it goes into a
   minor version, after the record is accepted, named under "Changed" in the changelog. Option 7, which keeps the keys without the
   check, is not taken.

## Decision Outcome

Implemented for MIF 1.9.0. What an ontology states for the two keys in its list changes nothing, so
that it cannot refuse them by giving them another form. The change touches:

- `schema/mif.schema.json`: `$defs.Relationship.properties.metadata.properties`,
  with the two keys as `$defs.TemporalMetadata` has them (a string of
  `format: date-time`, or null). `metadata` stays open
- `SPECIFICATION.md` §8.5, and one sentence in §9.1 on the end of a window
- `scripts/okf_validate.py`: a report for a window that does not end after it
  begins, and a report for a custom type that declares a property of either
  name
- `SPECIFICATION.md` Appendix E, which names a validity window as a reason to make a
  statement a concept of its own
- `docs/SCHEMA-REFERENCE.md`: the table under "Relationships", which describes
  `metadata` as additional properties only
- `CHANGELOG.md`: an entry under "Added", and one under "Changed" for the two
  keys that the schema begins to check
- `SPECIFICATION.md` §4.3 and §10.8.8, `scripts/_ontology_check.py`, and the cases `metadata-window*` in
  `test/ontology-check/`: the two keys are always allowed
- `schema/context.jsonld`: no change

## Related Decisions

- [ADR-008: Decay Model Rationale (Configurable Temporal Freshness)](ADR-008-decay-model-rationale.md)
- [ADR-023: `inverse` and `weight` on Relationship Definitions](ADR-023-relationship-inverse-and-weight.md)
- [ADR-025: A Conformance Level for Every Concept Field](ADR-025-conformance-level-of-every-field.md): the level at which a relationship's `metadata` is carried.
- [ADR-032: An Ontology Declares the Metadata That a Relationship Takes](ADR-032-declared-metadata-of-a-relationship.md): the list of keys that does not limit these two.

## Links

- `SPECIFICATION.md`, at the sections named above.

## More Information

- **Date:** 2026-12-17
- **Related ADRs:** ADR-008, ADR-023, ADR-025.

## Audit

### 2026-12-18

**Audited revision:** `106f55c37c25aaf5da41ca7cc5b2619a6c903b3b`

**Status:** Pending

**Findings:**

| Finding | Files | Reference | Assessment |
|---------|-------|-----------|------------|
| The relationship object is closed; `metadata` is open | `schema/mif.schema.json` | `$defs.Relationship`, `additionalProperties` | confirmed |
| A concept's window has the same two names | `schema/mif.schema.json` | `$defs.TemporalMetadata.properties` | confirmed |
| A concept's two keys are a string of `format: date-time`, or null | `schema/mif.schema.json` | `$defs.TemporalMetadata.properties.validFrom`, `.validUntil` | confirmed |
| The specification does not say whether the end of a concept's window is included | `SPECIFICATION.md` | §9.1, the row `validUntil` | confirmed |
| Both terms are in the context for a concept, and a relationship's `metadata` is a JSON literal | `schema/context.jsonld` | `validFrom`, `validUntil`; `relationships`, the scoped term `metadata` with `"@type": "@json"` | confirmed |
| Properties of a custom type are carried with its prefix | `schema/relationship-types-config.schema.json` | `$defs.RelationshipTypeDeclaration.properties.properties.description` | confirmed |
| The validator builds the key of a declared property as `<namespace>:<name>` | `scripts/okf_validate.py` | `_relationship_metadata_errors` | confirmed |
| The schema reference describes a relationship's `metadata` as "Additional properties" | `docs/SCHEMA-REFERENCE.md` | "Relationships", the field table | confirmed |
| Breaking changes require a major version | `CONTRIBUTING.md` | "Backward Compatibility" | confirmed |
| No example has `validFrom` or `validUntil` in a relationship's `metadata` | `examples/`, `profiles/ai-memory/examples/`, `docs/examples/memories/` | every `relationships[].metadata` | confirmed |

**Summary:** The findings describe the state before this decision.

**Action Required:** None.
