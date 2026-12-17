---
title: "A Conformance Level for Every Concept Field"
description: "Six optional parts of a concept have no stated conformance level: ontology, entity, core provenance, document references, tags, and aliases. This decision gives each one."
type: adr
category: architecture
tags:
  - conformance
  - specification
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
  - ADR-006-entitydata-vs-entityreference.md
  - ADR-013-provenance-lightweight-core-optional-prov-layer.md
  - ADR-014-document-reference-not-embed.md
---

# ADR-025: A Conformance Level for Every Concept Field

## Status

Proposed

## Context

### Background and Problem Statement

The conformance levels (`SPECIFICATION.md` §13) tell an implementation what it
must support to call itself Level 1, 2, or 3. They name entity references,
relationship types, timestamps, citations, and more. Six parts of a concept are
named at no level: `ontology`, `entity`, the core of `provenance`, document
references, `tags`, and `aliases`.

A Level 2 tool may thus drop a concept's `ontology` and still be right, though
§4.1 calls the field RECOMMENDED. An author cannot tell which tools will keep
it.

### Current Limitations

1. **Six parts have no level.**
2. **Level 3 names the optional provenance layer** and no level names the core
   that it builds on.
3. **Tools guess**, and their guesses differ.

## Decision Drivers

### Primary Decision Drivers

1. **Every field has a level.**
2. **No conforming concept stops conforming.** Levels are about implementations.

### Secondary Decision Drivers

1. **Follow what §4.1 already says**: RECOMMENDED fields belong to Level 2.

## Considered Options

### Option 1: Leave it open

**Description**: Each tool states what it supports.

**Advantages**:

- No change.

**Disadvantages**:

- "Level 2" does not say what a tool keeps.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Medium.

### Option 2: Put all six at Level 3

**Description**: The highest level takes whatever has no place.

**Advantages**:

- No Level 2 tool has to change.

**Disadvantages**:

- Level 2 tools may drop `ontology`, which §4.1 recommends.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Medium.

### Option 3: Place each by what §4.1 says of it (chosen)

**Description**: Those that other Level 2 features need go to Level 2, and the
one that points outside the bundle to Level 3.

**Advantages**:

- Levels and field table agree.

**Disadvantages**:

- A tool that claims Level 2 and drops one of the five has to change or to claim
  less.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low to medium.

## Decision

| Part | Level | Why |
| --- | --- | --- |
| `tags` | 2 | Classification, as `namespace` is |
| `aliases` | 2 | Names that references resolve by |
| `ontology` | 2 | RECOMMENDED in §4.1; gives relationship and entity types their meaning |
| `entity` | 2 | What an entity reference, already at Level 2, points at |
| `provenance` core: `sourceType`, `trustLevel`, and the source | 2 | The optional layer at Level 3 builds on it |
| Document references | 3 | With citations, what points outside the bundle |

To support a field at a level means to read it, to keep it unchanged through a
conversion, and to write it. It does not mean to act on it.

An implementation at a lower level MUST keep, or report, a field that it does
not support. It MUST NOT drop one silently. The fields stay optional in a
concept, and no level requires an author to write them.

### In Markdown

```yaml
# Level 2: a tool that claims it keeps all of these
tags: [seeds, policy]
aliases: ["Purity Rule"]
ontology: {id: mif-docs, version: latest}
entity: {name: Seed Purity Standard, entity_type: policy}
provenance: {sourceType: user_explicit, trustLevel: verified}
```

### In JSON-LD

```json
{
  "tags": ["seeds", "policy"],
  "aliases": ["Purity Rule"],
  "ontology": { "@type": "OntologyReference", "id": "mif-docs", "version": "latest" },
  "entity": { "name": "Seed Purity Standard", "entity_type": "policy" },
  "provenance": { "@type": "Provenance", "sourceType": "user_explicit", "trustLevel": "verified" }
}
```

Neither form changes. The decision is about what an implementation does with
them.

## Consequences

### Positive

1. "Level 2" says what a tool keeps.
2. A dropped field is a defect that can be reported.

### Negative

1. Some implementations may have to lower the level they claim.

### Neutral

1. The change is additive, so the specification's minor version rises, with a
   schema mirror of its own (ADR-016). Released mirrors are not edited.

## Decision Outcome

Not implemented. If accepted, the change touches:

- `SPECIFICATION.md` §13.2 and §13.3, with a column for the level in the table
  of §4.1
- The specification pages that are generated from it

## Related Decisions

- [ADR-006: EntityData vs EntityReference](ADR-006-entitydata-vs-entityreference.md)
- [ADR-013: Provenance: Lightweight Core + Optional W3C-PROV Layer](ADR-013-provenance-lightweight-core-optional-prov-layer.md)
- [ADR-014: Source Documents Travel by Reference, Not by Embedded Vendor Schema](ADR-014-document-reference-not-embed.md)

## Links

- `SPECIFICATION.md`, at the sections named above.

## More Information

- **Date:** 2026-12-17
- **Related ADRs:** ADR-006, ADR-013, ADR-014.

## Audit

### 2026-12-17

**Audited revision:** `106f55c37c25aaf5da41ca7cc5b2619a6c903b3b`

**Status:** Pending

**Findings:**

| Finding | Files | Reference | Assessment |
|---------|-------|-----------|------------|
| Levels 1 to 3 name none of the six | `SPECIFICATION.md` | §13.1, §13.2, §13.3 | confirmed |
| `ontology` is RECOMMENDED; `tags` and `provenance` are OPTIONAL with no level, while `citations` and `summary` state theirs | `SPECIFICATION.md` | §4.1, the property table | confirmed |
| Level 3 names the optional PROV-aligned layer | `SPECIFICATION.md` | §13.3 | confirmed |
| The core and the layer are described as separate | `SPECIFICATION.md` | §12 | confirmed |

**Summary:** The findings describe the state that the proposal would change.
None of the proposal is implemented.

**Action Required:** Accept or reject the proposal.
