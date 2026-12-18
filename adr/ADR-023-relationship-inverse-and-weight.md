---
title: "`inverse` and `weight` on Relationship Definitions"
description: "An ontology relationship definition and a bundle's relationship-type declaration may state the name of the inverse relationship and a default weight for following it. Both are optional. A type with no declared weight has the weight 1."
type: adr
category: architecture
tags:
  - ontology
  - relationships
  - schema
status: proposed
created: 2026-12-17
updated: 2026-12-18
author: MIF Maintainers
project: MIF
technologies:
  - json-schema
audience:
  - developers
  - architects
related:
  - ADR-018-ontology-corpus-dedicated-repository-and-serving.md
  - ADR-022-ontology-reference-version-latest.md
  - ADR-024-ontology-discovery-strategies.md
  - ADR-027-relationship-validity-window.md
---

# ADR-023: `inverse` and `weight` on Relationship Definitions

## Status

Proposed

## Context

### Background and Problem Statement

A bundle's `.mif/config.yaml` can name the inverse of a relationship type
(`SPECIFICATION.md` §8.1). An ontology cannot: its relationship definitions
hold `description`, `from`, `to`, and `symmetric`. An ontology that defines
`realized-by` has no way to say that the same edge, read from the other end, is
`realizes`.

A tool that walks relationships in both directions needs that name to label
what it shows. It also needs to know which types are worth following. A
replacement (`supersedes`) says much about a concept; a general link
(`relates-to`) says little. No place holds such a number, and the
specification does not say what a type is worth when none is given. Each tool
makes up its own numbers, so two tools rank the same bundle differently.

`supersedes` and `relates-to` are core types (§8.2). No ontology defines them,
so an ontology cannot give them a weight. A bundle can name a core type in its
`.mif/config.yaml`, and that is the one place where a weight for a core type
can be declared.

### Current Limitations

1. **An ontology cannot name an inverse**, although the specification defines
   how an inverse maps to a token (§8.1.1).
2. **No place holds a type's default weight.** `strength` belongs to one
   relationship, not to its type.
3. **The two declaration forms differ.** What a bundle can say about a type, an
   ontology cannot.
4. **The two forms name types differently.** A bundle declares a PascalCase
   `name`, with a `namespace` for a custom type. An ontology uses a kebab-case
   key with no prefix. Nothing says when the two are the same type.
5. **No stated value for a type without a weight**, so tools differ even when
   nothing is declared.

## Decision Drivers

### Primary Decision Drivers

1. **One meaning for both declaration forms.** A type says the same things
   wherever it is declared.
2. **Backward compatibility.** Every definition that is valid today stays valid,
   with the same meaning.
3. **A defined result when nothing is declared.** Two tools that read the same
   bundle and ontology arrive at the same weights.

### Secondary Decision Drivers

1. **No change to concepts.** Neither field is written into a concept.

## Considered Options

### Option 1: Leave both to each tool

**Description**: Change nothing. Tools keep tables of inverses and weights of
their own.

**Advantages**:

- No schema change.

**Disadvantages**:

- Two tools label and rank the same bundle differently.
- An ontology author cannot influence either.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Medium. Tables drift apart.

### Option 2: Say it in the bundle configuration only

**Description**: Add `weight` to the declaration in `.mif/config.yaml`, and
leave ontologies as they are.

**Advantages**:

- One schema changes.

**Disadvantages**:

- Every bundle repeats what its ontology knows.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Medium. Copies of the same declaration disagree in time.

### Option 3: Both fields, in both places (chosen)

**Description**: Add optional `inverse` and `weight` to the ontology
relationship definition, and optional `weight` to the bundle declaration. A
type with no declared weight has the weight 1. The two forms are the same type
when they give the same type token (§8.1.1).

**Advantages**:

- The ontology author says it once, and a bundle can still override it.
- Additive. With nothing declared, every type weighs the same, which is what
  the specification says today by saying nothing.

**Disadvantages**:

- A default weight is a judgment, and will not suit every use.
- A core type gets a weight other than 1 only where a bundle declares one, so
  bundles that want the same weights for core types each declare them.
- A bundle declaration without a `namespace` today only documents a core type.
  It would also be able to name a type that an ontology defines.

**Risk Assessment**:

- **Technical Risk**: Low. Two optional properties.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low. A tool that ignores them behaves as before.

### Option 4: Default weights for the core types, in the specification

**Description**: As Option 3, and the specification also gives each of the nine
core types (§8.2) a weight, for example a high one for `supersedes` and a low
one for `relates-to`.

**Advantages**:

- A bundle that uses only core types is ranked alike by every tool, with
  nothing declared.
- No bundle repeats weights for core types.

**Disadvantages**:

