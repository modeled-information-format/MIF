---
title: "A Conformance Level for Every Concept Field"
description: "Ten parts of a concept have no stated conformance level: title, modified, tags, aliases, ontology, entity, properties, core provenance, a relationship's strength and metadata, and document references. This decision gives each one, and lists the level of every concept field."
type: adr
category: architecture
tags:
  - conformance
  - specification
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
  - ADR-006-entitydata-vs-entityreference.md
  - ADR-013-provenance-lightweight-core-optional-prov-layer.md
  - ADR-014-document-reference-not-embed.md
---

# ADR-025: A Conformance Level for Every Concept Field

## Status

Proposed

## Context

### Background and Problem Statement

The conformance levels (`SPECIFICATION.md` §13) tell an implementation what it
must support to call itself Level 1, 2, or 3. They name entity references,
relationship types, timestamps, citations, and more. Ten parts of a concept are
named at no level: `title`, `modified`, `tags`, `aliases`, `ontology`,
`entity`, `properties`, the six fields of the `provenance` core, a
relationship's `strength` and `metadata`, and `documents`.

A Level 2 tool may thus drop a concept's `ontology` and still be right, though
§4.1 calls the field RECOMMENDED. An author cannot tell which tools will keep
it.

The table of §4.1 is incomplete as well. The schema defines `title`,
`aliases`, `entity`, `documents`, and `properties` as concept properties, and
the table has no row for any of them.

### Current Limitations

1. **Ten parts have no level.**
2. **Level 3 names the optional provenance layer** and no level names the core
   that it builds on.
3. **Five concept properties have no row in §4.1.**
4. **Nothing says what a tool does with a field above its level**, so a tool
   may drop it without a word.
5. **Tools guess**, and their guesses differ.

## Decision Drivers

### Primary Decision Drivers

1. **Every field has a level.**
2. **No conforming concept stops conforming.** Levels are about implementations.
3. **No implementation that conforms to the text of today stops conforming in
   a minor release.**

### Secondary Decision Drivers

1. **Follow the grading of §4.1 and §5.2**: a field that they call RECOMMENDED
   belongs to Level 2.

## Considered Options

### Option 1: Leave it open

**Description**: Each tool states what it supports.

**Advantages**:

- No change.

**Disadvantages**:

- "Level 2" does not say what a tool keeps.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Medium.

### Option 2: Put all of them at Level 3

**Description**: The highest level takes whatever has no place.

**Advantages**:

- No Level 2 tool has to change.

**Disadvantages**:

- Level 2 tools may drop `ontology`, which §4.1 recommends.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Medium.

### Option 3: Place each by what §4.1 says of it (chosen)

**Description**: Those that are RECOMMENDED, or that other Level 2 features
need, go to Level 2, and the one that points outside the bundle to Level 3. A
tool SHOULD keep or report a field above its level.

**Advantages**:

- Levels and field table agree.

**Disadvantages**:

- A tool that claims Level 2 and drops one of the fields placed there has to
  change or to claim less.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low to medium.

### Option 4: As Option 3, and a tool MUST keep or report every field now

**Description**: The same placement. In addition, an implementation at any
level MUST keep, or report, a field that it does not support, from the release
that carries this decision.

**Advantages**:

- No tool drops a field silently.

**Disadvantages**:

- A new MUST for every Level 1 and Level 2 implementation. One that conforms
  today and drops a field would stop conforming, which `CONTRIBUTING.md`
  ("Backward Compatibility") allows in a major version only.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: High. It waits for a major version.
- **Ecosystem Risk**: Medium.

Not chosen for the 1.x line. The rule is a SHOULD here, and is proposed as a
MUST for the next major version.

### Option 5: `properties` at Level 3

**Description**: As Option 3, with first-class `properties` at Level 3 and not
at Level 2. A third place would be Level 1, which the schema's description of
the field hints at; that would add a requirement to §13.1, which is REQUIRED
for conformance, and is not proposed.

**Advantages**:

- Fewer tools that claim Level 2 have to change.

**Disadvantages**:

- `properties` holds plain literal values of the concept itself. Keeping them
  needs nothing that a Level 2 tool lacks, and a Level 2 tool that drops them
  loses facts that have no other place.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low to medium.

Not chosen.

## Decision

### Fields that get a level

