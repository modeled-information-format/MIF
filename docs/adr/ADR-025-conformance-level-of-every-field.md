---
title: "A Conformance Level for Every Concept Field"
description: "The specification states no conformance level for ten parts of a concept: title, modified, tags, aliases, ontology, entity, properties, core provenance, a relationship's strength and metadata, and document references. This decision gives each one, as a SHOULD in the 1.x line, and lists the level of every concept field. It also places the frontmatter edge of a relationship at Level 1, where the specification names only the links in the body."
type: adr
category: architecture
tags:
  - conformance
  - specification
status: proposed
created: 2026-12-17
updated: 2026-12-27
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

> **Since this was written (2026-12-27).** §4.1 now has a row for `title`, `aliases`,
> `entity`, `documents`, and `properties`, and §13.1 names the frontmatter relationships
> beside the body links. §13 says what it means to support a field. The rest of the
> description of today still holds: no level names the other fields.

## Context

### Background and Problem Statement

The conformance levels (`SPECIFICATION.md` §13) tell an implementation what it
must support to call itself Level 1, 2, or 3. They name entity references,
relationship types, timestamps, citations, and more. Ten parts of a concept are
named at no level there: `title`, `modified`, `tags`, `aliases`, `ontology`,
`entity`, `properties`, the six fields of the `provenance` core, a
relationship's `strength` and `metadata`, and `documents`.

A Level 2 tool may thus drop a concept's `ontology` and still be right, though
§4.1 calls the field RECOMMENDED. An author cannot tell which tools will keep
it.

The table of §4.1 is incomplete as well. The schema defines `title`,
`aliases`, `entity`, `documents`, and `properties` as concept properties, and
the table has no row for any of them.

The repository's `README.md` ("What a MIF memory can carry") does sort the
top-level properties by level, on a reading of its own. It is not the
normative text, but it is published beside it. It has `title`, `modified`,
`tags`, `aliases`, `properties`, `ontology`, and `entity` at Level 2. It has
the whole of `provenance` at Level 3, `sourceType` and `trustLevel` included,
and `docs/GETTING-STARTED.md` shows the provenance core in its Level 3 example
only. It has no row for `documents`. It lists `relationships` once, at
Level 2, though §13.1 has the edge at Level 1. So the README and §13 already
differ, and a tool author who reads one does not learn what the other says.

### Current Limitations

1. **Ten parts have no level.**
2. **Level 3 names the optional provenance layer** and no level names the core
   that it builds on.
3. **Five concept properties have no row in §4.1.**
4. **Nothing says what a tool does with a field above its level**, so a tool
   may drop it without a word.
5. **Tools guess**, and their guesses differ.
6. **Two published lists.** The README sorts fields by level where §13 names
   none of them, and puts the provenance core at Level 3.

## Decision Drivers

### Primary Decision Drivers

1. **Every field has a level.** The fields inside `temporal` are the exception: see
   "Against the README".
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
need, go to Level 2, and the one that points outside the bundle to Level 3. In
the 1.x line a tool that claims a level SHOULD support the fields placed
there, and SHOULD keep or report a field above its level.

**Advantages**:

- Levels, field table, and README agree.
- No tool that conforms today stops conforming.

**Disadvantages**:

- In the 1.x line a claim of Level 2 says what a tool should keep, and not
  what it must. A tool that claims Level 2 and drops one of the fields placed
  there departs from a SHOULD, and has to change or to claim less only from
  the next major version (see Option 6).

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
the field hints at; that would add `properties` to §13.1, which is REQUIRED
for conformance, and is not proposed. The one placement that this decision
does add to §13.1 is the frontmatter edge of a relationship, as a SHOULD.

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

### Option 6: As Option 3, with the placements required from the minor release

**Description**: The same placement. An implementation that claims a level
MUST support every field placed at it, from the release that carries this
decision.

**Advantages**:

- "Level 2" says what a tool keeps, at once.

**Disadvantages**:

- A tool that claims Level 2 by §13.2 as it stands, and drops `aliases` or
  `properties`, conforms today. It would stop conforming with no change on its
  side. This is the effect for which Option 4 is not chosen, and
  `CONTRIBUTING.md` ("Backward Compatibility") allows it in a major version
  only.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: High. It waits for a major version.
- **Ecosystem Risk**: Medium.