- The specification would fix nine numbers with no data to choose them by.
- Every existing bundle would be ranked differently by a tool that adopts the
  release, though nothing in the bundle changed.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Medium. The numbers need evidence and agreement.
- **Ecosystem Risk**: Medium. Ranking changes for bundles that did not ask
  for it.

Not chosen. Option 3 with a stated default of 1 gives the same result in every
tool without picking the numbers. Core weights can be added later within the
rules of this decision: they would replace the default of 1 for those nine
types.

### Option 5: Match a namespaced bundle declaration to an ontology key

**Description**: As Option 3, but treat a bundle declaration with a `namespace`
as the same type as an ontology key when the names agree, ignoring the prefix,
so that `docs` + `RealizedBy` overrides `realized-by`.

**Advantages**:

- The bundle schema's meaning of a declaration without a `namespace` does not
  change.

**Disadvantages**:

- The declared type's token is `docs:realized-by` (§8.1.1), and the type that
  concepts carry is `realized-by`. Two different tokens would count as one
  type, against the mapping that the specification already has.

**Risk Assessment**:

- **Technical Risk**: Medium. A second matching rule beside §8.1.1.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Medium. Tools that compare tokens would disagree with
  tools that compare names.

Not chosen.

## Decision

An ontology relationship definition MAY have:

| Field | Type | Meaning |
| --- | --- | --- |
| `inverse` | String | The name of the same relationship read from its target. Written as the definition's own key is written: a kebab-case token with no prefix |
| `weight` | Number, 0 to 1 | How much following a relationship of this type is worth by default, against other types |

A declaration in a bundle's `.mif/config.yaml` keeps its `inverse` and MAY have
the same `weight`.

**The same type.** A bundle declaration and an ontology definition are the
same type when they give the same type token:

- The token of an ontology definition is its key, as written.
- The token of a bundle declaration is its `name`, mapped by §8.1.1: rule 1,
  and rule 2 when it has a `namespace`.
- A declaration with a `namespace` gives `<namespace>:<token>`. It therefore
  never equals an ontology key, which has no prefix, and never equals a core
  type.
- A declaration without a `namespace` names the core type or the
  ontology-defined type that has the same token: `RealizedBy` names
  `realized-by`. Today such a declaration only documents a core type. This
  decision lets it also name a type that an ontology defines.
- Two `inverse` values are compared as tokens: the bundle's PascalCase
  `inverse` is mapped by §8.1.1 rule 3, and the ontology's is a token already.

**Which declaration holds.** For one relationship in a concept, a consumer
takes `inverse` and `weight`, each on its own, from the first of these that
states the field:

1. The bundle declaration of the same type.
2. The definition of the same type in the ontology that the concept references
   (§4.3), or in an ontology that this one extends.
3. For `inverse` of a core type: the table in §8.2.
4. Otherwise the type has no inverse name, and its weight is 1.

**Rules.**

- An absent `weight` is 1. With no weight declared anywhere, every type weighs
  the same, and a consumer ranks as one that ignores weights does.
- A consumer that ranks or orders by relationship type SHOULD use the declared
  weights, and SHOULD NOT replace a declared weight with a table of its own
  unless its user asks for that.
- `weight` is about the type and `strength` about one relationship. A consumer
  that uses both SHOULD multiply them. `weight` MUST NOT be read as confidence.
- `symmetric: true` and an `inverse` other than the type itself contradict each
  other. A validator SHOULD report it, and a consumer MUST follow `symmetric`.
- An `inverse` is a name for display and for reading a relationship from its
  target. It need not be defined as a type. A consumer MUST NOT write an
  inverse relationship into a concept. It is derived from the one that is
  authored.
- To follow a relationship from its target, a discovery strategy states a
  direction (ADR-024). It does not name the inverse.

### In Markdown

```yaml
# An ontology
relationships:
  realized-by:
    description: "A decision is realized by a downstream artifact"
    from: [decision-record]
    to: [design-spec]
    inverse: realizes
    weight: 0.9
```

```yaml
# .mif/config.yaml
relationship_types:
  - name: BreedsWith
    namespace: farm
    symmetric: false
    weight: 0.6
  - name: Supersedes          # a core type: no namespace
    inverse: SupersededBy
    weight: 1.0
  - name: RelatesTo           # a core type
    symmetric: true
    weight: 0.3
  - name: RealizedBy          # the ontology's `realized-by`: overrides its 0.9
    weight: 0.5
```

`BreedsWith` is the custom type of §8.1 and §8.3, with a weight added. Its
token is `farm:breeds-with`.

### In JSON-LD

```json
"relationships": {
  "realized-by": {
    "@id": "mif:relationship/realized-by",
    "@type": "mif:Relationship",
    "name": "realized-by",
    "inverse": "realizes",
    "weight": 0.9
  }
}
```

