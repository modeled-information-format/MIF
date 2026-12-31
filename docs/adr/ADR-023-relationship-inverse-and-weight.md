---
title: "`inverse` and `weight` on Relationship Definitions"
description: "An ontology relationship definition and a bundle's relationship-type declaration may state the name of the inverse relationship and a default weight for following it. Both are optional. A type with no declared weight has the weight 1. One order says which declaration of symmetric, inverse, and weight holds."
type: adr
category: architecture
tags:
  - ontology
  - relationships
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
  - ADR-022-ontology-reference-version-latest.md
  - ADR-024-ontology-discovery-strategies.md
  - ADR-027-relationship-validity-window.md
  - ADR-029-ontology-extends-inherits-entity-types.md
  - ADR-030-definitions-of-one-name-in-an-extends-chain.md
---

# ADR-023: `inverse` and `weight` on Relationship Definitions

## Status

Accepted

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

`supersedes` and `relates-to` are core types (§8.2). Published ontologies
define some core types again: `mif-base`, which 11 of the other 29 extend directly,
defines `relates-to`, `supersedes`, and `derived-from`; `engineering-base`
defines `implements`; and `software-security` defines `uses`. Each gives
`from`, `to`, and `symmetric`. A weight in such a definition reaches every
ontology that extends it, so `mif-base` could give those three a weight once.
The other core types are defined by no published ontology, and a bundle's
`.mif/config.yaml` is the one place where a weight for them can be declared.

### Current Limitations

1. **An ontology cannot name an inverse**, although the specification defines
   how an inverse maps to a token (§8.1.1).
2. **No place holds a type's default weight.** `strength` belongs to one
   relationship, not to its type.
3. **The two declaration forms differ.** What a bundle can say about a type, an
   ontology cannot.
4. **The two forms name types differently.** A bundle declares a PascalCase
   `name`, with a `namespace` for a custom type. An ontology uses a key with
   no prefix, and the schema sets no form for it: of the 30 published
   ontologies, 14 have keys with an underscore, such as `part_of` (34 keys
   in all). Nothing says when the two
   are the same type.
5. **No stated value for a type without a weight**, so tools differ even when
   nothing is declared.
6. **No order between the declarations.** A bundle declaration and an ontology
   definition can both state `symmetric`, and under this proposal `inverse` and
   `weight` too. An ontology can extend several others (`extends` is a list),
   which can define the same key. Nothing says which statement holds.

## Decision Drivers

### Primary Decision Drivers

1. **One meaning for both declaration forms.** A type says the same things
   wherever it is declared.
2. **Backward compatibility.** A definition or declaration that is valid today
   and has neither new field stays valid, with the same meaning. The decision
   does not meet this driver in full: the Consequences name two cases in
   which validity or meaning changes (Negative 5, Neutral 1).
3. **A defined result.** Two tools that read the same bundle and ontology
   arrive at the same weights and the same inverse names, when nothing is
   declared and when declarations disagree.
4. **No implementation that conforms today stops conforming in the 1.x line.**
   A rule about something that exists today is a SHOULD (`CONTRIBUTING.md`,
   "Backward Compatibility").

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
- Additive for an ontology and a bundle that have neither field. With nothing
  declared, every type weighs the same, which is what the specification says
  today by saying nothing.

**Disadvantages**:

- A default weight is a judgment, and will not suit every use.
- A core type gets a weight other than 1 only where a bundle declares one, or
  an ontology that defines the type does. Published ontologies define five of
  the nine core types. For the other four (`conflicts-with`, `part-of`,
  `created`, `mentioned-in`), bundles that want the same weights each declare
  them.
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
| `inverse` | String | The name of the same relationship read from its target. Written as the keys of the ontology are written, with no prefix |
| `weight` | Number, 0 to 1 | How much following a relationship of this type is worth by default, against other types |

A declaration in a bundle's `.mif/config.yaml` keeps its `inverse` and MAY have
the same `weight`.

**The same type.** A bundle declaration and an ontology definition are the
same type when they give the same type token:

- The token of an ontology definition is its key, as written. Nothing is
  mapped: `part_of` and `part-of` are two tokens.
- The token of a bundle declaration is its `name`, mapped by §8.1.1: rule 1,
  and rule 2 when it has a `namespace`.
- A declaration with a `namespace` gives `<namespace>:<token>`. It therefore
  never equals an ontology key, which has no prefix, and never equals a core
  type.
- A declaration without a `namespace` names the core type or the
  ontology-defined type that has the same token: `RealizedBy` names
  `realized-by`. Today such a declaration only documents a core type. This
  decision lets it also name a type that an ontology defines.
