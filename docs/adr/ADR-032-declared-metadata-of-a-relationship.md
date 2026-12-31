---
title: "An Ontology Declares the Metadata That a Relationship Takes"
description: "A relationship in an ontology can have a `metadata` block that names each key and its type. Only a relationship with that block is checked: a wrong type is an error, and an unknown key a warning. In a chain, the block counts as one field."
type: adr
category: architecture
tags:
  - ontology
  - relationships
  - validation
status: accepted
created: 2026-12-30
updated: 2026-12-30
author: MIF Maintainers
project: MIF
related:
  - ADR-023-relationship-inverse-and-weight.md
  - ADR-027-relationship-validity-window.md
  - ADR-030-definitions-of-one-name-in-an-extends-chain.md
---

# ADR-032: An Ontology Declares the Metadata That a Relationship Takes

## Status

Accepted

## Context

### Background and Problem Statement

A relationship of a concept can have `metadata` with any keys. An ontology cannot say which keys it
expects, so a misspelled key is found by nobody. A bundle can declare `properties` for a custom type
in `.mif/config.yaml`, but only for a type with a prefix, and only for that one bundle.

## Decision Drivers

### Primary Decision Drivers

1. WHEN a relationship declares its metadata, THE check SHALL report a key that is not declared and a value of another type.
2. **Every ontology and concept that is valid today stays valid.**

### Secondary Decision Drivers

1. **One way to describe a field.** Entity types and traits use JSON Schema for each field.

## Considered Options

### Option 1: A block of keys, each with its type (chosen)

**Description**: `metadata` in a relationship maps each key to a JSON Schema definition with a required `type`.

**Advantages**:

- It has the form that `fields` of a trait has, so tools can use the same check.
- `enum` and `format` come with it.

**Disadvantages**:

- A child that adds a key has to repeat the inherited ones.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low: the block is optional.

### Option 2: A list of `name` and `type`, as in `.mif/config.yaml`

**Description**: `metadata` is a list with the types `string`, `integer`, `decimal`, `boolean`, `date` and `datetime`.

**Advantages**:

- It has the form of the `properties` of a custom type.

**Disadvantages**:

- An ontology then describes fields in two ways.
- A name can be there twice.

**Disqualifying Factor**: Ontologies already use the other form for every field.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low.

### Option 3: Combine the keys of a chain

**Description**: A child adds its keys to the inherited ones.

**Advantages**:

- A child does not repeat keys.

**Disadvantages**:

- A child cannot remove a key.
- `from` and `to` work in another way.

**Disqualifying Factor**: ADR-030 resolves each field of a relationship as a whole.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low.

## Decision

A relationship in an ontology can have a `metadata` block. It maps each key to a definition with a
required `type`.

- A relationship without the block takes any metadata, and is not checked. An empty block takes none.
- A value that does not fit its definition is an error (`wrong-value`).
- A key that is not in the block is a warning, and an error in strict mode (`undeclared-metadata`).
- No key is required.
- In a chain the block is one field, as `from` and `to` are (ADR-030): the nearest ontology that
  states it holds, and two unrelated ontologies that state it differently are in conflict.
- The JSON-LD of the ontology carries the block as one JSON value, `mif:takesMetadata`.

### Amendment of 2026-12-30

The owner decided on 2026-12-30, with ADR-027: `validFrom` and `validUntil` in the `metadata` of a
relationship are always allowed. A block does not have to name them, an empty block takes them too, and
strict mode does not report them. What a block states for them changes nothing. This holds from MIF 1.9.0 on.
Until then, a block had to list them like any other key.

## Consequences

### Positive

1. A misspelled key is found.
2. A tool can offer the right keys and values.

### Negative

1. A child that adds a key repeats the inherited block.
2. An ontology that already has `metadata` in a relationship, in another form, becomes invalid. No published ontology has it.
3. A block cannot refuse `validFrom` and `validUntil`, which ADR-027 reserves (see the amendment).

### Neutral

1. The `metadata` of a concept stays one JSON value in RDF.

## Decision Outcome

Met when the cases `metadata-*` in `test/ontology-check/` and the case `relationship-metadata` in `test/ontology-rdf/` pass.

## Related Decisions

- [ADR-027: Validity of a Relationship, in its `metadata`](ADR-027-relationship-validity-window.md): reserves two keys that are always allowed, with or without such a block.
- [ADR-030: Which Definition Holds When a Chain Defines a Name Again](ADR-030-definitions-of-one-name-in-an-extends-chain.md): the rule for a field of a relationship in a chain.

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
| A relationship in an ontology has no place for metadata | `schema/ontology/ontology.schema.json` | `$defs.relationship.properties` | confirmed |
| The `metadata` of a concept is open | `schema/mif.schema.json` | `$defs.Relationship.properties.metadata` | confirmed |
| A bundle can declare properties of a custom type | `schema/relationship-types-config.schema.json` | `$defs.RelationshipTypeDeclaration.properties.properties` | confirmed |

**Summary:** The proposal is implemented on the branch that adds this record.

**Action Required:** None.
