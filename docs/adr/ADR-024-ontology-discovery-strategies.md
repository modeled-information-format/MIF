---
title: "Discovery Strategies in an Ontology"
description: "An ontology may name routes through its relationships, as discovery.strategies, and describe them, as discovery.description. Both fields are in use in a published ontology, but no schema defines them and its JSON-LD projection drops them. Also: an absent or empty from or to of a relationship definition sets no restriction."
type: adr
category: architecture
tags:
  - ontology
  - discovery
  - schema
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
  - ADR-018-ontology-corpus-dedicated-repository-and-serving.md
  - ADR-020-confidence-tier-entity-type-classification.md
  - ADR-023-relationship-inverse-and-weight.md
  - ADR-030-definitions-of-one-name-in-an-extends-chain.md
---

# ADR-024: Discovery Strategies in an Ontology

## Status

Accepted

## Context

### Background and Problem Statement

The `mif-docs` ontology tells an agent how to walk its documents: from a
decision, follow `realized-by` to what implements it. It says so under
`discovery.strategies`, as a list of named routes, each with a start type and
the relationships to follow. Beside the list it has `discovery.description`,
one sentence on what the routes are for.

No schema defines either field. `discovery` accepts unknown keys, so the
ontology validates whatever the fields hold, a misspelled relationship
included. The JSON-LD projection of the same ontology drops both: its
`discovery` holds `enabled` and `confidence_threshold`, and nothing else. A
consumer of the projection does not know that the routes exist.

The four published routes show what `follow` means in use:

| Route | `follow` | What its description says |
| --- | --- | --- |
| `decision-lineage` | `realized-by`, `supersedes` | From the decision, `realized-by` to what implements it, and `supersedes` to its replacements. Both are followed from the start, and a replacement is the concept that declares `supersedes`, so that one is followed from its target |
| `spec-chain` | `realized-by`, `depends-on` | `realized-by` to a feature specification, then `depends-on` from there. The second is followed from a concept that the first one reached |
| `kiro-traceability` | `realized-by`, `derived-from` | `realized-by` twice in a row, and `derived-from` in reverse |
| `ops-coordination` | `relates-to` | One step |

An ordered chain, each type followed from the concept that declares the
relationship, fits `spec-chain` and `ops-coordination` and not the other two.
Steps from the start only fit `decision-lineage` and `ops-coordination` and not
the other two. What fits all four is a set: the relationship types that a walk
from the start may cross, at any concept it reaches, from either end.

This is about what `follow` means. Whether the relationship definitions of the
ontology allow each step that a description names, by their `from` and `to`,
is another question. Only the `discovery` block of the ontology was read for
this record, so it is not answered here (see the Decision Outcome).

### Current Limitations

1. **No defined shape**, so no validator checks a route.
2. **No defined meaning for `follow`**: whether its order counts, whether a
   type may repeat, and from which end a relationship is followed.
3. **The projection loses both fields**, though the derived form should carry
   what the source says.
4. **`discovery` is described as entity discovery only**, which the published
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

### Option 3: An ordered chain

**Description**: Define a list of named routes: a start type, and the
relationship types to follow one after the other, each from the concept
that declares the relationship to its target.

**Advantages**:

- The simplest thing to implement.

**Disadvantages**:

- Two of the four published routes would not do what their descriptions say:
  `decision-lineage` and `kiro-traceability`. `decision-lineage` would follow
  `supersedes` from the concept that `realized-by` reached and not from the
  decision, and its description needs `supersedes` followed from its target.
  `kiro-traceability` needs `realized-by` twice in a row and `derived-from`
  followed from its target. `spec-chain` and `ops-coordination` work as a
  chain as they are written. The published ontology would have to be
  rewritten for the other two, and a chain cannot say what
  `decision-lineage` means at all: two types from the same start.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Medium. The published ontology changes first.
- **Ecosystem Risk**: Medium. A consumer of today's routes gets other results.

Not chosen.

### Option 4: The set in use (chosen)

**Description**: Define a list of named routes: a start type, and the set of
relationship types that a walk from the start may cross. A plain name is
crossed from either end. An entry may state one direction.

**Advantages**:

