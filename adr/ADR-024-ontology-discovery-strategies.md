---
title: "Discovery Strategies in an Ontology"
description: "An ontology may name routes through its relationships, as discovery.strategies. The field is in use in a published ontology, but no schema defines it and its JSON-LD projection drops it."
type: adr
category: architecture
tags:
  - ontology
  - discovery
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
  - ADR-020-confidence-tier-entity-type-classification.md
---

# ADR-024: Discovery Strategies in an Ontology

## Status

Proposed

## Context

### Background and Problem Statement

The `mif-docs` ontology tells an agent how to walk its documents: from a
decision, follow `realized-by` to what implements it. It says so under
`discovery.strategies`, as a list of named routes, each with a start type and
the relationships to follow.

No schema defines that field. `discovery` accepts unknown keys, so the ontology
validates whatever the field holds, a misspelled relationship included. The
JSON-LD projection of the same ontology drops the field: its `discovery` holds
`enabled` and `confidence_threshold`, and no strategy. A consumer of the
projection does not know that the routes exist.

### Current Limitations

1. **No defined shape**, so no validator checks a route.
2. **The projection loses it**, though the derived form should carry what the
   source says.
3. **`discovery` is described as entity discovery only**, which the published
   use goes beyond.

## Decision Drivers

### Primary Decision Drivers

1. **Define what is already in use**, as it is used.
2. **Lose nothing in projection.**

### Secondary Decision Drivers

1. **Keep it small.** A route is a hint for a reader of the graph and no query
   language.

## Considered Options

### Option 1: Leave it undefined

**Description**: The field stays an unknown key that `discovery` tolerates.

**Advantages**:

- No work.

**Disadvantages**:

- It is unchecked, and lost in projection.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Medium. Other ontologies copy a field with no meaning.

### Option 2: A query language

**Description**: Define patterns with branches, conditions, and repetition.

**Advantages**:

- Routes of any shape.

**Disadvantages**:

- Every consumer must implement a language.
- No ontology needs one.

**Risk Assessment**:

- **Technical Risk**: High.
- **Schedule Risk**: High.
- **Ecosystem Risk**: High.

### Option 3: The shape in use (chosen)

**Description**: Define a list of named routes: a start type, and the
relationship types to follow in order.

**Advantages**:

- The published ontology is valid as it is.
- Additive.

**Disadvantages**:

- A route cannot branch. Several routes can.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low.

## Decision

`discovery` MAY have `strategies`, an array of objects:

| Field | Required | Meaning |
| --- | --- | --- |
| `name` | Yes | Kebab-case, unique in the ontology |
| `description` | No | What the route finds, for a person or an agent |
| `start` | Yes | The entity type it starts from |
| `follow` | Yes | One or more relationship types, in the order to follow them. Each MAY be repeated before the next |

- Each entry of `follow` is followed from the concept that declares the
  relationship to its target. `{type: <type>, direction: incoming}` in place of
  the name follows it the other way.
- A validator SHOULD report a `start` or `follow` that neither the ontology nor
  one that it extends defines, nor is a core relationship type.
- `strategies` are hints. A consumer MAY ignore them, and `enabled` does not
  govern them, since it is about suggesting entity types.

### In Markdown

```yaml
discovery:
  strategies:
    - name: decision-lineage
      description: "From a decision to what implements it, and to what replaced it."
      start: decision-record
      follow:
        - realized-by
        - {type: supersedes, direction: incoming}
```

### In JSON-LD

```json
"discovery": {
  "strategies": [
    {
      "name": "decision-lineage",
      "start": "mif:entityType/decision-record",
      "follow": [
        "realized-by",
        { "type": "supersedes", "direction": "incoming" }
      ]
    }
  ]
}
```

The ontology context gains `strategies` (`mif:hasDiscoveryStrategy`, a list),
`start` (`mif:startType`), and `follow` (`mif:followsRelationship`, a list).

## Consequences

### Positive

1. Routes are checked, and reach consumers of the projection.
2. A tool can offer the questions that an ontology's author expects.

### Negative

1. The generator of the ontology projections must change with the schema, or the
   loss goes on.

### Neutral

1. The change is additive, so the specification's minor version rises, with a
   schema mirror of its own (ADR-016). Released mirrors are not edited.

## Decision Outcome

Not implemented. If accepted, the change touches:

- `schema/ontology/ontology.schema.json`:
  `properties.discovery.properties.strategies` and a `$defs.strategy`
- `schema/ontology/ontology.context.jsonld`: three terms
- `SPECIFICATION.md` §10.8.4
- The `ontologies` repository: its projection script

## Related Decisions

- [ADR-018: Ontology Corpus: Dedicated Repository, Flat Layout, and Versioned Serving](ADR-018-ontology-corpus-dedicated-repository-and-serving.md)
- [ADR-020: Confidence-Tiered Entity-Type Classification as a MIF Ontology Capability](ADR-020-confidence-tier-entity-type-classification.md)

## Links

- `SPECIFICATION.md`, at the sections named above.

## More Information

- **Date:** 2026-12-17
- **Related ADRs:** ADR-018, ADR-020.

## Audit

### 2026-12-17

**Audited revision:** `106f55c37c25aaf5da41ca7cc5b2619a6c903b3b`

**Status:** Pending

**Findings:**

| Finding | Files | Reference | Assessment |
|---------|-------|-----------|------------|
| `discovery` defines `enabled`, `confidence_threshold`, `content_patterns`, `file_patterns`, and `patterns`, and no `strategies` | `schema/ontology/ontology.schema.json` | `properties.discovery.properties` | confirmed |
| `discovery` does not refuse unknown keys | `schema/ontology/ontology.schema.json` | `properties.discovery`, which has no `additionalProperties` | confirmed |
| The context has no term for strategies | `schema/ontology/ontology.context.jsonld` | `@context` | confirmed |
| A published ontology uses the field | `ontologies` repository, `ontologies/mif-docs.ontology.yaml` at `301d240` | `discovery.strategies` | confirmed |
| Its projection does not hold it | `ontologies` repository, `ontologies/mif-docs.ontology.jsonld` at `301d240` | `discovery` | confirmed |

**Summary:** The findings describe the state that the proposal would change.
None of the proposal is implemented.

**Action Required:** Accept or reject the proposal.