Not chosen for the 1.x line. The placements are a SHOULD here, and are
proposed as requirements of each level for the next major version.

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
| `provenance` core: `sourceType`, `confidence`, `trustLevel`, `sourceRef`, `agent`, `agentVersion` | 2 | All six fields of the core that §12 names. §13.3 puts only the optional layer at Level 3, which builds on the core. The README has the core at Level 3; this decision moves it |
| A relationship's `strength` and `metadata` | 2 | Part of a typed relationship in frontmatter, with relationship types |
| `documents` | 3 | With citations, what points outside the bundle |
| `relationships` in the frontmatter: the edge, which is `type` and `target` | 1 | The frontmatter is where a relationship is authoritative, and the links in the body mirror it. §13.1 names only the links in the body. This is the eleventh part, and the one new placement at Level 1 |

### Every concept field, with its level

The rows marked "§13" are stated in §13 today and do not change. The rows
marked "new" are the ones above.

| Field | Level | Source |
| --- | --- | --- |
| `id`, `type`, `created`, the body (`content`) | 1 | §13.1 |
| The body links under `## Relationships` | 1 | §13.1 |
| `relationships` in the frontmatter: the edge, which is `type` and `target` | 1 | new |
| `relationships`: relationship types | 2 | §13.2 |
| `relationships`: `strength`, `metadata` | 2 | new |
| `namespace` | 2 | §13.2 |
| `entities` | 2 | §13.2 |
| `temporal`: timestamps | 2 | §13.2 |
| `temporal`: the bi-temporal model and decay | 3 | §13.3 |
| `title`, `modified`, `tags`, `aliases`, `ontology`, `entity`, `properties` | 2 | new |
| `provenance`: the six fields of the core | 2 | new |
| `provenance`: `wasGeneratedBy`, `wasAttributedTo`, `wasAssociatedWith`, `wasDerivedFrom`, `wasRevisionOf`, `invalidatedAtTime` | 3 | §13.3 |
| `embedding` | 3 | §13.3 |
| `citations` | 3 | §13.3 |
| `summary`, `compressedAt` | 3 | §13.3, as compression |
| `extensions` | 3 | §13.3 |
| `documents` | 3 | new |

Four names in the schema are no fields of their own and get no level of their
own. `conceptType` is `type` under its name in the JSON-LD projection, and
`memoryType` is the deprecated name of `conceptType`. `timestamp` and
`description` are mirrors that the projection derives from `modified` or
`created` and from `summary` (§6.1); they are not stored in Markdown. `@context`,
`@type`, and `@id` belong to the projection as such. The README lists all
seven names in its tables. Its rows for them describe the projection, and a
tool carries each of them when it carries the field that it stands for.

### Against the README

| Part | README today | This decision |
| --- | --- | --- |
| `title`, `modified`, `tags`, `aliases`, `properties`, `ontology`, `entity` | Level 2 | Level 2 |
| `provenance` core | Level 3, as part of the one row `provenance` | Level 2 |
| `provenance`: `wasGeneratedBy`, `wasAttributedTo`, `wasDerivedFrom` | Level 3, in the same row | Level 3 |
| `documents` | No row | Level 3 |
| `relationships` | One row, at Level 2 | The edge at Level 1, the rest at Level 2. §13.1 names only the body links at Level 1; the frontmatter edge at Level 1 is new |
| A relationship's `strength` and `metadata` | Not named | Level 2 |

The README changes to match, and so does the Level 3 example of
`docs/GETTING-STARTED.md`, which is where that guide introduces the
provenance core.

§13.2 and §13.3 divide `temporal` between "timestamps" and "the bi-temporal
model" without naming the fields on each side. This decision does not draw
that line more finely. So `validFrom`, `validUntil`, `recordedAt`, `ttl`, `accessCount`,
and `lastAccessed` have no stated level.

### What a level asks

To support a field at a level means to read it, to keep it unchanged through a
conversion, and to write it. It does not mean to act on it.

In the 1.x line an implementation that claims a level SHOULD support every
field that this decision places at that level or below: the rows marked "new".
What §13 requires of a level today stays required as it is. The placements
are proposed as requirements of each level for the next major version.

An implementation SHOULD keep, or report, a field above its level. It SHOULD
NOT drop one silently. The fields stay optional in a concept, and no level
requires an author to write them.

This decision adds no MUST.

### In Markdown

