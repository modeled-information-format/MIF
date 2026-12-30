---
title: "Relationships and Attributes Have the Address of Their Ontology"
description: "A relationship or attribute of an ontology has an address under that ontology, so two ontologies can use one name. An inherited one keeps the parent address. The nine core relationships keep theirs. An ontology can state a base address of its own."
type: adr
category: architecture
tags:
  - ontology
  - json-ld
  - relationships
status: accepted
created: 2026-12-30
updated: 2026-12-30
author: MIF Maintainers
project: MIF
related:
  - ADR-007-github-raw-urls-for-schema-ids.md
  - ADR-030-definitions-of-one-name-in-an-extends-chain.md
  - ADR-033-mappings-to-outside-vocabularies.md
---

# ADR-034: Relationships and Attributes Have the Address of Their Ontology

## Status

Accepted

## Context

### Background and Problem Statement

Two ontologies that use one relationship name get one address for it. Of the 137 names in the
published ontologies, 13 are in two or more of them. `amends`, for example, is in both `agriculture`
and `regulatory-legal`. A graph that holds both mixes them up.

## Decision Drivers

### Primary Decision Drivers

1. WHEN two unrelated ontologies define one name, THE export SHALL give it two addresses.
2. WHEN an ontology inherits a name, THE export SHALL use the address of the parent.

### Secondary Decision Drivers

1. **The nine core relationships stay as they are.** Data and queries use them already.
2. **An ontology published elsewhere can use its own web address.**

## Considered Options

### Option 1: The id of the ontology in the address (chosen)

**Description**: The address is `https://mif-spec.dev/ns/ontology/<id>/relationship/<name>`, or lies under the `base_uri` of the ontology.

**Advantages**:

- The address can be worked out from the id and the name.
- It does not change with the version of the ontology.

**Disadvantages**:

- Two private ontologies with one id still share addresses, unless one states a `base_uri`.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Medium: exports have to be made again.

### Option 2: The version of the ontology in the address too

**Description**: The address holds the id and the version.

**Advantages**:

- A changed meaning gets a new address.

**Disadvantages**:

- Each release breaks every query and every join, also where nothing changed.

**Disqualifying Factor**: Data from two versions could not be asked together.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: High.

### Option 3: Keep one address for all, and tell the ontologies apart by the reference of the record

**Description**: Nothing changes.

**Advantages**:

- No export has to be made again.

**Disadvantages**:

- Every query has to follow the record to its ontology, and a definition in RDF belongs to both.

**Disqualifying Factor**: It is the problem itself.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low.

## Decision

- A relationship has the address `https://mif-spec.dev/ns/ontology/<id>/relationship/<name>`, and an
  attribute has `https://mif-spec.dev/ns/ontology/<id>/attribute/<name>`.
- `ontology.base_uri` is optional. It is a web address that ends with a slash, and takes the place
  of `https://mif-spec.dev/ns/ontology/<id>/`. `validate-ontologies.py` refuses two ontologies
  with one address.
- The nine core relationships keep their `mif:` addresses, also where an ontology defines them.
- An inherited name keeps the address that it has in the parent, also where the child states fields
  of it again. Where parents that do not extend each other give it different addresses, it gets one
  of the ontology that extends them, and that one is inherited in turn.
- A tool that cannot find an ontology of the chain says so, because the address may then be wrong.

## Consequences

### Positive

1. Two ontologies with one relationship name stay apart in RDF.
2. A statement about an inherited relationship can be joined across all ontologies of a family.

### Negative

1. The addresses in all exports change once. The `ontologies` repository has to make its exports again, and its `scripts/check-jsonld.py` expects the old form.
2. The export of an ontology with parents needs the files of the parents.
3. If an ontology later gets a second parent with the same name, the address of that name changes.
4. A change of `base_uri` changes every address.

### Neutral

1. Entity types and traits keep addresses without the ontology, such as `mif:entityType/ship`. Two ontologies that define one entity type name still share it. Issue #425 does not cover this.
2. Nothing is served at these addresses yet.

## Decision Outcome

Met when the cases `relationship-*` in `test/ontology-rdf/` and the tests in `scripts/test_yaml2jsonld.py` pass.

## Related Decisions

- [ADR-030: Which Definition Holds When a Chain Defines a Name Again](ADR-030-definitions-of-one-name-in-an-extends-chain.md): the chain that decides the address.
- [ADR-033: Mappings of an Ontology to Outside Vocabularies](ADR-033-mappings-to-outside-vocabularies.md): matches are statements about these addresses.

## Links

- [Issue #425](https://github.com/modeled-information-format/MIF/issues/425)

## More Information

- **Date:** 2026-12-30
- **Decided by the owner on 2026-12-30:** the form of the addresses, and that an inherited name keeps
  the address of its parent.
- **Derived from issue #425, not decided one by one:** `base_uri`, the address of a name that several
  parents define, and that the core relationships keep theirs.

## Audit

### 2026-12-30

The findings describe the state before this decision.

**Audited revision:** `91818596efa44ea381b3b300473fdf1fefef05e8`

**Status:** Pending

**Findings:**

| Finding | Files | Reference | Assessment |
|---------|-------|-----------|------------|
| A relationship has the address `mif:relationship/<name>` in every ontology | `scripts/yaml2jsonld.py` | `transform_relationship` | confirmed |
| The specification says that two ontologies share an address | `SPECIFICATION.md` | §8.1.1, "Relationships that an ontology defines" | confirmed |
| 137 relationship names, 13 of them in two or more ontologies | `ontologies` repository, `ontologies/*.ontology.yaml` at `64d8ec3` | `relationships` | confirmed |

**Summary:** The decision is implemented on the branch that adds this record.

**Action Required:** None.
