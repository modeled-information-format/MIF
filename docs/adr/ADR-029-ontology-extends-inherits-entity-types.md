---
title: "An Ontology Inherits Entity Types Through `extends`"
description: "An ontology that extends another inherits its entity types, as well as its traits and relationships. The chain is resolved parents first, and a later definition of a name replaces an earlier one whole."
type: adr
category: architecture
tags:
  - ontology
  - inheritance
  - entity-types
status: accepted
created: 2026-12-24
updated: 2026-12-24
author: MIF Maintainers
project: MIF
technologies:
  - yaml
  - json-schema
audience:
  - developers
  - architects
related:
  - ADR-004-three-tier-trait-inheritance.md
---

# ADR-029: An Ontology Inherits Entity Types Through `extends`

## Status

Accepted

## Context

### Background and Problem Statement

An ontology names the ontologies it builds on in `ontology.extends`. The
ontology schema describes that field as "inherits traits and relationships".
Entity types are not named. The specification has no section on what an
ontology gets from one it extends: §10.8.6 covers `extends` between traits,
and §7.3.1 says only that a `subtype_of` parent may be a type of an extended
ontology.

So an author cannot tell whether an ontology that extends another may use the
other's entity types, or must declare them again.

### Current Limitations

1. **The schema's description leaves entity types out.**
2. **The specification does not state the rule at all**, for entity types,
   traits or relationships, or the order in which a chain is read.
3. **The tools already inherit entity types.** `scripts/validate-ontologies.py`
   resolves a `subtype_of` parent against the types of every ontology in the
   chain, and the `mif-rs` ontology crate collects entity types and
   relationships across the chain. The written rule and the tools disagree.

## Decision Drivers

### Primary Decision Drivers

1. **One written rule that the tools follow.**
2. **No copying.** An ontology for one work can use the types of the ontology
   it extends without declaring them again.

### Secondary Decision Drivers

1. **No change to a valid ontology.**

## Considered Options

### Option 1: `extends` inherits entity types (chosen)

**Description**: An ontology inherits the entity types, traits and
relationships of every ontology in its chain. Its own definition of a name
replaces an inherited one.

**Advantages**:

- It is what the two tools do today.
- Types are declared once.

**Disadvantages**:

- A reader of one ontology file does not see every type that it offers.

**Risk Assessment**:

- **Technical Risk**: Low. No tool changes.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low.

### Option 2: State that entity types are not inherited

**Description**: Keep the schema's wording and say so in the specification. An
ontology declares again every type it uses.

**Advantages**:

- Each ontology file is complete by itself.

**Disadvantages**:

- Both tools would have to change, and `subtype_of` across a chain (§7.3.1)
  would stop working.
- Copies of one type drift apart.

**Risk Assessment**:

- **Technical Risk**: Medium.
- **Schedule Risk**: Medium.
- **Ecosystem Risk**: High. Ontologies that rely on the chain break.

Not chosen.

## Decision

An ontology inherits the entity types, traits and relationships of every
ontology it extends, directly or through another.

- The chain is read parents first. For each id in `extends`, in the order
  listed, that ontology's own chain is read, then the ontology itself. An
  ontology that is reached twice is read once, at its first place. The
  extending ontology is read last.
- A definition read later replaces a definition of the same name read
  earlier, as a whole. Fields are not merged. So an ontology's own entity
  type, trait or relationship replaces an inherited one of the same name.
- A concept whose `ontology` reference names an ontology MAY use any entity
  type of that ontology's chain.
- The `extends` graph MUST be acyclic. A tool MUST NOT loop on a cycle and
  SHOULD report it. A tool SHOULD report an id in `extends` that it cannot
  find.
- Whether namespaces and discovery patterns are inherited is not decided
  here.

### Decided by the owner on 2026-12-24

1. Entity types are inherited (Option 1), over stating that they are not
   (Option 2).

## Consequences

### Positive

1. The specification says what the tools do.
2. A type is declared once and used by every ontology that extends its owner.

### Negative

1. To know every type of an ontology, a reader resolves its chain.
2. An ontology that declares a name its parent also declares replaces the
   parent's definition for its own chain, with no report.

### Neutral

1. No valid ontology becomes invalid, and no tool in this repository changes
   behavior. The change goes into the next minor version of the
   specification.

## Decision Outcome

Implemented with this record:

- `SPECIFICATION.md`: a new §10.8.7, and a pointer from §7.3.1
- `scripts/test_extends_entity_types.py`: holds the validator to the rule
- `CHANGELOG.md`

With the 1.6.0 schema release, since a released schema file is not edited:
the description of `ontology.extends` in
`schema/ontology/ontology.schema.json`.

## Related Decisions

- [ADR-004: Three-Tier Trait Inheritance](ADR-004-three-tier-trait-inheritance.md): `extends` and traits.

## Links

- `SPECIFICATION.md`, at the sections named above.

## More Information

- **Date:** 2026-12-24
- **Related ADRs:** ADR-004.

## Audit

### 2026-12-24

**Audited revision:** `d407763ff41ddc046918320bc10a4c6df007ef24`

**Status:** Compliant

**Findings:**

| Finding | Files | Reference | Assessment |
|---------|-------|-----------|------------|
| The schema describes `extends` as inheriting traits and relationships | `schema/ontology/ontology.schema.json` | `properties.ontology.properties.extends.description` | confirmed |
| A `subtype_of` parent may be a type of an extended ontology | `SPECIFICATION.md` | §7.3.1, the first rule | confirmed |
| The validator merges the types of the chain, parents first, own types last | `scripts/validate-ontologies.py` | `visible_types` | confirmed |
| The ontology crate of `mif-rs` collects entity types and relationships across the chain, a later one replacing an earlier one | `mif-rs`, `crates/mif-ontology/src/resolved.rs` | `ResolvedOntology::resolve` | confirmed at `8512f99` |