- The `discovery` block of the published ontology is valid as it is, and the
  set admits every step that its four descriptions name.
- Additive for an ontology that has neither key, or has them in this shape.

**Disadvantages**:

- A plain name is broad: it also admits the direction that an author did not
  have in mind. The entry with a direction narrows it.
- A route does not say how far to walk. The consumer decides.
- An ontology that holds either key in another shape, which is valid today,
  fails the new schema.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low.

### Option 5: Name a declared inverse to follow a relationship from its target

**Description**: As Option 4, but with no direction on an entry. To follow
`realized-by` from its target, a route names the inverse that ADR-023 lets the
ontology declare: `follow: [realizes]`.

**Advantages**:

- A route reads as prose does.

**Disadvantages**:

- An inverse is a name and no type that a concept carries (ADR-023), so
  `follow` would mix types with names.
- A type with no declared inverse could not be followed from its target.
- It rests on ADR-023, which was proposed at that time.

**Risk Assessment**:

- **Technical Risk**: Medium. Two spellings for one step.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Medium.

Not chosen. `follow` names relationship types only.

### Option 6: Read an empty `from` or `to` as absent

Added on 2026-12-27, and chosen by the owner on 2026-12-29. It is about one point of Option 4
and goes with any of the others.

**Description**: The schema goes on accepting an empty list. The specification says that an
empty `from` or `to` allows any entity type, as an absent one does.

**Advantages**:

- `mif-base` stays valid as it is published, and so do its earlier releases. Four of its
  relationships have empty lists, and its own comment says that an empty list "admits any
  entity type".
- Within one ontology, the YAML form and the projection say the same, because an empty set in
  the projection sets no restriction either. The conflict that led to the refusal exists only if an empty
  list is read as "no type".
- One sentence in §10.8, and no change of the schema for this point.

**Disadvantages**:

- Two ways to write one thing.
- An author who means "no type" gets no error.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low.

Chosen, together with Option 4.

## Decision

`discovery` MAY have:

| Field | Type | Meaning |
| --- | --- | --- |
| `description` | String | What the strategies are for, for a person or an agent |
| `strategies` | Array of objects | The routes |

Each strategy has:

| Field | Required | Meaning |
| --- | --- | --- |
| `name` | Yes | Kebab-case, unique in the ontology |
| `description` | No | What the route finds, for a person or an agent |
| `start` | Yes | The entity type it starts from |
| `follow` | Yes | One or more entries. Together they are the set of relationship types that the walk may cross |

An entry of `follow` is a relationship type, or an object with a type and a
direction:

| Entry | Meaning |
| --- | --- |
| `<type>` | Cross relationships of this type from either end. The same as `direction: either` |
| `{type: <type>, direction: outgoing}` | Cross only from the concept that declares the relationship to its target |
| `{type: <type>, direction: incoming}` | Cross only from the target to the concept that declares the relationship |
| `{type: <type>, direction: either}` | Cross from either end |

- A walk starts at a concept of the `start` type. From each concept that it
  reaches, the start included, it may cross any relationship whose type and
  direction an entry admits. A type may thus be crossed more than once in a
  row.
- The order of the entries has no meaning. A type appears in one entry only.
- A route sets no depth. A consumer chooses how far to walk and SHOULD NOT
  visit a concept twice.
- `follow` names relationship types: those that the ontology, or one that it
  extends, defines, and the core types (§8.2). It does not name an inverse
  (ADR-023). `direction: incoming` is how a route follows a relationship from
  its target.
- A validator SHOULD report a `start` that neither the ontology nor one that
  it extends defines as an entity type, and a `follow` type that is neither
  defined so nor a core type. Where the type that it reports is a declared
  inverse, it SHOULD name the type to use with `direction: incoming`.
- A `from` or a `to` that is absent sets no restriction: any entity type is
  allowed at that end. An empty one allows any entity type too (Option 6), and
  the specification says so in §10.8.8. In a chain the two differ: an empty list
  replaces an inherited one (ADR-030). The JSON of the projection keeps the empty
  list. RDF has no statement for it, so there it looks absent.
- A route admits types and directions. It does not change what a relationship
  definition allows as `from` and `to`. A step in a route's description that
  no definition allows finds no relationship in a valid bundle, and is for the
  ontology to correct.
