---
title: "Validity of a Relationship, in its `metadata`"
description: "A relationship may state when it holds, with validFrom and validUntil in its metadata. The two names get the meaning they have for a concept."
type: adr
category: architecture
tags:
  - relationships
  - temporal
status: proposed
created: 2026-12-17
updated: 2026-12-17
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
---

# ADR-027: Validity of a Relationship, in its `metadata`

## Status

Proposed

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
meaning.

**Advantages**:

- Every existing validator accepts them.
- Works for core and custom types.

**Disadvantages**:

- The schema can only check them in an object that stays open.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low.

## Decision

The keys `validFrom` and `validUntil` in a relationship's `metadata` are
reserved. Each is an ISO 8601 date-time, or a date, which means its start.

- The relationship holds from `validFrom`, inclusive, until `validUntil`,
  exclusive. An absent or null key is no limit on that side.
- A date-time without a zone is in Coordinated Universal Time.
- The window is about the relationship alone. It does not change when either
  concept holds, and a relationship does not hold while either concept does
  not.
- A consumer that answers for a point in time SHOULD leave out relationships
  that do not hold then. One that ignores the keys behaves as it does today.
- A custom type MUST NOT declare a property of either name without its prefix.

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

The context already has both terms, so no term is added.

## Consequences

### Positive

1. Past relationships can be kept and told from current ones.
2. No validator in use refuses a concept that has them.

### Negative

1. A tool that does not know the keys still reports an ended relationship as
   current.

### Neutral

1. The change is additive, so the specification's minor version rises, with a
   schema mirror of its own (ADR-016). Released mirrors are not edited.

## Decision Outcome

Not implemented. If accepted, the change touches:

- `schema/mif.schema.json`: `$defs.Relationship.properties.metadata.properties`,
  which stays open
- `SPECIFICATION.md` §8.5
- `scripts/okf_validate.py`: that the window ends after it begins

## Related Decisions

- [ADR-008: Decay Model Rationale (Configurable Temporal Freshness)](ADR-008-decay-model-rationale.md)
- [ADR-023: `inverse` and `weight` on Relationship Definitions](ADR-023-relationship-inverse-and-weight.md)

## Links

- `SPECIFICATION.md`, at the sections named above.

## More Information

- **Date:** 2026-12-17
- **Related ADRs:** ADR-008, ADR-023.

## Audit

### 2026-12-17

**Audited revision:** `106f55c37c25aaf5da41ca7cc5b2619a6c903b3b`

**Status:** Pending

**Findings:**

| Finding | Files | Reference | Assessment |
|---------|-------|-----------|------------|
| The relationship object is closed; `metadata` is open | `schema/mif.schema.json` | `$defs.Relationship`, `additionalProperties` | confirmed |
| A concept's window has the same two names | `schema/mif.schema.json` | `$defs.TemporalMetadata.properties` | confirmed |
| Both terms are in the context | `schema/context.jsonld` | `validFrom`, `validUntil` | confirmed |
| Properties of a custom type are carried with its prefix | `schema/relationship-types-config.schema.json` | `$defs.RelationshipTypeDeclaration.properties.properties.description` | confirmed |

**Summary:** The findings describe the state that the proposal would change.
None of the proposal is implemented.

**Action Required:** Accept or reject the proposal.