- A key with an underscore is therefore named by no bundle declaration,
  because §8.1.1 gives only kebab-case tokens: `PartOf` gives `part-of`, the
  core type, and never `part_of`. Nor can a valid concept carry such a
  token: the pattern of a relationship's `type` in the concept schema, which
  §8.1.1 quotes, allows no underscore. So a definition under such a key is
  reached by no relationship of a valid concept, and its `from`, `to`,
  `symmetric`, `inverse`, and `weight` apply to nothing. A concept that
  writes `part-of` names the core type. A validator SHOULD report an ontology
  key that the pattern of `type` does not allow. A relationship key is
  written in kebab-case, as the pattern of `type` has it, and the keys with
  an underscore are renamed in the ontologies. Tools map nothing.
- Two `inverse` values are compared as tokens: the bundle's PascalCase
  `inverse` is mapped by §8.1.1 rule 3, and the ontology's is a token already.

**Which declaration holds.** A core type is symmetric or not, and has the
inverse, that the table in §8.2 gives it. No declaration changes that: the
bundle schema says today that the registration of the core types is fixed
whatever a bundle declares, and this decision keeps it so, also for an
ontology that defines a core type, as `mif-base` defines `supersedes`. A
validator SHOULD report a bundle declaration or an ontology definition of a
core type that states a `symmetric` or an `inverse` other than that of the
table.

For everything else, which is the `weight` of any type and the `symmetric`
and `inverse` of a type that is not a core type, a consumer takes each field
on its own from the first of these that states it. A field is stated where it
is written. The default of `false` that both schemas give `symmetric` is not
a statement.

1. The bundle declaration of the same type.
2. The definition of the same type in the ontology that the declaring
   concept references (§4.3), and then in the ontologies that it extends, as
   "Extended ontologies" below orders them. The declaring concept is the one
   whose `relationships` holds the relationship. Its ontology governs from
   whichever end the relationship is crossed, so a walk that comes in from
   the target takes the same fields as one that goes out from the source. The
   ontology of the target has no part in it.
3. Otherwise the type is not symmetric, it has no inverse name, and its weight
   is 1.

`symmetric` is settled first. A type that is symmetric by this order is its
own inverse (§8.1.1, rule 3): its inverse name is its own token, whatever any
declaration states as `inverse`. So an ontology type with `symmetric: true`
and no `inverse` has itself as its inverse, also where a bundle declaration of
the same type states only a `weight`.

**Extended ontologies.** `extends` is a list, and an extended ontology may
extend others. For one field of one key, step 2 looks at every ontology that
states it: the referenced ontology and all that it extends, directly or
through others.

- A statement in an ontology comes before a statement in an ontology that it
  extends, directly or through others. This leaves the statements that no
  other statement comes before.
- Where one is left, or all that are left give the same value, that value
  holds.
- Where they give different values, the field is in conflict. A validator
  SHOULD report it. A consumer treats the field as not stated in step 2 and
  goes on to step 3. This is the rule of §10.8.6 for a field that two
  independent traits define: an error to report, and no silent choice.
- The order of the `extends` list has no meaning here.

`scripts/validate-ontologies.py` resolves an entity type across `extends` in
another way: the ontology's own definition first, and among the extended
ontologies the one that is listed last, with no report. This decision does not
copy that for relationship fields. [ADR-029](ADR-029-ontology-extends-inherits-entity-types.md),
accepted after this was written, gives the order of the list a meaning for entity types: a
type read later replaces an earlier one whole. For a relationship field, a silent choice
between two parents would hide that they disagree, so a conflict is reported instead.
[ADR-030](ADR-030-definitions-of-one-name-in-an-extends-chain.md), accepted after this was written,
puts the four rules above into effect for every field of a relationship, so also for `from`
and `to` (SPECIFICATION.md §10.8.7). Two descriptions that differ are not reported. What this record adds is `inverse` and
`weight` themselves, and the place of a bundle declaration before the ontologies.

**Rules.**

- An absent `weight` is 1. With no weight declared anywhere, every type weighs
  the same, and a consumer ranks as one that ignores weights does.
- A consumer that ranks or orders by relationship type SHOULD use the declared
  weights, and SHOULD NOT replace a declared weight with a table of its own
  unless its user asks for that.
- `weight` is about the type and `strength` about one relationship. A consumer
  that uses both SHOULD multiply them. An absent `strength` counts as 1 in this
  product. `weight` is no confidence, and a
  consumer SHOULD NOT read it as one.