- `strategies` are hints. A consumer MAY ignore them, and `enabled` does not
  govern them, since it is about suggesting entity types.
- This decision adds no MUST.

### In Markdown

```yaml
discovery:
  description: "Traversal rules for knowledge discovery across documentation."
  strategies:
    - name: decision-lineage
      description: "From a decision to what implements it, and to what replaced it."
      start: decision-record
      follow:
        - {type: realized-by, direction: outgoing}
        - {type: supersedes, direction: incoming}
```

Both entries are crossed from the decision record. The published route writes
the same two types as plain names, `follow: [realized-by, supersedes]`, which
is valid under this decision and admits both directions of each.

### In JSON-LD

```json
"discovery": {
  "description": "Traversal rules for knowledge discovery across documentation.",
  "strategies": [
    {
      "name": "decision-lineage",
      "description": "From a decision to what implements it, and to what replaced it.",
      "start": "mif:entityType/decision-record",
      "follow": [
        { "type": "mif:relationship/realized-by", "direction": "outgoing" },
        { "type": "mif:relationship/supersedes", "direction": "incoming" }
      ]
    }
  ]
}
```

The projection writes every entry of `follow` as an object, with the direction
stated, so that a plain name in the source becomes `"direction": "either"`. It
writes the type as `mif:relationship/<type>`, the form that the projection
already gives a relationship definition, and `start` as
`mif:entityType/<type>`, the form it gives an entity type.

The ontology context gains five terms: `strategies`
(`mif:hasDiscoveryStrategy`, a list), `start` (`mif:startType`, an identifier),
`follow` (`mif:followsRelationship`, a set), and, inside `follow`, `type`
(`mif:followedType`, an identifier) and `direction` (`mif:followDirection`).
`name` and `description` are in the context already.

The concept context gives a core type another identifier, `mif:Supersedes`
for `supersedes`. This decision does not reconcile the two forms.

### Decided by the owner on 2026-12-18

Review of this record raised these questions. The owner of the specification
answered each on 2026-12-18, and accepted the record on 2026-12-30 for MIF 1.9.0.

1. A plain name in `follow`: the type may be crossed from either end. An entry with a direction narrows it.
2. **Replaced on 2026-12-29 by Option 6: an empty list sets no restriction.** The answer of 2026-12-18 was: An empty `from` or `to`: not allowed. The schema refuses it, and an absent one sets no restriction. The owner first chose that an empty list allows no type, and changed that on the same day when review showed that the projection cannot carry it. `mif-base` drops its empty lists for `relates-to`, `supersedes`, and `derived-from`.
3. `kiro-traceability`: `design-spec` is added to the `from` of `realized-by` in the `mif-docs` ontology. The description of the route stays.
4. Version: the next minor version, with the change named under "Changed" in the changelog. Not held for a major version. Version 1.6.0 was released without it, so this now means a minor version after the record is accepted.

## Consequences

### Positive

1. Routes are checked, and reach consumers of the projection.
2. A tool can offer the questions that an ontology's author expects.

### Negative

1. The generator of the ontology projections must change with the schema, or the
   loss goes on.
2. A plain name in `follow` admits both directions. A consumer that walks a
   published route may reach concepts that the route's description does not
   mention, until the ontology states the directions.
3. `discovery` accepts unknown keys today, so an ontology may hold
   `strategies` or `description` there in another shape and be valid. Once the
   schema defines the two keys, such an ontology fails validation. `mif-docs`
   at `301d240`, the use that this decision was read from, has the shape of
   this decision. No other ontology was checked for either key.

### Neutral

1. The decision adds no MUST, and an ontology that has neither key, or has
   them in the shape in use, stays valid. On that basis it is proposed for a
   minor version of the specification, with a schema mirror of its own
   (ADR-016). Released mirrors are not edited. The change is not only an
   addition: the schema begins to check two keys that it leaves open today
   (Negative 3). `CONTRIBUTING.md` ("Backward Compatibility") asks a major version for a
   breaking change. The owner of the specification decided on 2026-12-18 that it goes into a
   minor version, after the record is accepted, named under "Changed" in the changelog.