The ontology context gains `inverse` (`mif:inverseType`) and `weight`
(`mif:defaultWeight`, `xsd:decimal`). `inverse` stays a plain string in the
projection, because it is a name and need not be a defined type.

A bundle's `.mif/config.yaml` has no JSON-LD projection, so the `weight` of a
bundle declaration appears in Markdown tooling only.

## Consequences

### Positive

1. Tools label both ends of a relationship alike.
2. An ontology author can say which relationships matter.
3. Two tools that read the same bundle and ontology arrive at the same
   weights, also when none is declared.

### Negative

1. A weight that was chosen for one use may be wrong for another. It is a
   default, and a tool may override it when its user asks.
2. A core type has the weight 1 unless a bundle declares another. Bundles that
   want `supersedes` to count for more than `relates-to` each say so. This is
   the repetition that Option 2 has for every type, kept here for the nine
   core types only (see Option 4).
3. The bundle declaration refuses unknown fields. A validator that uses a
   released copy of `relationship-types-config.schema.json` refuses a
   configuration that has `weight`, until it takes the new schema.

### Neutral

1. The change is additive, so the specification's minor version rises, with a
   schema mirror of its own (ADR-016). Released mirrors are not edited.

## Decision Outcome

Not implemented. If accepted, the change touches:

- `schema/ontology/ontology.schema.json`: `$defs.relationship.properties`
- `schema/ontology/ontology.context.jsonld`: two terms
- `schema/relationship-types-config.schema.json`:
  `$defs.RelationshipTypeDeclaration.properties.weight`, and the descriptions
  of the schema and of `RelationshipTypeDeclaration`, which say that a
  declaration without a `namespace` documents a core type
- `scripts/yaml2jsonld.py`: `transform_relationship`, which copies a fixed list
  of fields and would drop the two new ones
- `SPECIFICATION.md` §8.1, §8.1.1 (the rule for the same type), §8.2 (the
  default weight of 1), and §10.8

## Related Decisions

- [ADR-018: Ontology Corpus: Dedicated Repository, Flat Layout, and Versioned Serving](ADR-018-ontology-corpus-dedicated-repository-and-serving.md)
- [ADR-022: `latest` as the Version of an Ontology Reference](ADR-022-ontology-reference-version-latest.md)
- [ADR-024: Discovery Strategies in an Ontology](ADR-024-ontology-discovery-strategies.md): a strategy follows a relationship from its target by stating a direction, not by naming the inverse.
- [ADR-027: Validity of a Relationship, in its `metadata`](ADR-027-relationship-validity-window.md)

## Links

- `SPECIFICATION.md`, at the sections named above.

## More Information

- **Date:** 2026-12-17
- **Related ADRs:** ADR-018, ADR-022, ADR-024, ADR-027.

## Audit

### 2026-12-18

**Audited revision:** `106f55c37c25aaf5da41ca7cc5b2619a6c903b3b`

**Status:** Pending

**Findings:**

| Finding | Files | Reference | Assessment |
|---------|-------|-----------|------------|
| An ontology relationship definition has `description`, `from`, `to`, and `symmetric`, and no `inverse` or `weight` | `schema/ontology/ontology.schema.json` | `$defs.relationship.properties` | confirmed |
| A bundle declaration has `inverse` and no `weight`, and refuses unknown fields | `schema/relationship-types-config.schema.json` | `$defs.RelationshipTypeDeclaration` | confirmed |
| A declaration with a `namespace` is a custom type with the token `namespace:name`; one without documents a core type | `schema/relationship-types-config.schema.json` | `$defs.RelationshipTypeDeclaration.description` | confirmed |
| The validator registers only declarations that have a `namespace`, and skips the others | `scripts/okf_validate.py` | `_custom_relationship_type_registry` | confirmed |
| The nine core types and their inverses are listed, with no weight | `SPECIFICATION.md` | §8.2, the table | confirmed |
| `BreedsWith` in namespace `farm` is declared with `symmetric: false` | `SPECIFICATION.md` | §8.1 and §8.3, the examples | confirmed |
| The projection script copies `description`, `from`, `to`, and `symmetric` of a relationship, and no other field | `scripts/yaml2jsonld.py` | `transform_relationship` | confirmed |
| An ontology may extend others | `schema/ontology/ontology.schema.json` | `properties.ontology.properties.extends` | confirmed |
| The mapping of an inverse to a token is specified | `SPECIFICATION.md` | §8.1.1, rule 3 | confirmed |
| A relationship's own `strength` is from 0 to 1 | `schema/mif.schema.json` | `$defs.Relationship.properties.strength` | confirmed |

**Summary:** The findings describe the state that the proposal would change.
None of the proposal is implemented.

**Action Required:** Accept or reject the proposal.
