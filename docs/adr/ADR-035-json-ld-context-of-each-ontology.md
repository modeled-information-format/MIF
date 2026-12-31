---
title: "A JSON-LD Context Made From Each Ontology"
description: "A context is made from each ontology with its chain. A projection can name it after the MIF context, so that attributes and relationships reach RDF at the addresses of their ontology. An attribute named like a MIF term gets the address of the ontology too."
type: adr
category: architecture
tags:
  - ontology
  - json-ld
  - rdf
status: accepted
created: 2026-12-30
updated: 2026-12-30
author: MIF Maintainers
project: MIF
related:
  - ADR-011-markdown-canonical-derived-jsonld.md
  - ADR-018-ontology-corpus-dedicated-repository-and-serving.md
  - ADR-019-deploy-time-attested-ontology-vendoring.md
  - ADR-034-address-of-each-ontology-s-relationships.md
---

# ADR-035: A JSON-LD Context Made From Each Ontology

## Status

Accepted

## Context

### Background and Problem Statement

An attribute of an entity that is not a term of the MIF context is left out of RDF, without a
message. One that has the name of a MIF term gets the wrong meaning: the `title` of a person becomes
the title of the concept in Dublin Core. A relationship of an ontology gets an address that all
ontologies share.

## Decision Drivers

### Primary Decision Drivers

1. WHEN a concept has an attribute that its ontology defines, THE RDF SHALL hold it at the address of that ontology.
2. WHEN an attribute does not reach RDF, THE converter SHALL name it.
3. **Without the new option, a projection stays as it is.**

### Secondary Decision Drivers

1. **No network access while converting.**
2. **No change to how the site is published.**

## Considered Options

### Option 1: One context file for each ontology, named by its address (chosen)

**Description**: A tool makes the file from the ontology and its chain. A concept names it in `@context`.

**Advantages**:

- The projection stays short, and the terms stand in one place.
- A reader can store the file.

**Disadvantages**:

- A reader that finds no file at the address cannot convert the concept at all.
- The file repeats what the MIF context says about `entity` and `relationships`.

**Risk Assessment**:

- **Technical Risk**: Medium: a missing file stops the conversion.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Medium: published ontologies need such a file beside them.

### Option 2: Write the terms into each concept

**Description**: The `@context` of each projection holds the terms themselves.

**Advantages**:

- It works without any other file.

**Disadvantages**:

- Each projection holds a copy, which is old as soon as the ontology changes.

**Disqualifying Factor**: The specification does not allow a copy of a context in a projection for the same reason (§14.2).

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low.

### Option 3: Add `@vocab` to the MIF context for `entity`

**Description**: Every name gets an address in one namespace.

**Advantages**:

- It needs no second context.

**Disadvantages**:

- All ontologies share the addresses.
- Names that nobody defined get one too.

**Disqualifying Factor**: It brings back the problem that ADR-034 solves.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: High.

## Decision

- `yaml2jsonld.py --context` makes the context of an ontology, with the names of its whole chain.
- It is at `https://mif-spec.dev/ontologies/<id>.context.jsonld`, beside the published ontology, or at
  `<base_uri>context.jsonld`.
- With `--ontologies`, `mif_convert.py` names it after the MIF context and before the prefixes of the
  bundle.
- An attribute with the name of a MIF term gets the address of its ontology. `name`, `entity_type`
  and `entity_id` keep their MIF terms, because every entity has them.
- One text, number or boolean is a literal. A list of these keeps its order. Everything else is one
  JSON value.
- An attribute or relationship that the ontology does not define, or whose name JSON-LD cannot use,
  is named: a warning, and an error in strict mode. Such an attribute gets no other meaning, because
  the context leaves the MIF terms out of `entity`. The same holds for a missing ontology, and then the concept
  names no second context.

## Consequences

### Positive

1. No attribute of a concept is lost without a message.
2. `id` and `type` can be attributes.

### Negative

1. Until the `ontologies` repository publishes these files, the addresses under `mif-spec.dev` lead nowhere, and a reader needs a stored copy.
2. The form of an attribute in RDF can change when another entity type defines the same name in another form.
3. A list or an object in RDF is harder to query than single values.
4. Records in a Container Profile file do not name such a context.

### Neutral

1. The Markdown does not change. The way back to Markdown leaves the context out, because it is derived.
2. The released files are copied to the site as they are (ADR-019), so publishing needs no change in this repository.

## Decision Outcome

Met when the cases `record-*` in `test/ontology-rdf/` and the tests in `scripts/test_ontology_context.py` pass.

## Related Decisions

- [ADR-011: Markdown-Canonical with Derived JSON-LD Projection](ADR-011-markdown-canonical-derived-jsonld.md): the projection is derived, and so is the context that it names.
- [ADR-034: Relationships and Attributes Have the Address of Their Ontology](ADR-034-address-of-each-ontology-s-relationships.md): the addresses that the context gives.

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
| An attribute that is not a MIF term is left out of RDF | `SPECIFICATION.md` | §7.6 | confirmed |
| `title` is `dc:title` at every place | `schema/context.jsonld` | `title` | confirmed |
| The release of the ontologies is copied whole | `scripts/vendor-ontologies.py` | `fetch_and_verify` | confirmed |

**Summary:** The proposal is implemented on the branch that adds this record.

**Action Required:** None.