## Decision Outcome

Implemented for MIF 1.9.0. What the last point says about the `ontologies` repository is done there:
`design-spec` is not yet in the `from` of `realized-by`. The change touches:

- `schema/ontology/ontology.schema.json`:
  `properties.discovery.properties.description`,
  `properties.discovery.properties.strategies`, and a `$defs.strategy`.
  `discovery` stays open to unknown keys
- `schema/ontology/ontology.context.jsonld`: five terms
- `SPECIFICATION.md` §10.8.4
- `scripts/yaml2jsonld.py`: the `discovery` part of `yaml_to_jsonld`, which
  copies `enabled`, `confidence_threshold`, and `patterns` only
- `scripts/validate-ontologies.py`: the reports for `start` and for a `follow`
  type
- `docs/SCHEMA-REFERENCE.md`: the "Ontology Schema" part, which describes
  `discovery` by "Discovery Pattern" only
- `VERSION.json`: `schemas.ontology`, and the list under "Schema Evolution" in
  `schema/ontology/README.md`, which asks for both on a change of the ontology
  schema
- `CHANGELOG.md`: an entry under "Added", and one under "Changed" for the two
  keys that the schema begins to check
- The `ontologies` repository: its projections, generated again. The
  `discovery` block of `mif-docs` is valid under this decision as it is
  written, and MAY state directions. One step that its descriptions name is
  not allowed by its own definitions: `kiro-traceability` follows `realized-by`
  from a `design-spec` to a `task-plan`, and the `from` of `realized-by` does
  not list `design-spec`. `design-spec` is added to that `from`. The other
  steps of `realized-by` and `depends-on` are allowed. The steps of
  `supersedes`, `derived-from`, and `relates-to` rest on `mif-base`, which
  `mif-docs` extends and which defines the three with an empty `from` and an
  empty `to`, so without a restriction

### What later records changed

Written before 1.7.0, this record does not fit the current specification in these places. The
specification holds:

- The JSON-LD above shows `mif:relationship/<type>`. Since ADR-034, a type has the address of the
  ontology that defines it, and a core type its MIF address, such as `mif:Supersedes`. So the
  two forms of the last paragraph on JSON-LD are one now. A type that nothing defines gets
  `https://mif-spec.dev/ns/undefined/<type>`, as an undefined attribute does.
- §10.8.7 now says what an ontology inherits of `discovery`, and this record does not. Strategies
  follow the rule for discovery patterns there: they are inherited, and a child's strategy replaces the
  inherited one of the same name. `description` is not inherited, as `enabled` is not. This is
  derived from §10.8.7. The owner did not decide it separately.
- All reports are warnings, also in strict mode, so that they make nothing invalid. A repeated name
  and a repeated type are reported too, because JSON Schema cannot check them.
- An object in `follow` has no other keys than `type` and `direction`, so that a misspelled
  `direction` is found.

## Related Decisions

- [ADR-018: Ontology Corpus: Dedicated Repository, Flat Layout, and Versioned Serving](ADR-018-ontology-corpus-dedicated-repository-and-serving.md)
- [ADR-020: Confidence-Tiered Entity-Type Classification as a MIF Ontology Capability](ADR-020-confidence-tier-entity-type-classification.md)
- [ADR-023: `inverse` and `weight` on Relationship Definitions](ADR-023-relationship-inverse-and-weight.md): an inverse is a name, and `follow` does not use it.
- [ADR-030: Which Definition Holds When a Chain Defines a Name Again](ADR-030-definitions-of-one-name-in-an-extends-chain.md): what an empty `from` or `to` means, alone and in a chain.

## Links

- `SPECIFICATION.md`, at the sections named above.

## More Information

- **Date:** 2026-12-17
- **Related ADRs:** ADR-018, ADR-020, ADR-023, ADR-030.

## Audit

### 2026-12-18

**Audited revision:** `106f55c37c25aaf5da41ca7cc5b2619a6c903b3b`

**Status:** Pending

**Findings:**