| Part | Level | Why |
| --- | --- | --- |
| `title` | 2 | RECOMMENDED in §5.2 and in Appendix A |
| `modified` | 2 | RECOMMENDED in §4.1. §13.2 names "timestamps" and does not say which |
| `tags` | 2 | Classification, as `namespace` is |
| `aliases` | 2 | Names that references resolve by |
| `ontology` | 2 | RECOMMENDED in §4.1; gives relationship and entity types their meaning |
| `entity` | 2 | The structured entity data of a concept with an ontology type, beside the entity references that are at Level 2 already |
| `properties` | 2 | Plain literal values of the concept itself. The schema's description of the field speaks of Level 1, but §13.1 does not list it, and adding it there would be a new requirement for every Level 1 tool |
| `provenance` core: `sourceType`, `confidence`, `trustLevel`, `sourceRef`, `agent`, `agentVersion` | 2 | All six fields of the core that §12 names. The optional layer at Level 3 builds on it |
| A relationship's `strength` and `metadata` | 2 | Part of a typed relationship in frontmatter, with relationship types |
| `documents` | 3 | With citations, what points outside the bundle |

### Every concept field, with its level

The rows marked "§13" are stated in §13 today and do not change. The rows
marked "new" are the ones above.

| Field | Level | Source |
| --- | --- | --- |
| `id`, `type`, `created`, the body (`content`) | 1 | §13.1 |
| `relationships`: the edge, which is `type` and `target` | 1 | §13.1 |
| `relationships`: relationship types | 2 | §13.2 |
| `relationships`: `strength`, `metadata` | 2 | new |
| `namespace` | 2 | §13.2 |
| `entities` | 2 | §13.2 |
| `temporal`: timestamps | 2 | §13.2 |
| `temporal`: the bi-temporal model and decay | 3 | §13.3 |
| `title`, `modified`, `tags`, `aliases`, `ontology`, `entity`, `properties` | 2 | new |
| `provenance`: the six fields of the core | 2 | new |
| `provenance`: `wasGeneratedBy`, `wasAttributedTo`, `wasDerivedFrom` | 3 | §13.3 |
| `embedding` | 3 | §13.3 |
| `citations` | 3 | §13.3 |
| `summary`, `compressedAt` | 3 | §13.3, as compression |
| `extensions` | 3 | §13.3 |
| `documents` | 3 | new |

Four names in the schema are no fields of their own and get no level.
`conceptType` is `type` under its name in the JSON-LD projection, and
`memoryType` is the deprecated name of `conceptType`. `timestamp` and
`description` are mirrors that the projection derives from `modified` or
`created` and from `summary` (§6.1); they are not stored in Markdown. `@context`,
`@type`, and `@id` belong to the projection as such.

§13.2 and §13.3 divide `temporal` between "timestamps" and "the bi-temporal
model" without naming the fields on each side. This decision does not draw
that line more finely.

### What a level asks

To support a field at a level means to read it, to keep it unchanged through a
conversion, and to write it. It does not mean to act on it.

An implementation SHOULD keep, or report, a field above its level. It SHOULD
NOT drop one silently. The fields stay optional in a concept, and no level
requires an author to write them.

### In Markdown

```yaml
# Level 2: a tool that claims it keeps all of these
tags: [seeds, policy]
aliases: ["Purity Rule"]
ontology: {id: mif-docs, version: latest}
entity: {name: Seed Purity Standard, entity_type: policy}
title: Seed Purity Standard
modified: 2026-03-01T09:00:00Z
properties: {purity_percent: 99.5}
provenance: {sourceType: user_explicit, confidence: 0.95, trustLevel: verified}
```

### In JSON-LD

```json
{
  "tags": ["seeds", "policy"],
  "aliases": ["Purity Rule"],
  "ontology": { "@type": "OntologyReference", "id": "mif-docs", "version": "latest" },
  "entity": { "name": "Seed Purity Standard", "entity_type": "policy" },
  "title": "Seed Purity Standard",
  "modified": "2026-03-01T09:00:00Z",
  "properties": { "purity_percent": 99.5 },
  "provenance": { "@type": "Provenance", "sourceType": "user_explicit", "confidence": 0.95, "trustLevel": "verified" }
}
```

Neither form changes. The decision is about what an implementation does with
them.

## Consequences

### Positive