```yaml
# Level 2: a tool that claims it SHOULD keep all of these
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

### Decided by the owner on 2026-12-18

Review of this record raised these questions. The owner of the specification
answered each on 2026-12-18. The record is still proposed: these answers
settle its content, and accepting it is a separate step.

1. The frontmatter edge of `relationships`, which is `type` and `target`: Level 1, in both forms. It is new for a Level 1 tool that reads body links only. Level 2 adds the declared types of a bundle and an ontology.
2. Whether the placements bind: SHOULD in the 1.x line, and MUST from the next major version.
3. The core provenance fields (`sourceType`, `confidence`, `trustLevel`): Level 2. The README, which has them at Level 3, is corrected.
4. `properties`: Level 2.
5. Version: the next minor version, with the change named under "Changed" in the changelog. Not held for a major version. Version 1.6.0 was released without it, so this now means a minor version after the record is accepted.

## Consequences

### Positive

1. Every field has a level, and "Level 2" says what a tool is expected to
   keep.
2. A field of its own level that a tool drops is a departure from the
   specification that can be reported.
3. The specification, the README, and the guide give one answer.

### Negative

1. In the 1.x line the placements are a SHOULD, so a claim of a level still
   does not guarantee what a tool keeps. A Level 1 tool that reads the links
   under `## Relationships` and not the `relationships` of the frontmatter
   conforms to §13.1 as it stands, and departs from a SHOULD under this
   decision; it has to read the frontmatter edge once the placements become
   requirements. Likewise for Level 2 and Level 3: an implementation that
   claims Level 2 and drops `title`, `modified`, `tags`, `aliases`,
   `ontology`, `entity`, `properties`, core `provenance`, or a relationship's
   `strength` or `metadata` conforms and departs from a SHOULD. If the
   placements become requirements in the next major version, as proposed, it
   has to keep them or claim Level 1 then, and one that claims Level 3 and
   drops `documents` has to keep them or claim Level 2.
2. A tool below a field's level may still drop it, since the rule for that is a
   SHOULD until the next major version.
3. A reader of the README today finds the provenance core at Level 3, and
   after this decision at Level 2.

### Neutral

1. No concept and no schema changes, so no document becomes invalid. The
   decision adds no MUST: the placements and the rule for a field above a
   level are SHOULD, so no implementation that conforms today stops
   conforming. On that basis the change is proposed for a minor version of the
   specification, with an entry under "Changed" in `CHANGELOG.md` that names
   the fields at each level. It still changes what a reader expects of a level
   claim. `CONTRIBUTING.md` ("Backward Compatibility") asks a major version for a
   breaking change. The owner of the specification decided on 2026-12-18 that it goes into a
   minor version, after the record is accepted, named under "Changed" in the changelog.
2. No schema file changes, so the release needs no schema change of its own.
   Released schema mirrors are not edited (ADR-016).

## Decision Outcome

Not implemented. If accepted, the change touches:

- `SPECIFICATION.md` §13.1: the frontmatter edge of `relationships`, beside
  the links in the body, as what a Level 1 tool SHOULD support
- `SPECIFICATION.md` §13.2 and §13.3: the fields named above, as what a tool
  that claims the level SHOULD support, and the SHOULD for a field above a
  tool's level
- `SPECIFICATION.md` §4.1: a column for the level, and the five rows that the
  table lacks: `title`, `aliases`, `entity`, `documents`, `properties`
- `README.md`, "What a MIF memory can carry": the provenance core at Level 2
  and the optional layer at Level 3, a row for `documents` at Level 3, the
  edge of `relationships` at Level 1 (new for the frontmatter form: §13.1
  names the body links only), and a relationship's `strength` and
  `metadata` at Level 2
- `docs/GETTING-STARTED.md`, "Conformance Levels": the provenance core, which
  its Level 3 example introduces
- `CHANGELOG.md`: an entry under "Changed"
- The specification pages that are generated from `SPECIFICATION.md`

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
| The README has `title`, `modified`, `tags`, `aliases`, `properties`, `ontology`, `entity`, and `relationships` at Level 2, and the mirrors `description` and `timestamp` there too | `README.md` | "What a MIF memory can carry", the table "Level 2 — Standard (recommended)" | confirmed |
| The README has `provenance` as one row at Level 3, described as W3C PROV with `sourceType` and `trustLevel` | `README.md` | "What a MIF memory can carry", the table "Level 3 — Full (optional)" | confirmed |
| The README's three tables have no row for `documents` | `README.md` | "What a MIF memory can carry" | confirmed |
| The README lists `@context`, `@type`, `@id`, `conceptType`, and `memoryType` at Level 1 | `README.md` | "What a MIF memory can carry", the table "Level 1 — Core (required to conform)" | confirmed |
| The guide shows `provenance` with `sourceType`, `agent`, `confidence`, and `trustLevel` in its Level 3 example, and not in its Level 2 example | `docs/GETTING-STARTED.md` | "Conformance Levels", "Level 2: Standard (Recommended)" and "Level 3: Full" | confirmed |
| Level 1 names markdown-link relationship edges | `SPECIFICATION.md` | §13.1 | confirmed |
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