| Finding | Files | Reference | Assessment |
|---------|-------|-----------|------------|
| `discovery` defines `enabled`, `confidence_threshold`, `content_patterns`, `file_patterns`, and `patterns`, and no `strategies` or `description` | `schema/ontology/ontology.schema.json` | `properties.discovery.properties` | confirmed |
| `discovery` does not refuse unknown keys | `schema/ontology/ontology.schema.json` | `properties.discovery`, which has no `additionalProperties` | confirmed |
| The context has no term for strategies, and has `name` and `description` | `schema/ontology/ontology.context.jsonld` | `@context` | confirmed |
| A published ontology uses both fields | `ontologies` repository, `ontologies/mif-docs.ontology.yaml` at `301d240` | `discovery.description`, `discovery.strategies` | confirmed |
| Its four routes write `follow` as plain names, and their descriptions follow two types from the start, one type from a reached concept, one type twice, and two types from the target | `ontologies` repository, `ontologies/mif-docs.ontology.yaml` at `301d240` | `discovery.strategies`: `decision-lineage`, `spec-chain`, `kiro-traceability`, `ops-coordination` | confirmed |
| Read as a chain of types, each followed from the concept that declares the relationship, `spec-chain` and `ops-coordination` do what their descriptions say; `decision-lineage` and `kiro-traceability` do not | `ontologies` repository, `ontologies/mif-docs.ontology.yaml` at `301d240` | `discovery.strategies`, each `follow` against its `description` | confirmed |
| The ontology itself defines two relationship types, `realized-by` and `depends-on`. Their `from` and `to` allow every step of those two types that the four descriptions name but one: `realized-by` from a `design-spec`, the second step of `kiro-traceability` | `ontologies` repository, `ontologies/mif-docs.ontology.yaml` at `301d240` | `relationships`, the `from` and `to` of each definition | confirmed |
| The ontology extends `mif-base`, which defines `supersedes`, `derived-from`, and `relates-to` with an empty `from` and an empty `to` | `ontologies` repository, `ontologies/mif-docs.ontology.yaml` and `ontologies/mif-base.ontology.yaml` at `301d240` | `ontology.extends`; `relationships` | confirmed |
| The schema requires neither `from` nor `to` of a relationship definition, so a definition without them is valid today | `schema/ontology/ontology.schema.json` | `$defs.relationship`, which has no `required` | confirmed |
| The ontology context maps `from` to `rdfs:domain` and `to` to `rdfs:range`, each as a set | `schema/ontology/ontology.context.jsonld` | the terms `from` and `to` | confirmed |
| Of 30 published ontologies, only `mif-base` has an empty `from` or `to`, in three definitions | `ontologies` repository, `ontologies/*.ontology.yaml` at `ae6865c` | `relationships` of each file | confirmed |
| No text says what an empty `from` or `to` means | `SPECIFICATION.md`; `schema/ontology/ontology.schema.json` | §7.3.1 and §10.8; `$defs.relationship` | confirmed: none found |
| Its projection holds `enabled` and `confidence_threshold` only | `ontologies` repository, `ontologies/mif-docs.ontology.jsonld` at `301d240` | `discovery` | confirmed |
| The projection script copies `enabled`, `confidence_threshold`, and `patterns` of `discovery`, and no other key | `scripts/yaml2jsonld.py` | `yaml_to_jsonld`, the `discovery` part | confirmed |
| The projection script writes a relationship as `mif:relationship/<name>` and an entity type as `mif:entityType/<name>` | `scripts/yaml2jsonld.py` | `transform_relationship`, `transform_entity_type` | confirmed |
| The concept context maps `supersedes` to `mif:Supersedes` | `schema/context.jsonld` | `relationships`, the scoped context of `type` | confirmed |
| The schema reference describes `discovery` by its patterns only | `docs/SCHEMA-REFERENCE.md` | "Discovery Pattern" | confirmed |
| A change of the ontology schema asks for a new `schemas.ontology` in `VERSION.json` and an entry in `CHANGELOG.md` | `schema/ontology/README.md` | "Schema Evolution" | confirmed |
| Breaking changes require a major version | `CONTRIBUTING.md` | "Backward Compatibility" | confirmed |

**Summary:** The findings describe the state before this decision. What an empty `from` or `to`
means is in `SPECIFICATION.md` §10.8.8 since 2026-12-29, by ADR-030.

**Action Required:** None.