- `symmetric: true` and an `inverse` other than the type itself contradict each
  other, in one declaration or between the two that hold for one type. A
  validator SHOULD report it. A consumer SHOULD follow `symmetric`, as the
  order above has it.
- An `inverse` is a name for display and for reading a relationship from its
  target. It need not be defined as a type. A consumer SHOULD NOT write an
  inverse relationship into a concept. It is derived from the one that is
  authored.
- To follow a relationship from its target, a discovery strategy states a
  direction (ADR-024). It does not name the inverse.
- This decision adds no MUST. `symmetric` and a bundle's `inverse` exist
  today, and today's text puts no requirement on a consumer that shows a
  declared inverse for a symmetric type, or that writes inverse relationships.
  A MUST would make such a consumer stop conforming in a minor version. The
  rules on following `symmetric` and on writing an inverse are proposed as a
  MUST and a MUST NOT for the next major version.

### In Markdown

```yaml
# An ontology
relationships:
  realized-by:
    description: "A decision is realized by a downstream artifact"
    from: [decision-record]
    to: [design-spec]
    inverse: realizes         # no weight: it keeps 1, the most there is
  depends-on:
    description: "An artifact depends on another"
    from: [design-spec]
    to: [design-spec]
    weight: 0.6               # counts for less than `realized-by`
```

