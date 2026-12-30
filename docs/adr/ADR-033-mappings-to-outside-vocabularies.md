---
title: "Mappings of an Ontology to Outside Vocabularies"
description: "Entity types, relationships and attributes can have `mappings`: lists of full addresses of outside terms under the five SKOS match properties. The free text in `source_vocab` and `source_class` is not converted. The export names it as lost."
type: adr
category: architecture
tags:
  - ontology
  - json-ld
  - skos
status: proposed
created: 2026-12-30
updated: 2026-12-30
author: MIF Maintainers
project: MIF
related:
  - ADR-020-confidence-tier-entity-type-classification.md
  - ADR-031-name-keys-lost-in-the-jsonld-export.md
---

# ADR-033: Mappings of an Ontology to Outside Vocabularies

## Status

Proposed

## Context

### Background and Problem Statement

An ontology has no field that says which outside term means the same as one of its own. 181 entity
types of the published ontologies say it in `source_vocab` and `source_class`, for example `HL7 FHIR` and `Patient
resource (R5, Normative since v4.0.0)`. The schema does not define these keys, and a program
cannot tell from them which term is meant or how close it is.

## Decision Drivers

### Primary Decision Drivers

1. WHEN an ontology names a match, THE export SHALL hold it as a SKOS statement about the thing that is mapped.
2. **A reader can tell an exact match from a loose one.**

### Secondary Decision Drivers

1. **Every published ontology stays valid.**

## Considered Options

### Option 1: SKOS properties as keys, on three kinds of things (chosen)

**Description**: `mappings` holds lists of addresses under `exactMatch`, `closeMatch`, `broadMatch`, `narrowMatch` and `relatedMatch`.

**Advantages**:

- Other tools know the SKOS properties.
- The export carries the block unchanged.

**Disadvantages**:

- An attribute needs an address, so the export lists attributes.
- In SKOS, these properties make both ends a `skos:Concept` for a tool that draws conclusions.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low: the field is optional.

### Option 2: A list of entries with `match` and `target`

**Description**: Each entry has two keys.

**Advantages**:

- An entry could later hold more, such as who made the match.

**Disadvantages**:

- The export has to change the form.
- One address can be there twice.

**Disqualifying Factor**: It is longer to write, and nothing needs the extra room today.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low.

### Option 3: Convert `source_vocab` and `source_class`

**Description**: The export makes matches from the free text.

**Advantages**:

- No ontology has to change.

**Disadvantages**:

- The text names no address and no kind of match, so the export would guess.

**Disqualifying Factor**: A guessed match is worse than none.

**Risk Assessment**:

- **Technical Risk**: High: the results are wrong without a sign.
- **Schedule Risk**: Medium.
- **Ecosystem Risk**: High.

## Decision

An entity type, a relationship, and an attribute can have `mappings`, with the five SKOS match
properties as keys and a list of full addresses under each.

- An address is complete: `https://schema.org/height`, not `schema:height`.
- An attribute gets an address, `https://mif-spec.dev/ns/ontology/<id>/attribute/<name>`, and the
  export lists it under `attributes`. An inherited attribute keeps the address of its parent.
- `source_vocab` and `source_class` are not converted. The export names them as lost (ADR-031).
- Mappings change nothing for a concept, so two unrelated ontologies that map one relationship
  differently are not in conflict.

## Consequences

### Positive

1. Ontologies can be joined with outside data in RDF.
2. An attribute can be referred to from outside.

### Negative

1. The authors of 14 published ontologies have to write the matches by hand if they want them.
2. One attribute name has one address in an ontology. If two entity types use the name in different senses, the matches of both hold for that one address.
3. Two traits that define one field alike and map it differently are in conflict, as with any other difference in the definition.

### Neutral

1. The `schema` of an entity type and the `fields` of a trait stay one JSON value, and hold the mappings too.

## Decision Outcome

Met when the cases `mapping-*` in `test/ontology-rdf/` and the tests in `scripts/test_yaml2jsonld.py` pass.

## Related Decisions

- [ADR-020: Confidence-Tiered Entity-Type Classification as a MIF Ontology Capability](ADR-020-confidence-tier-entity-type-classification.md): uses SKOS terms for `aliases` and `exemplars`.
- [ADR-031: The JSON-LD Export of an Ontology Names Each Key It Loses](ADR-031-name-keys-lost-in-the-jsonld-export.md): how the free text is reported.

## Links

- [Issue #425](https://github.com/modeled-information-format/MIF/issues/425)

## More Information

- **Date:** 2026-12-30
- **Source:** Derived from issue #425. The owner has not decided it yet.

## Audit

### 2026-12-30

The findings describe the state before this proposal.

**Audited revision:** `91818596efa44ea381b3b300473fdf1fefef05e8`

**Status:** Pending

**Findings:**

| Finding | Files | Reference | Assessment |
|---------|-------|-----------|------------|
| No field for outside terms | `schema/ontology/ontology.schema.json` | `$defs.entityType.properties`, `$defs.relationship.properties` | confirmed |
| 181 entity types have `source_vocab` and `source_class`, in 14 files | `ontologies` repository, `ontologies/*.ontology.yaml` at `64d8ec3` | `entity_types` | confirmed |
| Fields are one JSON value in RDF | `schema/ontology/ontology.context.jsonld` | `entity_types.@context.schema`, `fields` | confirmed |

**Summary:** The proposal is implemented on the branch that adds this record.

**Action Required:** Accept or reject the proposal.
