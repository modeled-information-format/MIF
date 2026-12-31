---
title: "Which Definition Holds When a Chain Defines a Name Again"
description: "A trait defined again in an extends chain replaces the inherited one whole. A relationship defined again is resolved field by field, the nearest ontology first, and unrelated ontologies that differ are a conflict. A trait field overridden on one path wins over the unchanged one. Namespaces are inherited, and the three base-type roots mean the same with and without the underscore."
type: adr
category: architecture
tags:
  - ontology
  - inheritance
  - traits
  - relationships
  - namespace
status: accepted
created: 2026-12-29
updated: 2026-12-31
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
  - ADR-005-underscore-namespace-prefix.md
  - ADR-023-relationship-inverse-and-weight.md
  - ADR-024-ontology-discovery-strategies.md
  - ADR-028-links-between-bundles.md
  - ADR-029-ontology-extends-inherits-entity-types.md
  - ADR-038-base-type-namespaces-without-the-underscore.md
---

# ADR-030: Which Definition Holds When a Chain Defines a Name Again

## Status

Accepted (amended 2026-12-29: `requires` of an extended trait; empty `from` and `to`, discovery
patterns, and the fields of a namespace; links to entities; several claims on one entity; a
second conflict on one field; amended 2026-12-31: the roots are written without the underscore;
see Amendment section)

## Context

### Background and Problem Statement

An ontology inherits from every ontology in its `extends` chain (ADR-029). A tool that
checks a concept against its ontology must know which definition holds when two ontologies
of the chain define the same name. For entity types the specification says so. For traits,
relationships and namespaces it leaves the question open, so two tools can judge one
concept differently.

### Current Limitations

1. **Traits:** §10.8.6 does not decide which of two definitions of one trait in a chain
   holds, nor what happens when one path overrides a field and another inherits it
   unchanged.
2. **Relationships:** §10.8.7 does not say how two definitions combine. ADR-023, which is
   proposed, answers it for `symmetric`, `inverse` and `weight` only.
3. **Namespaces:** §10.8.7 does not say whether they are inherited. Of 30 published
   ontologies, 29 have a chain that declares paths which their own file does not.
4. **The underscore:** §10.2 writes the base-type roots as `_semantic`, `_episodic` and
   `_procedural`. Most published ontologies write them without the underscore.
5. **Severity:** the specification does not say which problems are errors.

## Decision Drivers

### Primary Decision Drivers

1. **One answer in every tool** for the same concept and the same ontologies.
2. **An author can tell what a definition does** without comparing it with every other one
   in the chain.

### Secondary Decision Drivers

1. **Every published ontology stays valid.**
2. **No silent choice** between two ontologies that disagree about a relationship.

## Considered Options

### Option 1: Replace traits, resolve relationships by field, inherit namespaces (chosen)

**Description**: A trait read later replaces the earlier one whole, as an entity type does.
A relationship takes each field from the nearest ontology that states it.

**Advantages**:

- Traits and entity types follow one rule.
- An ontology can widen `to` of an inherited relationship without repeating the rest.
- Relationships follow the order that ADR-023 proposes for its fields.

**Disadvantages**:

- A trait defined again loses the inherited fields that it does not repeat.
- Relationships follow another rule than traits and entity types.

**Risk Assessment**:

- **Technical Risk**: Low. Shared cases show each rule.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Medium. Types in 14 published ontologies have fewer fields than when
  both definitions are combined.

### Option 2: Combine the fields of both trait definitions

**Description**: A trait defined again adds its fields to the inherited ones.

**Advantages**:

- No inherited field is lost.

**Disadvantages**:

- An ontology cannot remove a field.
- A trait defined again behaves unlike an entity type defined again.
- `extends` between traits already adds fields to a trait.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low.

Not chosen.

### Option 3: Replace relationships whole as well

**Description**: The relationship read later replaces the earlier one.

**Advantages**:

- One rule for everything in a chain.

**Disadvantages**:

- An ontology that states only `to` drops the inherited `from`, and so allows every start.
- Of two unrelated ontologies that differ, the order of `extends` picks one, and nobody is
  told.
- It contradicts what ADR-023 proposes.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low today: no published chain defines a relationship twice.

Not chosen.

## Decision

- **Traits.** A trait read later in the chain replaces a trait of the same name read
  earlier, as a whole. The replacement holds for the whole chain, also for inherited
  entity types that name the trait.