A weight is at most 1, and a type with no weight has 1. So a weight can only
put a type below those that declare none. An author who wants one type to
stand out leaves it at 1 and lowers the others, as here.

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
  - name: RealizedBy          # the ontology's `realized-by`: overrides its 1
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
    "inverse": "realizes"
  },
  "depends-on": {
    "@id": "mif:relationship/depends-on",
    "@type": "mif:Relationship",
    "name": "depends-on",
    "weight": 0.6
  }
}
```

The ontology context gains `inverse` (`mif:inverseType`) and `weight`
(`mif:defaultWeight`). `inverse` stays a plain string in the
projection, because it is a name and need not be a defined type.

A bundle's `.mif/config.yaml` has no JSON-LD projection, so the `weight` of a
bundle declaration appears in Markdown tooling only.

### Decided by the owner on 2026-12-18

Review of this record raised these questions. The owner of the specification
answered each on 2026-12-18, and accepted the record on 2026-12-30 for MIF 1.9.0.

1. Weight when nothing is declared: 1 for every type. The specification fixes no weights for the core types. Kept on 2026-12-18 after review showed what follows from it: a declared weight can only lower a type. The example and the Consequences say so.
2. Relationship keys with an underscore: renamed to kebab-case in the ontologies. Not mapped by tools, and not only reported.
3. Two extended ontologies that state a field differently: the field counts as not stated, and a validator reports it. The order of `extends` decides nothing.
4. Weights in `mif-base`: none are proposed. This record makes them possible; numbers need evidence from retrieval and are a later change.
5. Version: the next minor version, with the change named under "Changed" in the changelog. Not held for a major version. Version 1.6.0 was released without it, so this now means a minor version after the record is accepted.

## Consequences

### Positive

1. Tools label both ends of a relationship alike.
2. An ontology author can say which relationships matter less, and by that
   which matter most: the ones left at 1.
3. Two tools that read the same bundle and ontology arrive at the same
   weights, also when none is declared.

### Negative

1. A weight that was chosen for one use may be wrong for another. It is a
   default, and a tool may override it when its user asks. And a weight can
   only lower: a type cannot be raised above one that declares nothing. An
   ontology that gives one type `weight: 0.9` and the others none has put it
   below all of them.
2. A core type has the weight 1 unless a bundle, or an ontology that defines
   the type, declares another. For the three core types that `mif-base`
   defines, one weight there serves every ontology that extends it;
   `engineering-base` and `software-security` can do the same for
   `implements` and `uses`. For the four that no published ontology defines,
   bundles that want one to count for more each say so. This is the
   repetition that Option 2 has for every type, kept here for those four (see
   Option 4).
3. The 34 relationship keys with an underscore, in 14 of the 30 published
   ontologies, are renamed to kebab-case. Nothing that works today breaks by
   it, because no valid concept can name such a key today. One needs another
   name than its own in kebab-case: `part_of` of `regenerative-agriculture`
   would become `part-of`, which is a core type.
4. The bundle declaration refuses unknown fields. A validator that uses a
   released copy of `relationship-types-config.schema.json` refuses a
   configuration that has `weight`, until it takes the new schema.
5. An ontology relationship definition accepts unknown keys today, so an
   ontology may already hold an `inverse` or a `weight` there in another form,
   such as a weight above 1, and be valid. Once the schema defines the two
   keys, such an ontology fails validation, with no change on its side. No
   ontology was checked for either key.

### Neutral

1. The decision adds no MUST, and a definition or declaration that has
   neither new field stays valid, with the meaning it has. On that basis it
   is proposed for a minor version of the specification, with a schema mirror
   of its own (ADR-016). Released mirrors are not edited. The change is not
   only an addition, in two ways. The ontology schema begins to check two keys
   that it leaves open today (Negative 5). And a bundle declaration without a
   `namespace` whose token is no core type has no effect today, while under
   this decision it names the ontology-defined type of that token and
   overrides its `symmetric`, `inverse`, and `weight`. `CONTRIBUTING.md` ("Backward Compatibility") asks a major version for a
   breaking change. The owner of the specification decided on 2026-12-18 that it goes into a
   minor version, after the record is accepted, named under "Changed" in the changelog.

## Decision Outcome

Implemented for MIF 1.9.0. Two points of the list are not in this repository: the keys with an
underscore are renamed in `ontologies` (issue #156 there), and `mif-rs` follows when it moves to
1.9.0. The change touches:

- `schema/ontology/ontology.schema.json`: `$defs.relationship.properties`
- `schema/ontology/ontology.context.jsonld`: two terms
- `schema/relationship-types-config.schema.json`:
  `$defs.RelationshipTypeDeclaration.properties.weight`, and the descriptions
  of the schema and of `RelationshipTypeDeclaration`, which say that a
  declaration without a `namespace` documents a core type
- `scripts/yaml2jsonld.py`: `transform_relationship`, which copies a fixed list
  of fields and would drop the two new ones
- `scripts/validate-ontologies.py`: the report for `symmetric: true` with
  another `inverse`; the report for a field in conflict between extended
  ontologies; the report for a relationship key that the pattern of a
  relationship's `type` does not allow; and the report for a definition of a
  core type whose `symmetric` or `inverse` is not that of §8.2
- The `ontologies` repository: the 34 relationship keys with an underscore,
  renamed to kebab-case, and `part_of` of `regenerative-agriculture` to a
  name that is not the core type `part-of`
- `scripts/okf_validate.py`: the report for `symmetric: true` with another
  `inverse` in a bundle declaration, which it does not check today; and the
  report for a bundle declaration of a core type whose `symmetric` or
  `inverse` is not that of §8.2
- `scripts/okf_validate.py`: `_kebab`, which turns an underscore into a hyphen, while
  the text above says that tools map nothing
- `mif-rs`, `crates/mif-ontology`: it resolves relationships across `extends` with a later
  one replacing an earlier one
- `SPECIFICATION.md` §8.1, §8.1.1 (the rule for the same type), §8.2 (the
  default weight of 1, and the order of declarations), and §10.8 (the order
  among extended ontologies)
- `docs/SCHEMA-REFERENCE.md`: the table under "Relationship Definition", which
  lists four fields
- `VERSION.json`: `schemas.ontology`, and the list under "Schema Evolution" in
  `schema/ontology/README.md`, which asks for both on a change of the ontology
  schema
- `CHANGELOG.md`: an entry under "Added", and one under "Changed" for the two
  keys that the ontology schema begins to check

### What later records changed

Written before 1.7.0, this record does not fit the current specification in these places. The
specification holds:

- The JSON-LD above shows `mif:relationship/<name>`. Since ADR-034, the `@id` is the address of the
  ontology, such as `https://mif-spec.dev/ns/ontology/<id>/relationship/<name>`.
- ADR-030 already has the order among extended ontologies and the report of a conflict, for every
  field. It is an error, as for the other fields. All other reports of this record are warnings,
  also in strict mode, so that they make nothing invalid.
- `phrases` (ADR-037) holds words for a search in both directions, and `inverse` one name for display.
  Neither replaces the other.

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

**Status:** Compliant

**Findings:**

