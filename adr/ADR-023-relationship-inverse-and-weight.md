---
title: "`inverse` and `weight` on Relationship Definitions"
description: "An ontology relationship definition and a bundle's relationship-type declaration may state the name of the inverse relationship and a default weight for following it. Both are optional."
type: adr
category: architecture
tags:
  - ontology
  - relationships
  - schema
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
  - ADR-018-ontology-corpus-dedicated-repository-and-serving.md
  - ADR-022-ontology-reference-version-latest.md
---

# ADR-023: `inverse` and `weight` on Relationship Definitions

## Status

Proposed

## Context

### Background and Problem Statement

A bundle's `.mif/config.yaml` can name the inverse of a relationship type
(`SPECIFICATION.md` §8.1). An ontology cannot: its relationship definitions
hold `description`, `from`, `to`, and `symmetric`. An ontology that defines
`realized-by` has no way to say that the same edge, read from the other end, is
`realizes`.

A tool that walks relationships in both directions needs that name to label
what it shows. It also needs to know which types are worth following. A
replacement (`supersedes`) says much about a concept; a general link
(`relates-to`) says little. Today each tool makes up its own numbers, so two
tools rank the same bundle differently.

### Current Limitations

1. **An ontology cannot name an inverse**, although the specification defines
   how an inverse maps to a token (§8.1.1).
2. **No place holds a type's default weight.** `strength` belongs to one
   relationship, not to its type.
3. **The two declaration forms differ.** What a bundle can say about a type, an
   ontology cannot.

## Decision Drivers

### Primary Decision Drivers

1. **One meaning for both declaration forms.** A type says the same things
   wherever it is declared.
2. **Backward compatibility.** Every definition that is valid today stays valid,
   with the same meaning.

### Secondary Decision Drivers

1. **No change to concepts.** Neither field is written into a concept.

## Considered Options

### Option 1: Leave both to each tool

**Description**: Change nothing. Tools keep tables of inverses and weights of
their own.

**Advantages**:

- No schema change.

**Disadvantages**:

- Two tools label and rank the same bundle differently.
- An ontology author cannot influence either.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Medium. Tables drift apart.

### Option 2: Say it in the bundle configuration only

**Description**: Add `weight` to the declaration in `.mif/config.yaml`, and
leave ontologies as they are.

**Advantages**:

- One schema changes.

**Disadvantages**:

- Every bundle repeats what its ontology knows.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Medium. Copies of the same declaration disagree in time.

### Option 3: Both fields, in both places (chosen)

**Description**: Add optional `inverse` and `weight` to the ontology
relationship definition, and optional `weight` to the bundle declaration.

**Advantages**:

- The ontology author says it once, and a bundle can still override it.
- Additive.

**Disadvantages**:

- A default weight is a judgment, and will not suit every use.

**Risk Assessment**:

- **Technical Risk**: Low. Two optional properties.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low. A tool that ignores them behaves as before.

## Decision

An ontology relationship definition MAY have:

| Field | Type | Meaning |
| --- | --- | --- |
| `inverse` | String | The type of the same relationship read from its target. Written as the definition's own key is written, kebab-case |
| `weight` | Number, 0 to 1 | How much following a relationship of this type is worth by default, against other types. Absent: no statement |

A declaration in a bundle's `.mif/config.yaml` keeps its `inverse` and MAY have
the same `weight`.

- `symmetric: true` and an `inverse` other than the type itself contradict each
  other. A validator SHOULD report it, and a consumer MUST follow `symmetric`.
- Where both declare a type, the bundle's declaration holds, field by field.
- `weight` is about the type and `strength` about one relationship. A consumer
  that uses both SHOULD multiply them. `weight` MUST NOT be read as confidence.
- A consumer MUST NOT write an inverse relationship into a concept. It is
  derived from the one that is authored.

### In Markdown

```yaml
# An ontology
relationships:
  realized-by:
    description: "A decision is realized by a downstream artifact"
    from: [decision-record]
    to: [design-spec]
    inverse: realizes
    weight: 0.9
```

```yaml
# .mif/config.yaml
relationship_types:
  - name: BreedsWith
    namespace: farm
    symmetric: true
    weight: 0.6
```

### In JSON-LD

```json
"relationships": {
  "realized-by": {
    "@id": "mif:relationship/realized-by",
    "@type": "mif:Relationship",
    "name": "realized-by",
    "inverse": "realizes",
    "weight": 0.9
  }
}
```

The ontology context gains `inverse` (`mif:inverseType`) and `weight`
(`mif:defaultWeight`, `xsd:decimal`).

## Consequences

### Positive

1. Tools label both ends of a relationship alike.
2. An ontology author can say which relationships matter.

### Negative

1. A weight that was chosen for one use may be wrong for another. It is a
   default, and a tool may override it.

### Neutral

1. The change is additive, so the specification's minor version rises, with a
   schema mirror of its own (ADR-016). Released mirrors are not edited.

## Decision Outcome

Not implemented. If accepted, the change touches:

- `schema/ontology/ontology.schema.json`: `$defs.relationship.properties`
- `schema/ontology/ontology.context.jsonld`: two terms
- `schema/relationship-types-config.schema.json`:
  `$defs.RelationshipTypeDeclaration.properties.weight`
- `SPECIFICATION.md` §8.1 and §10.8

## Related Decisions

- [ADR-018: Ontology Corpus: Dedicated Repository, Flat Layout, and Versioned Serving](ADR-018-ontology-corpus-dedicated-repository-and-serving.md)
- [ADR-022: `latest` as the Version of an Ontology Reference](ADR-022-ontology-reference-version-latest.md)

## Links

- `SPECIFICATION.md`, at the sections named above.

## More Information

- **Date:** 2026-12-17
- **Related ADRs:** ADR-018, ADR-022.

## Audit

### 2026-12-17

**Audited revision:** `106f55c37c25aaf5da41ca7cc5b2619a6c903b3b`

**Status:** Pending

**Findings:**

| Finding | Files | Reference | Assessment |
|---------|-------|-----------|------------|
| An ontology relationship definition has `description`, `from`, `to`, and `symmetric`, and no `inverse` or `weight` | `schema/ontology/ontology.schema.json` | `$defs.relationship.properties` | confirmed |
| A bundle declaration has `inverse` and no `weight`, and refuses unknown fields | `schema/relationship-types-config.schema.json` | `$defs.RelationshipTypeDeclaration` | confirmed |
| The mapping of an inverse to a token is specified | `SPECIFICATION.md` | §8.1.1, rule 3 | confirmed |
| A relationship's own `strength` is from 0 to 1 | `schema/mif.schema.json` | `$defs.Relationship.properties.strength` | confirmed |

**Summary:** The findings describe the state that the proposal would change.
None of the proposal is implemented.

**Action Required:** Accept or reject the proposal.
