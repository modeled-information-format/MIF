---
title: "The JSON-LD Export of an Ontology Names Each Key It Loses"
description: "A key of an ontology that its JSON-LD export has no place for is dropped with a warning that names it. In strict mode it is an error, and nothing is written. The ontology itself stays valid."
type: adr
category: architecture
tags:
  - ontology
  - json-ld
  - converter
status: accepted
created: 2026-12-30
updated: 2026-12-30
author: MIF Maintainers
project: MIF
related:
  - ADR-011-markdown-canonical-derived-jsonld.md
---

# ADR-031: The JSON-LD Export of an Ontology Names Each Key It Loses

## Status

Accepted

## Context

### Background and Problem Statement

The schema of an ontology allows keys that it does not define. `scripts/yaml2jsonld.py` copies
only the keys that it knows, and says nothing about the others. In the 30 published ontologies,
181 entity types have `source_vocab` and `source_class`, and none of them is in the JSON-LD.
An author does not see that.

## Decision Drivers

### Primary Decision Drivers

1. WHEN a key is not carried, THE tool SHALL name it and the place where it stands.
2. **No valid ontology becomes invalid.**

### Secondary Decision Drivers

1. **One behavior in both converters.** `mif_convert.py` already warns about a top-level key of a concept, and has `--strict`.

## Considered Options

### Option 1: A warning, and an error with `--strict` (chosen)

**Description**: The tool writes the JSON-LD and names what it left out. With `--strict` it writes nothing.

**Advantages**:

- Nobody loses data without a message.
- A project chooses how strict it is.

**Disadvantages**:

- An ontology with many such keys gives long messages. The tool puts entries with the same key in one message.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low: standard error gets text that it did not have.

### Option 2: Carry every unknown key

**Description**: An unknown key is written into the JSON-LD as it is.

**Advantages**:

- No data is lost.

**Disadvantages**:

- The context gives every unknown name an address in the MIF namespace, which defines none of them.

**Disqualifying Factor**: It gives a meaning to names that nobody defined.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Medium: made-up addresses spread.

### Option 3: Refuse unknown keys in the schema

**Description**: The schema allows only the keys that it defines.

**Advantages**:

- The mistake shows in every tool.

**Disadvantages**:

- Published ontologies become invalid.

**Disqualifying Factor**: It breaks ontologies that are valid today.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: High.

## Decision

A tool that exports an ontology names each key that the export does not carry, with its place. The
reference tool `yaml2jsonld.py` gives a warning, and with `--strict` an error, and then does not
write the file. What the export carries as one JSON value, such as the `schema` of an entity type, is
carried whole.

## Consequences

### Positive

1. An author sees which data does not reach JSON-LD.

### Negative

1. The published ontologies give warnings until their keys are moved or accepted.

### Neutral

1. Exit codes do not change without `--strict`.

## Decision Outcome

Met when the case `lost-keys` in `test/ontology-rdf/` and the tests in `scripts/test_yaml2jsonld.py` pass.

## Related Decisions

- [ADR-011: Markdown-Canonical with Derived JSON-LD Projection](ADR-011-markdown-canonical-derived-jsonld.md): the rule that a converter names what it drops, for concepts.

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
| The converter copies known keys only | `scripts/yaml2jsonld.py` | `transform_entity_type`, `transform_relationship` | confirmed |
| The schema allows unknown keys | `schema/ontology/ontology.schema.json` | `$defs.entityType`, no `additionalProperties` | confirmed |

**Summary:** The proposal is implemented on the branch that adds this record.

**Action Required:** None.