1. "Level 2" says what a tool keeps.
2. A field of its own level that a tool drops is a defect that can be
   reported.

### Negative

1. This is a change in what a claim of Level 2 or Level 3 means, not an
   addition. An implementation that claims Level 2 and drops `title`,
   `modified`, `tags`, `aliases`, `ontology`, `entity`, `properties`, core
   `provenance`, or a relationship's `strength` or `metadata` has to keep them
   or claim Level 1. One that claims Level 3 and drops `documents` has to keep
   them or claim Level 2.
2. A tool below a field's level may still drop it, since the rule for that is a
   SHOULD until the next major version.

### Neutral

1. No concept and no schema changes, so no document becomes invalid. The
   text of today names none of these fields at any level, so no implementation
   breaks a requirement that it was given. On that basis the change is proposed
   for a minor version of the specification, with an entry under "Changed" in
   `CHANGELOG.md` that names the fields at each level. Whether the changed
   meaning of a level claim needs a major version instead is for the owner of
   the specification to decide on acceptance.
2. No schema file changes, so the release needs no schema change of its own.
   Released schema mirrors are not edited (ADR-016).

## Decision Outcome

Not implemented. If accepted, the change touches:

- `SPECIFICATION.md` §13.2 and §13.3: the fields named above, and the SHOULD
  for a field above a tool's level
- `SPECIFICATION.md` §4.1: a column for the level, and the five rows that the
  table lacks: `title`, `aliases`, `entity`, `documents`, `properties`
- `CHANGELOG.md`: an entry under "Changed"
- The specification pages that are generated from it

## Related Decisions

- [ADR-006: EntityData vs EntityReference](ADR-006-entitydata-vs-entityreference.md)
- [ADR-013: Provenance: Lightweight Core + Optional W3C-PROV Layer](ADR-013-provenance-lightweight-core-optional-prov-layer.md)
- [ADR-014: Source Documents Travel by Reference, Not by Embedded Vendor Schema](ADR-014-document-reference-not-embed.md)

## Links

- `SPECIFICATION.md`, at the sections named above.

## More Information

- **Date:** 2026-12-17
- **Related ADRs:** ADR-006, ADR-013, ADR-014.

## Audit

### 2026-12-18

**Audited revision:** `106f55c37c25aaf5da41ca7cc5b2619a6c903b3b`

**Status:** Pending

**Findings:**

| Finding | Files | Reference | Assessment |
|---------|-------|-----------|------------|
| Levels 1 to 3 name none of the ten parts | `SPECIFICATION.md` | §13.1, §13.2, §13.3 | confirmed |
| `ontology` and `modified` are RECOMMENDED; `tags` and `provenance` are OPTIONAL with no level, while `citations`, `summary`, and `compressedAt` state theirs | `SPECIFICATION.md` | §4.1, the property table | confirmed |
| The table has no row for `title`, `aliases`, `entity`, `documents`, or `properties` | `SPECIFICATION.md` | §4.1, the property table | confirmed |
| The schema defines those five as concept properties | `schema/mif.schema.json` | `properties.title`, `properties.aliases`, `properties.entity`, `properties.documents`, `properties.properties` | confirmed |
| The description of `properties` says that nested values are "out of scope at Level 1" | `schema/mif.schema.json` | `properties.properties.description` | confirmed |
| `title` is listed as RECOMMENDED | `SPECIFICATION.md` | §5.2, under "RECOMMENDED"; Appendix A, under "Recommended" | confirmed |
| The core is `sourceType`, `confidence`, `trustLevel`, `sourceRef`, `agent`, and `agentVersion` | `SPECIFICATION.md` | §12, the first paragraph; §12.3 | confirmed |
| `timestamp` and `description` are derived mirrors in the projection | `SPECIFICATION.md` | §6.1 | confirmed |
| `memoryType` is the deprecated name of `conceptType` | `schema/mif.schema.json` | `properties.memoryType.description` | confirmed |
| A breaking change needs a major version | `CONTRIBUTING.md` | "Backward Compatibility" | confirmed |
| Level 3 names the optional PROV-aligned layer | `SPECIFICATION.md` | §13.3 | confirmed |
| The core and the layer are described as separate | `SPECIFICATION.md` | §12 | confirmed |

**Summary:** The findings describe the state that the proposal would change.
None of the proposal is implemented.

**Action Required:** Accept or reject the proposal.