- **Trait fields.** A field that one path overrides and another path inherits unchanged
  takes the override. Two paths that override it differently are in conflict, unless the
  entity type defines the field itself.
- **Relationships.** Each field is resolved on its own. A statement in an ontology comes
  before one in an ontology that it extends. Where those that are left differ, the field is
  in conflict: a tool reports it and treats the field as not stated. The order of `extends`
  does not decide it, and the order of the entity types in `from` and `to` has no meaning. Two descriptions
  that differ are no conflict to report, because they change nothing for a concept.
- **Namespaces.** They are inherited. A path is declared when an ontology of the chain
  lists it. A path below a declared one is not declared by it.
- **The underscore.** `semantic`, `episodic` and `procedural` as the first segment of a
  namespace mean the same with and without the underscore. Nothing else about the
  underscore changes, and the form with it stays the one to write (ADR-005).
- **Severity.** §4.3 lists the problems that a tool reports when it checks a concept
  against its ontology. An undeclared namespace or attribute is a warning, and an error in
  strict mode. A target that is not found is always a warning, because the concept stays
  valid (ADR-028). Every other problem in the list is an error. Where an ontology of the
  chain cannot be found, nothing is reported as undefined or undeclared, because the missing
  one may define it.

### In Markdown

`shared-universe` defines the trait `dated` with `decision_date`, and the relationship
`moors-at` from `ferry` to `berth`. `harbor-story` extends it:

```yaml
traits:
  dated:                # replaces the inherited trait: no `decision_date`
    fields:
      event_date: { type: string, format: date }
relationships:
  moors-at:             # keeps the inherited `from: [ferry]`
    to: [berth, buoy]
```

### In JSON-LD

The projection does not change. It holds the ontology's own definitions, and `extends`
names the others:

```json
{
  "@id": "mif:ontology/harbor-story",
  "@type": "mif:Ontology",
  "extends": ["mif:ontology/shared-universe"],
  "traits": {
    "dated": {
      "@id": "mif:trait/dated",
      "@type": "mif:Trait",
      "name": "dated",
      "fields": { "event_date": { "type": "string", "format": "date" } }
    }
  },
  "relationships": {
    "moors-at": {
      "@id": "mif:relationship/moors-at",
      "@type": "mif:Relationship",
      "name": "moors-at",
      "to": ["mif:entityType/berth", "mif:entityType/buoy"]
    }
  }
}
```

### Decided by the owner on 2026-12-29

1. A trait defined again replaces the inherited one completely, over combining the fields.
2. Unrelated ontologies that define a relationship differently are a reported conflict.
3. The three roots mean the same with and without the underscore.
4. An undeclared namespace is a warning, and an error in strict mode.
5. A version other than the one loaded is an error, and `latest` always fits.
6. An ontology that cannot be found is an error. A target that cannot be found is always a
   warning.
7. The nine core relationship types need no declaration in an ontology.

## Consequences

### Positive

1. A tool can check a concept against its ontology with one possible result.
2. A disagreement between two ontologies about a relationship is reported.

### Negative

1. `research` and `agriculture` define traits of `shared-traits` again with other fields.
   In 14 published ontologies, some types therefore lack inherited fields such as
   `decision_date`, `changelog` or `readme_path`. An author who wants both defines a trait
   with a new name that extends the inherited one.
2. In `regenerative-agriculture-research`, the order of `extends` decides which definition
   of `dated`, `versioned` and `documented` holds, with no report.
3. An organization cannot use `semantic`, `episodic` or `procedural` as its name in a
   namespace.

### Neutral

1. Every published ontology stays valid. No published chain defines a relationship twice.
2. No conformance level changes. Checking a concept against its ontology stays optional.
3. Not decided here: whether discovery patterns are inherited, which `description` or
   `type_hint` holds when two ontologies of a chain declare one namespace path, and whether
   a trait takes over the `requires` of a trait that it extends. ADR-024, which is proposed,
   decides what an empty `from` or `to` means.

## Decision Outcome

Implemented with this record:

- `SPECIFICATION.md`: §4.3, §4.4, §10.2, §10.8.6, §10.8.7, §10.8.8
  and §13.5
- `test/ontology-check/`: shared cases, with and without each problem
- `schema/ontology/ontology.schema.json`: the description of `ontology.extends`. Released
  copies are not edited