| Finding | Files | Reference | Assessment |
|---------|-------|-----------|------------|
| An ontology relationship definition has `description`, `from`, `to`, and `symmetric`, and no `inverse` or `weight` | `schema/ontology/ontology.schema.json` | `$defs.relationship.properties` | confirmed |
| An ontology relationship definition does not refuse unknown keys | `schema/ontology/ontology.schema.json` | `$defs.relationship`, which has no `additionalProperties` | confirmed |
| A bundle declaration has `inverse` and no `weight`, and refuses unknown fields | `schema/relationship-types-config.schema.json` | `$defs.RelationshipTypeDeclaration` | confirmed |
| A declaration with a `namespace` is a custom type with the token `namespace:name`; one without documents a core type | `schema/relationship-types-config.schema.json` | `$defs.RelationshipTypeDeclaration.description` | confirmed |
| The validator registers only declarations that have a `namespace`, and skips the others | `scripts/okf_validate.py` | `_custom_relationship_type_registry` | confirmed |
| The nine core types are listed with their inverses and with whether each is symmetric, and with no weight | `SPECIFICATION.md` | §8.2, the table | confirmed |
| A symmetric type is its own inverse | `SPECIFICATION.md` | §8.1.1, rule 3, the last sentence | confirmed |
| The bundle schema says that the registration of the core types is fixed whatever a bundle declares | `schema/relationship-types-config.schema.json` | the description of one declared type, under `relationship_types.items` | confirmed |
| Of the nine core types, published ontologies define five (`relates-to`, `supersedes`, `derived-from`, `implements`, `uses`) and not `conflicts-with`, `part-of`, `created`, or `mentioned-in` | `SPECIFICATION.md`; `ontologies` repository, `ontologies/*.ontology.yaml` at `ae6865c` | §8.2; the keys of `relationships` of each file | confirmed |
| `symmetric` has the default `false` in both declaration forms | `schema/ontology/ontology.schema.json`; `schema/relationship-types-config.schema.json` | `$defs.relationship.properties.symmetric`; `$defs.RelationshipTypeDeclaration.properties.symmetric` | confirmed |
| `BreedsWith` in namespace `farm` is declared with `symmetric: false` | `SPECIFICATION.md` | §8.1 and §8.3, the examples | confirmed |
| The projection script copies `description`, `from`, `to`, and `symmetric` of a relationship, and no other field | `scripts/yaml2jsonld.py` | `transform_relationship` | confirmed |
| Published ontologies define core types again: `mif-base` defines `relates-to`, `supersedes`, and `derived-from`, each with empty `from` and `to` and a `symmetric`; `engineering-base` defines `implements`; `software-security` defines `uses` | `ontologies` repository, `ontologies/*.ontology.yaml` at `ae6865c` | `relationships` of each file | confirmed |
| Of the other 29 published ontologies, 11 name `mif-base` in `extends` | `ontologies` repository, `ontologies/*.ontology.yaml` at `ae6865c` | `ontology.extends` of each file | confirmed |
| The `type` of a relationship in a concept allows lower-case letters, digits, and `-`, with one optional prefix, and no underscore | `schema/mif.schema.json` | `$defs.Relationship.properties.type.pattern` | confirmed |
| Of 30 published ontologies, 14 have relationship keys with an underscore, 34 keys in all; the schema sets no pattern for the key | `ontologies` repository, `ontologies/*.ontology.yaml` at `ae6865c`; `schema/ontology/ontology.schema.json` | the keys of `relationships`; `properties.relationships` | confirmed |
| An ontology may extend others: `extends` is an array, described as inheriting traits and relationships, with no order stated | `schema/ontology/ontology.schema.json` | `properties.ontology.properties.extends` | confirmed |
| The ontology validator resolves entity types across `extends` with the ontology's own definition first and, among extended ontologies, the one listed last; it reports no conflict | `scripts/validate-ontologies.py` | `visible_types` | confirmed |
| A field that two independent traits define is an error at composition time | `SPECIFICATION.md` | §10.8.6, "Conflict Resolution Strategy" | confirmed |
| The bundle validator does not enforce `inverse` or `symmetric` | `scripts/okf_validate.py` | the module docstring, item 8 | confirmed |
| The schema reference lists `description`, `from`, `to`, and `symmetric` for a relationship definition | `docs/SCHEMA-REFERENCE.md` | "Relationship Definition" | confirmed |
| A change of the ontology schema asks for a new `schemas.ontology` in `VERSION.json` and an entry in `CHANGELOG.md` | `schema/ontology/README.md` | "Schema Evolution" | confirmed |
| Breaking changes require a major version | `CONTRIBUTING.md` | "Backward Compatibility" | confirmed |
| The mapping of an inverse to a token is specified | `SPECIFICATION.md` | §8.1.1, rule 3 | confirmed |
| A relationship's own `strength` is from 0 to 1 | `schema/mif.schema.json` | `$defs.Relationship.properties.strength` | confirmed |

**Summary:** The findings describe the state before this decision.

**Action Required:** None.
