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
updated: 2026-12-29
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
  - ADR-023-relationship-inverse-and-weight.md
  - ADR-030-definitions-of-one-name-in-an-extends-chain.md
---

# ADR-029: An Ontology Inherits Entity Types Through `extends`

## Status

Accepted (amended 2026-12-29: traits, relationships and namespaces of a chain; see Amendment section)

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
3. **ADR-004 limits a chain to three levels** (`mif-base`, `shared-traits`,
   one domain ontology). An ontology for one work that extends an ontology
   shared by several works is a fourth level. No tool enforces the limit.
4. **The tools already inherit entity types.** `scripts/validate-ontologies.py`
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
- An entity type read later replaces an entity type of the same name read
  earlier, as a whole. Fields are not merged. So an ontology's own entity
  type replaces an inherited one of the same name.
- The replacement rule is for entity types only. Fields of traits combine as
  §10.8.6 says. How two definitions of one relationship in a chain combine is
  not decided here: ADR-023, which is accepted since 2026-12-30, resolves `symmetric`,
  `inverse` and `weight` field by field and gives the order of `extends` no
  meaning for them.
- After replacement, the entity types of the chain MUST still meet the
  `subtype_of` rules of §7.3.1: each subtype requires at least what its
  parent requires, and the graph is acyclic. An ontology that replaces an
  inherited type in a way that breaks those rules for another type of its
  chain is invalid.
- A chain may be any depth. This lifts the three-level limit of ADR-004,
  which is amended with this record.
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
2. The three-level limit of ADR-004 is lifted, over keeping it.

## Consequences

### Positive

1. The specification says what the tools do.
2. A type is declared once and used by every ontology that extends its owner.

### Negative

1. To know every type of an ontology, a reader resolves its chain.
2. An ontology that declares an entity type its parent also declares
   replaces the parent's definition for its own chain, with no report, unless
   the replacement breaks a `subtype_of` rule.
3. Without the three-level limit, a chain can be long, and a reader has more
   files to resolve.

### Neutral

1. One new check: `validate-ontologies.py` now refuses an ontology whose
   replacement of an inherited type breaks a `subtype_of` rule for a type of
   its chain. The 30 ontologies of the `ontologies` repository at `1bf822b`
   pass it. The change goes into the next minor version of the specification.

## Decision Outcome

Implemented with this record:

- `SPECIFICATION.md`: a new §10.8.7, and a pointer from §7.3.1
- `scripts/validate-ontologies.py`: the `subtype_of` rules are checked over
  the chain after replacement (`check_chain_subtypes`)
- `scripts/test_extends_entity_types.py`: holds the validator to the rule
- `docs/adr/ADR-004-three-tier-trait-inheritance.md`: amended
- `CHANGELOG.md`

With the 1.6.0 schema release, since a released schema file is not edited:
the description of `ontology.extends` in
`schema/ontology/ontology.schema.json`.

## Related Decisions

- [ADR-004: Three-Tier Trait Inheritance](ADR-004-three-tier-trait-inheritance.md): `extends` and traits. Amended by this record: the chain may be any depth.
- [ADR-023: `inverse` and `weight` on Relationship Definitions](ADR-023-relationship-inverse-and-weight.md): proposed; how definitions of one relationship in a chain combine.

## Links

- `SPECIFICATION.md`, at the sections named above.

## More Information

- **Date:** 2026-12-24
- **Related ADRs:** ADR-004, ADR-023, ADR-030.

## Amendment

### 2026-12-29: traits, relationships and namespaces of a chain

[ADR-030](ADR-030-definitions-of-one-name-in-an-extends-chain.md) decides what this record leaves
open, and changes one statement of it:

- **Traits.** "The replacement rule is for entity types only" no longer holds. A trait read
  later also replaces a trait of the same name read earlier, as a whole. §10.8.6 still says
  how the fields of several traits combine, after the replacement.
- **Relationships.** Each field comes from the nearest ontology that states it. Unrelated
  ontologies that state it differently are a conflict.
- **Namespaces.** They are inherited. Discovery patterns are still not decided. (Decided later
  on 2026-12-29: they are inherited too. See the second amendment of ADR-030.)

The rule for entity types, the order of the chain, and the rest of this record stay as they
are. The text above is kept as written.

**Rationale for amendment:** two tools could judge one concept differently. Decided by the
owner on 2026-12-29.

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
| The chain is fixed at three levels | `docs/adr/ADR-004-three-tier-trait-inheritance.md` | Option 3, "Technical Characteristics"; Consequences, Negative 1 | confirmed; amended with this record |
| Relationship fields across `extends` are resolved field by field, and the order of `extends` has no meaning for them | `docs/adr/ADR-023-relationship-inverse-and-weight.md` | "Decision" | confirmed; proposed, not in effect |
| The ontology crate of `mif-rs` collects entity types and relationships across the chain, a later one replacing an earlier one | `mif-rs`, `crates/mif-ontology/src/resolved.rs` | `ResolvedOntology::resolve` | confirmed at `8512f99` |

### 2026-12-27

The entry above describes the state before this decision was carried out. This one
describes the released state.

**Audited revision:** `5615baaab440f26a97447b0a76b57f7f8d0c1166` (v1.6.0)

**Status:** Compliant, with two gaps that are closed after this revision

**Findings:**

| Finding | Files | Reference | Assessment |
|---------|-------|-----------|------------|
| The schema says that an ontology inherits entity types, traits and relationships | `schema/ontology/ontology.schema.json` | `properties.ontology.properties.extends.description` | compliant |
| Types resolve parents first, and a later definition replaces an earlier one whole | `scripts/validate-ontologies.py` | `visible_types` | compliant |
| A cycle in `extends` is an error, and an unknown parent is reported | `scripts/validate-ontologies.py` | `extends_problems` | missing at this revision; added after it |
| The JSON-LD export keeps `extends` | `scripts/yaml2jsonld.py` | `transform_trait`, `yaml_to_jsonld` | missing at this revision; added after it |