- ADR-005, ADR-023 and ADR-029, amended
- `scripts/okf_validate.py --ontologies`: the reference check. It passes every shared case

## Related Decisions

- [ADR-004: Three-Tier Trait Inheritance](ADR-004-three-tier-trait-inheritance.md): traits and the chain.
- [ADR-005: Underscore Namespace Prefix Convention](ADR-005-underscore-namespace-prefix.md): amended by this record, for the meaning of the roots.
- [ADR-023: `inverse` and `weight` on Relationship Definitions](ADR-023-relationship-inverse-and-weight.md): accepted on 2026-12-30. Its order for extended ontologies is the one used here for every field.
- [ADR-028: Links Between Bundles](ADR-028-links-between-bundles.md): a target that is not found never makes a concept invalid.
- [ADR-029: An Ontology Inherits Entity Types Through `extends`](ADR-029-ontology-extends-inherits-entity-types.md): amended by this record, for traits, relationships and namespaces.

## Links

- `SPECIFICATION.md`, at the sections named above.
- [Issue #424](https://github.com/modeled-information-format/MIF/issues/424)

## More Information

- **Date:** 2026-12-29
- **Related ADRs:** ADR-004, ADR-005, ADR-023, ADR-028, ADR-029.

## Amendment

### 2026-12-29: `requires` of an extended trait

This record left open whether a trait takes over the `requires` of a trait that it extends
(Neutral 3). It does:

- A trait takes over the `requires` of every trait that it extends, directly or through
  another. Its own `requires` adds to them.
- Where a trait is defined again in a chain, the `requires` and `extends` of the earlier
  definition no longer count. The later definition has its own `requires`, and those of the
  traits that it extends.

The rest of this record stays as it is, and the text above is kept as written.

**Effect:** none on the 30 published ontologies, where no trait extends another one.

**Rationale for amendment:** a trait already takes over the fields of a trait that it
extends, and two tools could judge one concept differently. Decided by the owner on
2026-12-29.

### 2026-12-29: empty `from` and `to`, discovery patterns, and the fields of a namespace

This record left these three points open (Neutral 3). They are now decided:

- An empty `from` or `to` sets no limit, as when it is absent. It is written, so it is a
  statement: it replaces an inherited list, and differs from a list with types in an
  unrelated parent. The JSON-LD export keeps it in its JSON. RDF has no statement for an
  empty list, so a reader of the RDF alone cannot see it.
- An ontology uses the discovery patterns of every ontology of its chain. Its own add to them.
- The `description` and the `type_hint` of a namespace path are each taken from the nearest
  ontology that states them. Two unrelated ontologies that describe a path differently are no
  conflict to report. If they state a different `type_hint`, it is in conflict, as a
  relationship field is, and counts as not stated until the extending ontology states it.
- A pattern with the same text as an inherited one, for the same purpose (content or file
  paths), replaces it, with all that it suggests.
- `enabled` and `confidence_threshold` are not inherited. Those of the ontology that a tool
  uses hold for all its patterns, or their defaults where it leaves them out.

Still not decided: what holds when two unrelated ontologies have the same pattern with
different suggestions. No published ontology has this case.

The rest of this record stays as it is, and the text above is kept as written.

**Effect:** the reference check reports a `type_hint` in conflict, which no published ontology
has. It already read an empty list as no limit. Of the 30 published ontologies, `mif-base` has
8 empty lists, and 29 inherit patterns. One of them, `health`, has the same pattern as an
ontology that it extends, `clinical-health-base`, with another suggestion. No tool in this repository suggests entity types from patterns. The published
chains declare 5 paths again with another `description`, and none with another `type_hint`.

**Rationale for amendment:** `mif-base` already uses an empty list for "any entity type", and
the published ontologies already count on inherited patterns. An ontology that only
serves as a base can switch its own patterns off, and one that extends it and sets
`enabled: true` still uses them.
Decided by the owner on 2026-12-29. This replaces the owner's decision of 2026-12-18 to refuse
an empty list, and ADR-024, which is accepted since 2026-12-30, says the same.

### 2026-12-29: links to entities

§4.3 and §10.8.8 spoke only of the concept at an end of a relationship. A relationship can
also lead to an entity (`urn:mif:entity:<type>:<id>`), and the check covers it:

- `to` judges the entity type in the entity's own record like that of a concept, and so does
  `from` for a symmetric relationship.
- An entity that is not found is a target that is not found: always a warning.
- §7.4 now says how an entity is found: by the type and the `id` of a record in
  `.mif/entities/`, or by a concept that describes it (§7.6). A record names no ontology, so
  the ontology of the concept that holds the relationship decides alone.

Still not decided: which one holds when several records or concepts have one identifier, and
whether a short `entity_id`, such as `ram-001`, names the entity as well. The end is then not
judged, and the entity does not count as missing.

**Effect:** the reference check reports links to entities that it passed over before.

**Rationale for amendment:** a link to an entity of the wrong type is the same mistake as one
to a concept of the wrong type. Decided by the owner on 2026-12-29.

### 2026-12-29: several claims on one entity

The amendment above left two points open. They are now decided:

- When several records or concepts of a bundle claim one entity, none of them holds. A tool
  reports the identifier once and does not judge links to it. This is a warning, also in strict
  mode, as `okf_validate.py` already gives one for a concept `id` that is there twice.
- A short `entity_id` together with the `entity_type` names the same entity as the full
  identifier: `entity_type: animal` and `entity_id: ram-001` is
  `urn:mif:entity:animal:ram-001`. The short and the full form in two files are two claims.

An entity is not looked for in linked bundles.

**Effect:** the reference check has the new code `repeated-entity`, and judges links to an
entity that a concept describes with a short `entity_id`.

**Rationale for amendment:** picking one of two claims would hide a mistake in the bundle, and
the examples in this repository write the short form. Decided by the owner on 2026-12-29.

### 2026-12-29: a second conflict on one field

A conflict is reported once, for the ontology where it arises. An ontology that extends that one
can bring a further, different definition of the same field. The text did not say whether that is
reported as well. It is not, while the field is in conflict in an ontology that it names in
`extends`. Once that conflict is settled, the further one is reported if the values still differ.
An ontology in between that states the field gives it a value again, so a conflict with that
value is reported, although the first one stays.

**Effect:** none on the reference check, which already works this way. §4.3 now says it.

**Rationale for amendment:** the field has no value until the first conflict is settled, and how
that is done decides whether a second one is left. Decided by the owner on 2026-12-29.

### 2026-12-31: the roots are written without the underscore

The decision says that the form with the underscore stays the one to write, and names ADR-005.
[ADR-038](ADR-038-base-type-namespaces-without-the-underscore.md) supersedes ADR-005: the form
to write is `semantic`, `episodic` and `procedural`. What this record decides stays as it is:
the two forms of a root mean the same, and a tool treats them as equal. A tool now names a
namespace without the underscore, so the place of a conflict reads
`namespaces.semantic/harbors.type_hint`.

**Effect:** on the reference check, only the spelling of that place. No concept or ontology gets
another result.

**Rationale for amendment:** the folders of a bundle never had the underscore. Decided by the
owner on 2026-12-30.

## Audit

### 2026-12-29

The findings describe the state before this decision.

**Audited revision:** `6a4c58e45d9c64806fd801feaa3a6fd6a1d066dd`

**Status:** Compliant

**Findings:**

| Finding | Files | Reference | Assessment |
|---------|-------|-----------|------------|
| Two cases of trait fields are not decided | `SPECIFICATION.md` | §10.8.6, "This version does not decide two cases" | confirmed; decided by this record |
| The combination of relationships and the inheritance of namespaces are not decided | `SPECIFICATION.md` | §10.8.7, "does not say" | confirmed; decided by this record |
| The base-type roots are written with the underscore | `SPECIFICATION.md` | §10.2, "Base-Type Prefixes" | confirmed; amended by this record |
| `requires` of a trait names MIF fields | `schema/ontology/ontology.schema.json` | `$defs.trait.properties.requires.description` | confirmed |
| `research` and `agriculture` define traits again that `shared-traits` defines, with other fields | `ontologies` repository, `ontologies/*.ontology.yaml` at `478cfc7` | `traits` of each file | confirmed |
| No two ontologies of a published chain define one relationship | `ontologies` repository, `ontologies/*.ontology.yaml` at `478cfc7` | `relationships` of each file | confirmed |
| `okf_validate.py` does not check a concept against its ontology | `SPECIFICATION.md` | §4.3, "The reference validator in this repository does not" | confirmed |
