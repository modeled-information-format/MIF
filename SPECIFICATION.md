<!-- diataxis_type: reference -->

# MIF — Modeled Information Format

**Version**: 1.9.0
**Status**: Released
**Last Updated**: 2026-12-30
**Authors**: Robert Allen (zircote)
**Repository**: <https://github.com/modeled-information-format/MIF>

---

## Abstract

MIF (Modeled Information Format) is an opinionated, OKF-compliant content model
for agent-readable knowledge. The Open Knowledge Format (OKF) defines a minimal
interoperability surface — a directory of markdown files with YAML frontmatter,
one required `type` field, a concept graph of standard markdown links, and the
reserved filenames `index.md` and `log.md` — and **deliberately refuses to
define a content model**. MIF fills that envelope: it supplies a concrete type
system, typed relationships, provenance/trust tiers, and validity/freshness
semantics.

> **MIF is the opinionated, OKF-compliant content model that fills OKF's
> deliberately empty envelope.** OKF is the transport surface; MIF supplies the
> concrete type system. AI memory is the first domain profile of MIF, not its
> identity (see [`profiles/ai-memory/`](profiles/ai-memory/)). Moving many
> concepts as one wire artifact is a separate, transport-layer concern
> (see the [Container Profile](docs/CONTAINER-PROFILE.md)), not a domain
> profile.

OKF compliance is achieved as a **superset, not by subordination**: every MIF
bundle MUST validate as a conformant OKF bundle, but MIF remains an independent
specification with its own identity model and governance. MIF takes **no
normative dependency** on OKF's evolving draft — it pins OKF v0.1's conformance
criteria in [`docs/okf-conformance.md`](docs/okf-conformance.md), which is
normative within MIF ([Invariant 5](#invariants)).

MIF is designed to be:

- **OKF-compliant**: every bundle is a valid OKF bundle (a tested invariant).
- **Markdown-canonical**: the `.md` file is the source of truth; JSON-LD is a
  derived projection ([Invariant 2](#invariants)).
- **Human-Readable**: valid CommonMark notes in any Markdown editor.
- **Machine-Processable**: JSON-LD with semantic web compatibility.
- **Extensible**: domain profiles extend the base without breaking compatibility.

### MIF answers OKF's open questions

This table is the positioning thesis: it states what MIF supplies for each
question OKF leaves open.

| OKF open design space | MIF's opinionated answer |
| --- | --- |
| No concept-type taxonomy | `semantic` / `episodic` / `procedural` base types |
| Untyped markdown-link edges | Typed relationships (overlay on OKF links) |
| No merge / contradiction semantics | `Supersedes`, `ConflictsWith` |
| No trust tiers | Provenance `sourceType` + `trustLevel` |
| Stale-vs-live left to process | Validity windows + TTL/freshness |
| No provenance | Lightweight provenance core + optional W3C-PROV-aligned layer |
| Markdown only | First-class JSON-LD projection |

### Invariants

SPECIFICATION.md, `docs/adr/`, and `docs/okf-conformance.md` all
cite specific "Invariant N" numbers in prose. This is the canonical
enumerated list they refer back to.

- **Invariant 2 — Markdown is canonical; JSON-LD is a derived projection.**
  The `.md` file is the source of truth; the `.jsonld` form is regenerated
  from it and MUST round-trip losslessly (Abstract; §2.1; §6; ADR-011).
- **Invariant 3 — OKF consumers must see every edge as a standard markdown
  link.** Typed relationships are authoritative in frontmatter `relationships[]`
  but MUST also be mirrored in the body as standard markdown links, so an
  OKF-only consumer (which understands markdown links but not frontmatter
  relationship types) still sees the edge (§5.3). An edge to
  another bundle has a `urn:mif:` target (§5.3.1). It has the form of a
  Markdown link, but an OKF-only consumer cannot follow it.
- **Invariant 4 — lossless round-trip for conformance-level data.** A
  `markdown → json-ld → markdown` round trip through `scripts/mif_convert.py`
  MUST NOT lose any conformance-level data (ADR-002's Audit;
  `scripts/mif_convert.py`'s `roundtrip` subcommand).
- **Invariant 5 — no floating dependency on OKF.** MIF pins OKF v0.1's
  conformance criteria in `docs/okf-conformance.md` and conforms to that
  pinned text, not to whatever OKF publishes next; updates are adopted only
  by an explicit MIF revision (Abstract; ADR-009; `docs/okf-conformance.md`).
- **Invariant 6 — memory is a profile, not the core.** The core spec is a
  general knowledge model; AI-memory-specific framing (e.g. the
  "forgetting curve" origin of the temporal model) lives in
  `profiles/ai-memory/`, not here.

The list enumerates the invariant numbers existing citations use
(Invariants 2-6). The Abstract's "OKF-compliant: every bundle is a valid
OKF bundle (a tested invariant)" bullet is deliberately left unnumbered:
no citation numbers it, and assigning it a number here would introduce a
new normative claim rather than consolidate existing ones. New invariants
are added to this list when a normative citation first needs a number.

---

## Table of Contents

1. [Terminology](#1-terminology)
2. [Design Principles](#2-design-principles)
3. [File Format](#3-file-format)
4. [Data Model](#4-data-model)
5. [Markdown Format (.md)](#5-markdown-format-md)
6. [JSON-LD Projection (derived)](#6-json-ld-projection-derived)
7. [Entity Types](#7-entity-types)
8. [Relationship Types](#8-relationship-types)
9. [Temporal Model](#9-temporal-model)
10. [Namespace Model](#10-namespace-model)
11. [Embedding References](#11-embedding-references)
12. [Provenance](#12-provenance)
13. [Conformance Levels](#13-conformance-levels)
14. [JSON-LD Context](#14-json-ld-context)
15. [Conversion Rules](#15-conversion-rules)
16. [Examples](#16-examples)
17. [Migration](#17-migration)
18. [Security Considerations](#18-security-considerations)
19. [IANA Considerations](#19-iana-considerations)

Appendices:

- [Appendix A: YAML Frontmatter Quick Reference](#appendix-a-yaml-frontmatter-quick-reference)
- [Appendix B: Relationship Types Quick Reference](#appendix-b-relationship-types-quick-reference)
- [Appendix C: Entity Reference Syntax](#appendix-c-entity-reference-syntax)
- [Appendix D: Citations Quick Reference](#appendix-d-citations-quick-reference)
- [Appendix E: Modeling Guidance](#appendix-e-modeling-guidance)

There is no Section 5.5. The number is not reused, because other documents cite the
sections after it.

---

## 1. Terminology

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD", "SHOULD NOT", "RECOMMENDED", "MAY", and "OPTIONAL" in this document are to be interpreted as described in [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

### Definitions

- **Concept**: A discrete unit of knowledge — a single `.md` file in a bundle, including its content, metadata, relationships, and provenance. The atomic element of MIF. Earlier drafts and the AI Memory profile call it a *memory* or *Memory Unit*; the terms are synonyms.
- **Entity**: A named thing (person, organization, technology, concept, or file) that can participate in relationships.
- **Relationship**: A typed, directed connection between two concepts, or between a concept and an entity.
- **Namespace**: A hierarchical scope for organizing concepts (e.g., `org/user/project/session`).
- **Bundle**: A directory tree of `.md` concept files; a valid OKF bundle.
- **Provider**: An implementation that can import or export MIF format.
- **Domain profile**: A normative overlay that adds entity types, traits, defaults, and rationale for one domain, without changing the core. The AI Memory profile ([`profiles/ai-memory/`](profiles/ai-memory/)) is an example.

---

## 2. Design Principles

### 2.1 Dual Representation

MIF defines two representations, related as canonical and derived ([Invariant 2](#invariants)):

1. **Markdown Format** (`.md`): Human-readable, plain CommonMark — **canonical**, the source of truth.
2. **JSON-LD Format** (`.jsonld`): Machine-processable, semantically linked — **derived**, regenerated from the Markdown source (§6).

Both representations MUST be losslessly convertible to each other, and if the two ever disagree, the Markdown form wins. A conforming implementation MUST support the Markdown form (§13.1) and MAY also support the JSON-LD projection.

### 2.2 Markdown Conventions

The Markdown format is plain, vendor-neutral CommonMark — readable in any text editor or Markdown processor, and tied to no single tool. It uses a small set of conventions:

- **YAML Frontmatter**: Structured metadata at the top of files, enclosed in `---` delimiters, supporting typed fields (text, number, date, list).

- **Relationships**: Typed relationships are authoritative in frontmatter `relationships[]` and mirrored in the body as standard markdown links (see 5.3).

- **Aliases**: The `aliases` frontmatter property lets a concept be referred to by alternative names.

- **Tags**: The frontmatter `tags: [a, b]` property holds a concept's tags. A tag can be hierarchical, with forward slashes (`category/subcategory`). An inline `#tag` in the body is ordinary text: MIF does not read it as a tag.

- **Standard Markdown**: All content uses CommonMark-compatible Markdown, ensuring portability across tools and platforms.

### 2.3 Semantic Web Compatibility

The JSON-LD format MUST be valid JSON-LD 1.1:

- Use `@context` for vocabulary mapping
- Use `@id` for unique identifiers
- Use `@type` for entity classification
- Compatible with RDF tooling

### 2.4 Local-First

MIF is designed for local-first storage:

- No required network dependencies
- Files can be read with any text editor
- No proprietary database required
- Full user data ownership

---

## 3. File Format

### 3.1 File Extensions

| Extension | Format | MIME Type |
| --- | --- | --- |
| `.md` | Markdown (canonical) | `text/markdown; variant=mif` |
| `.jsonld` | JSON-LD (derived projection) | `application/ld+json; profile="https://mif-spec.dev"` |

Concept files use the `.md` extension only. The derived JSON-LD projection
uses `.jsonld` (never `.md`), so OKF's `*.md` glob never ingests it.

### 3.2 File Naming

A concept's OKF identity is its bundle-relative path minus the `.md`
extension, so concept files SHOULD use human-readable, path-meaningful slugs.
The stable UUID lives in the frontmatter `id` (§4.1), not in the filename, so
identity survives the concept being moved or renamed; the `id` is MIF-only and
invisible to OKF:

```text
semantic/dark-mode-preference.md
```

A UUID filename (`550e8400-e29b-41d4-a716-446655440000.md`) MAY be used, but
it adds nothing the frontmatter `id` does not already carry.

The JSON-LD projection is not stored beside its source. It is derived output
([Invariant 2](#invariants)), emitted on demand into a separate directory:

```bash
python scripts/mif_convert.py emit-jsonld <bundle> --out-dir dist/jsonld
```

which writes `dist/jsonld/<bundle>/<type>/<slug>.jsonld`, mirroring each
source path. Emitted `.jsonld` files SHOULD NOT be committed to the bundle.

### 3.3 Directory Structure

A MIF bundle SHOULD follow this structure:

```text
bundle/
├── .mif/                           # MIF configuration
│   ├── config.yaml                 # Bundle configuration
│   ├── context.jsonld              # Local JSON-LD context
│   └── entities/                   # Entity definitions
│       ├── person/
│       ├── organization/
│       ├── technology/
│       ├── concept/
│       └── file/
├── index.md                        # OKF reserved filename (optional)
├── semantic/                       # One directory per base type
│   └── {slug}.md
├── episodic/
│   └── {slug}.md
└── procedural/
    └── {slug}.md
```

Every `.md` file in the bundle other than the OKF reserved filenames
`index.md` and `log.md` is a concept and needs concept frontmatter. Bundle
documentation therefore belongs in `index.md`; a frontmatter-less `README.md`
at the bundle root would be read as an invalid concept.

Concepts MAY be nested in subdirectories below their type directory (for
example `semantic/preferences/dark-mode-preference.md`). Directory placement is
independent of the frontmatter `namespace`: `semantic/rate-limit-policy.md` may
declare `namespace: semantic/policies`. A bundle has no `memories/` root and
contains no `.jsonld` concept files.

The **root** of a bundle is the folder that holds its `.mif/` folder. A
bundle without a `.mif/` folder has the folder that holds its concept folders
as its root. Bundle-relative paths start there.

Keys in `.mif/` configuration files (`config.yaml`, namespace and entity
definition files) use snake_case, e.g. `relationship_types`, `default_ttl`,
`conformance_level`. Concept frontmatter fields use camelCase, e.g.
`validFrom`, `sourceType`, `compressedAt`. In the `entity` block, `entity_type` and
`entity_id` are the exceptions (§7.6). The other keys of `entity`, and the keys inside
`properties`, `extensions`, and relationship `metadata`, are not constrained by either
convention.

---

## 4. Data Model

### 4.1 Concept

A concept is the atomic element of MIF. It contains:

| Property | Required | Type | Description |
| --- | --- | --- | --- |
| `id` | REQUIRED | UUID | Globally unique identifier (stable across relocation) |
| `content` | REQUIRED | String | The concept content (Markdown); see note below |
| `type` | REQUIRED | Enum | Base knowledge classification (see 4.2) |
| `created` | REQUIRED | DateTime | When the concept was created |
| `modified` | RECOMMENDED | DateTime | When last modified |
| `ontology` | RECOMMENDED | Object | Reference to applied ontology (see 4.3) |
| `namespace` | RECOMMENDED | String | Hierarchical scope (see §10) |
| `title` | RECOMMENDED | String | Display title |
| `tags` | OPTIONAL | Array | Classification tags |
| `aliases` | OPTIONAL | Array | Alternative names |
| `entity` | OPTIONAL | Object | The entity that the concept describes, typed by its ontology (see 7.6) |
| `entities` | OPTIONAL | Array | Referenced entities (see 7.5) |
| `relationships` | OPTIONAL | Array | Typed relationships |
| `temporal` | OPTIONAL | Object | Temporal validity data |
| `provenance` | OPTIONAL | Object | Source and trust data |
| `embedding` | OPTIONAL | Object | Embedding reference |
| `citations` | OPTIONAL | Array | Citation references (Level 3) |
| `documents` | OPTIONAL | Array | Source documents, by reference (see 4.5) |
| `properties` | OPTIONAL | Object | Scalar key/value pairs (see 4.5) |
| `summary` | OPTIONAL | String | Compressed content summary (Level 3) |
| `compressedAt` | OPTIONAL | DateTime | When compression was applied (Level 3) |
| `extensions` | OPTIONAL | Object | Provider-specific data |

`content` is the Markdown body of the `.md` file, not a frontmatter key. It
appears as a named property only in the JSON-LD projection, where §15.1 maps
the body to `content`. The other properties in this table are frontmatter
keys in Markdown.

A DateTime in a MIF field is an ISO 8601 date and time with a time zone, such as
`2026-01-15T10:30:00Z` or `2026-01-15T10:30:00+01:00`.

The frontmatter `type` field holds the base knowledge classification; in the
JSON-LD projection produced by `scripts/mif_convert.py`, this value is
surfaced as `conceptType`.

`schema/mif.schema.json` defines the form of every property in the JSON-LD
projection, including the details that these tables leave out.

### 4.2 Knowledge Types

MIF uses three **base knowledge types**, a general taxonomy of how knowledge is structured:

| Type | Description | Namespace Hint |
| --- | --- | --- |
| `semantic` | Declarative knowledge: facts, concepts, decisions, schemas | `semantic/*` |
| `episodic` | Time-bound records: events, incidents, changelog/deprecation | `episodic/*` |
| `procedural` | How-to knowledge: runbooks, processes, patterns, migrations | `procedural/*` |

#### Base Type Descriptions

- **Semantic**: Declarative knowledge about the world—facts, concepts, decisions, preferences, and relationships between entities. Examples: architectural decisions, technology choices, schemas, domain knowledge.

- **Episodic**: Time-bound records of events—incidents, deprecations, changelog entries. These concepts have strong temporal context and represent "what happened."

- **Procedural**: How-to knowledge—runbooks, migration guides, code patterns, and step-by-step processes. These concepts describe "how to do" something.

The cognitive-memory origin of this triad, and its reinterpretation for agent
memory, live in the AI Memory profile ([`profiles/ai-memory/`](profiles/ai-memory/)).

#### 4.2.1 Ontology-Extended Types

Ontologies MAY define extended types using namespace prefixes:

```yaml
# In ontology definition
entity_types:
  - name: decision
    base: semantic
    description: "Architectural or design decision"
  - name: runbook
    base: procedural
    description: "Step-by-step operational guide"
  - name: incident
    base: episodic
    description: "Production incident record"
```

When using ontology-extended types, the `type` field uses the base type. The `entity.entity_type` field names the extended type (see 7.6), and the namespace can carry the category as well:

```yaml
---
type: semantic
namespace: semantic/decisions
ontology:
  id: mif-base
entity:
  name: Use PostgreSQL for order data
  entity_type: decision
---
```

This allows ontologies to define rich taxonomies while maintaining interoperability through the base type foundation.

### 4.3 Ontology Reference

A concept MAY declare which ontology it conforms to using the `ontology` field:

| Property | Required | Type | Description |
| --- | --- | --- | --- |
| `id` | REQUIRED | String | Ontology identifier (matches `ontology.id` in ontology definition) |
| `version` | OPTIONAL | String | Semantic version (e.g., "1.0.0"), or the literal `latest` |
| `uri` | OPTIONAL | URI | URL to the ontology definition file |

#### Example

```yaml
ontology:
  id: regenerative-agriculture
  version: "1.0.0"
  uri: https://mif-spec.dev/ontologies/regenerative-agriculture.ontology.yaml
```

The `ontology.id` MUST match the `ontology.id` field in the referenced ontology definition file. This enables:

- Validation that namespace paths conform to the ontology's defined namespaces
- Discovery pattern matching for entity type suggestions
- Schema validation for entity-specific fields

A tool MAY make these checks. The reference validator in this repository makes them
when it is given the ontologies: `scripts/okf_validate.py <bundle> --ontologies <folder>`.

#### The `version` of a reference

`ontology.version` takes one of three forms:

| Form | Meaning |
| --- | --- |
| A semantic version, e.g. `"1.2.0"` | The concept was written against that version of the ontology. |
| The literal `latest` | The concept follows the ontology as it stands: the version is whichever one the definition loaded for this `id` declares. |
| Absent | The concept makes no statement about a version. |

```yaml
ontology:
  id: regenerative-agriculture
  version: latest
```

A consumer resolves `latest` to the `version` of the ontology definition it has
loaded for that `id`:

- A consumer MUST NOT report a version mismatch for a reference whose `version`
  is `latest`.
- A consumer that has no definition loaded for the `id` cannot resolve `latest`
  and SHOULD say so, as it would for any reference it cannot resolve.
- A consumer that produces a durable artifact from a concept (a release, an
  export, a published snapshot) SHOULD record the exact version it resolved, not
  the word `latest`, so that the artifact can be reproduced later.
- `latest` is valid only in a reference. An ontology definition's own `version`
  is always a semantic version.

`latest` is a statement about the definition a consumer holds. It does not name
the `/ontologies/latest/` serving alias (ADR-018), and a consumer need not
fetch anything to honor it.

#### Checking a Concept Against Its Ontology

A tool that says it checks concepts against their ontologies reads the whole
chain (§10.8.7) of the ontology that a concept names. It MUST report each of
these problems, with this severity. An attribute is a field of the `entity` block (§7.6):

| Problem | Severity |
| --- | --- |
| The ontology that the concept names, or one that an ontology of the chain extends, cannot be found | Error |
| `ontology.version` is another version than the one loaded. `latest` fits every version | Error |
| No ontology of the chain defines the entity type | Error |
| The concept's `type` is not the `base` of its entity type | Error |
| An attribute, or a `metadata` key that the relationship declares (§10.8.8), has a value that its definition does not allow | Error |
| An attribute that the entity type requires, or a MIF field that one of its traits requires, is missing | Error |
| The relationship type is not one of the nine core types (§8.2), and neither the chain nor `.mif/config.yaml` (§8.3) declares it | Error |
| `from` or `to` of the relationship does not allow the concept or entity at that end (§10.8.8) | Error |
| The definitions of a trait field (§10.8.6), of a relationship field, or of the `type_hint` of a namespace (§10.8.7) are in conflict | Error |
| No ontology of the chain declares the concept's namespace | Warning, or an error in strict mode |
| Neither the entity type nor one of its traits defines an attribute, other than the three fields that every entity can have (§7.6) | Warning, or an error in strict mode |
| A relationship has a `metadata` key that its ontology does not declare, although it declares the `metadata` of this relationship (§10.8.8). `validFrom` and `validUntil` are always allowed (§8.5) | Warning, or an error in strict mode |
| The target of a relationship cannot be found: a concept or a file, also not in a linked bundle (§5.3.1), or an entity (§7.4) | Warning, also in strict mode. The concept stays valid (§5.3.1) |
| A phrase of a relationship is not used, because it has only small words, or because it stands under `backward` of a symmetric relationship (§10.8.8) | Warning, also in strict mode |
| An ontology or `.mif/config.yaml` states something about a relationship type that does not hold: another `symmetric` or `inverse` for a core type, or another `inverse` for a symmetric type (§8.2) | Warning, also in strict mode |
| A discovery strategy (§10.8.4) names a type that nothing defines, or has a name or a type that is there twice | Warning, also in strict mode |
| An ontology gives a relationship a name that no concept can use, such as one with an underscore (§8.1.1) | Warning, also in strict mode |
| Several records or concepts of the bundle claim one entity (§7.4). This is reported once for each identifier, also if no relationship leads to it | Warning, also in strict mode |

Where an ontology of the chain cannot be found, it may define what the others do not. The
tool then does not report that something is not defined or not declared, and does not judge
the ends of a relationship by an entity type that it does not know, or that is a subtype
of one that it does not know. It judges everything else by the ontologies that are there.
An end whose concept or entity has no entity type is not judged either.

An attribute that the entity type names only in `required` counts as defined.

The inverse of a core type, such as `used-by`, is not a core type itself. A bundle can
declare it in `.mif/config.yaml`. An `inverse` that only an ontology states declares no type.

A conflict is reported once, for the ontology where it arises. An ontology
gets no report of a further conflict on a field while that field is in conflict in an
ontology that it names in `extends`. Once the first conflict is settled, the further one is
reported if the values still differ. This also holds where an ontology in between states
the field: the field has a value there again (§10.8.7).

JSON Schema leaves it to a tool whether `format` limits a value, and so does this section.

A concept without an `ontology` reference is not checked for these problems. It can still
claim an entity.

Strict mode is an option of the tool, and not its default. A tool that finds no
concepts, or no ontologies, MUST NOT report success. It then has no other problem to report.

The folder `test/ontology-check/` of the MIF repository has an example of each
problem, and of similar concepts without it, for use by any tool.

### 4.4 Categorizing Concepts (Fact, Event, and Beyond)

Common categories such as **Fact** and **Event** are already expressible with the
fields defined above; MIF therefore does **not** define a separate flat
`category` field. Domain categories are composed from these fields:

1. **`type`** (REQUIRED, see 4.2) — the base knowledge type: `semantic`,
   `episodic`, or `procedural`.
2. **`namespace`** (RECOMMENDED, see §10) — hierarchical scope that carries the
   finer-grained label (e.g. `semantic/knowledge`, `episodic/sessions`).
3. **`entity.entity_type`** (OPTIONAL, see 7.6) — an extended type that the
   concept's ontology defines, e.g. `incident`.

An ontology declares each extended type as an `entity_types` entry with a `base`
type (see 4.2.1 and 10.8), and `entity.entity_type` names it. The link between a
namespace and an extended type is a convention: concepts about incidents are
usually filed under `episodic/incidents`, but the ontology format has no field
that maps one to the other. Where the two disagree, `entity.entity_type` states
the type.

> **Note on namespace form.** Base-type roots are written without an underscore
> (`semantic`, `episodic`, `procedural`), as the folders of a bundle are; these
> are reserved base-type roots (see 10.2), distinct from the visibility prefixes
> (`_public`, `_shared`, `_local`, `_system`) defined alongside them. The same
> three roots with an underscore (`_semantic`, `_episodic`, `_procedural`) are an
> older form that means the same (see 10.2). Where an ontology is
> referenced, follow the namespace hierarchy it declares; the examples below
> omit ontology binding for clarity.

A **Fact** is a `semantic` concept — declarative knowledge that holds independently
of any single moment:

```yaml
---
type: semantic
namespace: semantic/knowledge
---
```

An **Event** is an `episodic` concept — something that happened. Events MAY
carry `temporal` validity to bound when they hold (see §9):

```yaml
---
type: episodic
namespace: episodic/sessions
temporal:
  validFrom: 2026-01-15T00:00:00Z
  validUntil: 2026-01-15T11:00:00Z
---
```

Finer distinctions are added through the namespace (e.g. `episodic/incidents`)
and, where a referenced ontology defines the type, through `entity.entity_type`
(e.g. an `incident` whose `base` is `episodic`). Implementations SHOULD express
domain categories through `type`, `namespace`, and `entity.entity_type` rather than
introducing a separate flat `category` (or `memoryCategory`) field: such a field
would duplicate the `type` taxonomy, fork it across implementations, and break
the interoperability the base types provide.

> **Note.** The entity types in §7 (Person, Organization, …) classify the
> entities a concept *references* via its `entities` array; they are a distinct
> axis and do not categorize the concept itself.

### 4.5 Properties and Documents

#### `properties`

`properties` holds simple facts about the concept that have no target concept, and
so cannot be relationships. Each value MUST be a string, a number, a boolean, or
null. Objects and arrays are not allowed. The context of 1.6.0 and earlier has no term
for `properties`, so RDF made with it lacks them; later contexts carry the block as one
JSON value.

```yaml
properties:
  max_connections: 200
  reviewed: true
```

#### `documents`

`documents` lists the source documents that travel with the concept, by reference.
MIF does not embed them. Each entry is a `DocumentReference`:

| Field | Required | Type | Description |
| --- | --- | --- | --- |
| `@type` | REQUIRED | Const | Always `DocumentReference` |
| `url` | `url` or `id` | URI | Where the document can be found |
| `id` | `url` or `id` | String | Stable identifier, when there is no address. It SHOULD be an absolute identifier such as a URN |
| `documentType` | OPTIONAL | String | `pdf`, `html`, `markdown`, `text`, `transcript`, `dataset`, `spreadsheet`, `presentation`, `image`, `audio`, `video`, `email`, `other`, or a type with a prefix, such as `acme:contract` |
| `title` | OPTIONAL | String | Display title |
| `hash` | OPTIONAL | Object | `algorithm` and `value`, to verify the document's bytes. The value SHOULD be lowercase hexadecimal |
| `contentType` | OPTIONAL | String | Media type |
| `byteLength` | OPTIONAL | Integer | Size in bytes |
| `version` | OPTIONAL | String | Version of the document, such as a commit |
| `retrievedAt` | OPTIONAL | DateTime | When the document was retrieved |

```yaml
documents:
  - "@type": DocumentReference
    url: https://example.org/reports/2026-q1.pdf
    documentType: pdf
    title: First quarter report
```

Four fields can name where a concept comes from:

| Use | For |
| --- | --- |
| `documents` | A file that the concept was made from, and that travels with it |
| `citations` (§5.4) | A published source that supports or disputes the content |
| `provenance.sourceRef` (§12) | The event or record that produced the concept, such as a conversation |
| `provenance.wasDerivedFrom` (§12.3) | Another resource, as a W3C PROV statement |

---

## 5. Markdown Format (.md)

### 5.1 Structure

```markdown
---
# YAML Frontmatter (required)
id: 550e8400-e29b-41d4-a716-446655440000   # UUID
type: semantic
created: 2026-01-15T10:30:00Z
relationships:
  - type: relates-to
    target: /semantic/other-concept.md
  - type: derived-from
    target: /episodic/source-concept.md
---

# Title (optional, first H1)

Concept content in Markdown format.

## Relationships

- relates-to [Other Concept](/semantic/other-concept.md)
- derived-from [Source Concept](/episodic/source-concept.md)
```

The `## Relationships` section mirrors the frontmatter. A concept without relationships
does not need it.

### 5.2 Frontmatter Schema

```yaml
---
# === REQUIRED ===
id: 550e8400-e29b-41d4-a716-446655440000  # UUID (any version)
type: semantic                              # Base type: semantic|episodic|procedural
created: 2026-01-15T10:30:00Z              # ISO 8601 datetime

# === RECOMMENDED ===
modified: 2026-01-20T14:22:00Z             # Last modification
ontology:                                   # Applied ontology reference
  id: mif-base                             # Ontology identifier
  version: "1.0.0"                         # Ontology version
  uri: https://mif-spec.dev/ontologies/mif-base.ontology.yaml  # Address of the ontology file
namespace: org/user/project                 # Hierarchical scope
title: "Human-readable title"               # Display title
tags:                                       # Classification
  - preference
  - ui

# === OPTIONAL: Temporal ===
temporal:
  validFrom: 2026-01-15T00:00:00Z          # When fact becomes valid
  validUntil: null                          # When fact expires (null = indefinite)
  recordedAt: 2026-01-15T10:30:00Z         # When recorded (transaction time)
  ttl: P90D                                 # Time-to-live (ISO 8601 duration)
  decay:
    model: exponential                      # Decay model
    halfLife: P7D                          # Half-life duration
    currentStrength: 0.85                   # Current strength (0-1)
  accessCount: 5                            # Times accessed
  lastAccessed: 2026-01-20T14:22:00Z       # Last access time

# === OPTIONAL: Provenance ===
provenance:
  sourceType: user_explicit                 # How the concept was created
  sourceRef: conversation:conv_456          # Reference to source
  agent: claude-3-opus                      # Creating agent
  confidence: 0.95                          # Confidence score (0-1)
  trustLevel: user_stated                   # Trust classification

# === OPTIONAL: Embedding ===
embedding:
  model: text-embedding-3-small             # Embedding model
  modelVersion: "2024-01"                   # Model version
  dimensions: 1536                          # Vector dimensions
  sourceText: "User prefers dark mode"      # Text that was embedded
  # Note: Actual vectors stored externally via vectorUri

# === OPTIONAL: Aliases ===
aliases:
  - "Dark Mode Preference"
  - "UI Theme Choice"

# === OPTIONAL: Extensions ===
extensions:
  subcog:
    domain: user
    hash: sha256:abc123...
  custom_provider:
    custom_field: value
---
```

### 5.3 Relationship Syntax

Typed relationships are authoritative in the frontmatter `relationships[]` array and mirrored in the body as standard markdown links under a `## Relationships` section, one per line:

```markdown
## Relationships

- relates-to [Other Concept](/semantic/other-concept.md)
- derived-from [Source Incident](/episodic/source-incident.md)
- supersedes [Old Policy](/semantic/old-policy.md)
```

The corresponding frontmatter:

```yaml
relationships:
  - type: relates-to
    target: /semantic/other-concept.md
  - type: derived-from
    target: /episodic/source-incident.md
  - type: supersedes
    target: /semantic/old-policy.md
```

Each line is `- <type> [Text](<target>)`, where `<type>` is a kebab-case relationship type and `<target>` is a bundle-relative path to the target concept or a `urn:mif:` identifier (see §8). Every frontmatter `relationships` entry MUST have a corresponding body markdown link in the `## Relationships` section, and every such body link maps back to a frontmatter entry. Entity references are declared in the frontmatter `entities[]` array (see 7.5).

When the target is a concept in the same bundle, `target` SHOULD be its
bundle-relative path, not its `urn:mif:<uuid>`. The body mirror then carries a
link that OKF consumers and Markdown tools can follow
([Invariant 3](#invariants)). `urn:mif:` targets SHOULD be reserved for
concepts outside the bundle. The frontmatter entry and its body line carry the
same target, so this choice is made once, in frontmatter.

A path that begins with `/` starts at the root of the bundle. Any other path starts at
the folder of the concept that holds the relationship, as in Markdown.

The path of a concept file SHOULD NOT contain spaces or brackets. A target with a
space is not a link in CommonMark. A parenthesis without its partner ends the link too
early, so that its body line never matches the frontmatter.

#### 5.3.1 Links to Another Bundle

A bundle MAY declare the bundles it links to, in `.mif/config.yaml`:

```yaml
# .mif/config.yaml
linked_bundles:
  - name: universe
    location: ../universe
  - name: house-style
    location: https://example.org/bundles/house-style/
```

| Key | Required | Description |
| --- | --- | --- |
| `name` | Yes | Kebab-case token, unique in the list. A tool names the bundle by it in a report |
| `location` | Yes | The root of the linked bundle (§3.3): a path, or an absolute URI. A relative path is relative to the root of the bundle that declares it |

A `urn:mif:<uuid>` relationship target names the concept whose frontmatter
`id` is that UUID. The two are compared without regard to letter case. A tool
that resolves such a target:

1. looks for the concept in the bundle that holds the relationship;
2. then looks in each bundle of `linked_bundles`, in the order declared, and
   takes the first that holds the concept;
3. looks nowhere else. The `linked_bundles` of a linked bundle are not
   followed.

A target that does not resolve is kept as written, and the concept that holds
it stays valid. A tool MUST NOT refuse a concept, or drop a relationship,
because a `urn:mif:` target did not resolve. A validator SHOULD report the
target, as it reports a broken path link.

A tool that cannot read a `location` (the folder is not there, or the tool
does not read that URI scheme) treats that bundle as holding nothing, and
SHOULD report the bundle by `name`. A concept that it then finds in a later bundle
can differ from the one that a tool with access to the unread bundle finds. A `location` that is the root of the
declaring bundle, or a folder that holds it, is not another bundle: a tool
SHOULD NOT read it, and SHOULD report it in the same way. When more than one linked bundle holds the
UUID, the first in the order declared is the answer, and a validator SHOULD
report the others.

Resolving is OPTIONAL. A tool that does not resolve links to another bundle
leaves each `urn:mif:` target as it is. A tool that says it resolves them MUST
follow the steps above.

The frontmatter entry and its body line keep the `urn:mif:<uuid>` target
whether or not it resolves. A tool MAY show a resolved target as a link to the
concept's file.

The reserved sub-namespaces of `urn:mif:` (§6.1) never name a concept, and
this rule does not apply to them. §7.4 says how an entity is found.

### 5.4 Citations (Level 3)

Citations provide structured references to external sources that inform, support, or relate to the concept content. Citations are a Level 3 (Full) optional feature.

#### 5.4.1 Frontmatter Schema

```yaml
# === OPTIONAL: Citations (Level 3) ===
citations:
  - "@type": Citation                      # REQUIRED: object type
    citationType: article                  # REQUIRED: Source category
    title: "Memory Systems in AI Agents"   # REQUIRED: Citation title
    url: https://arxiv.org/abs/2024.12345  # REQUIRED: Valid URL
    citationRole: supports                 # REQUIRED: Relationship to the concept
    author: "Jane Smith"                   # OPTIONAL: string, EntityReference, or array of EntityReference
    date: 2024-06-15                       # OPTIONAL: Publication date
    accessed: 2026-01-20                   # OPTIONAL: Access date
    relevance: 0.95                        # OPTIONAL: Relevance score (0-1)
    note: "Foundational paper on semantic memory"  # OPTIONAL: Annotation
```

#### 5.4.2 Citation Fields

| Field | Required | Type | Description |
| --- | --- | --- | --- |
| `@type` | REQUIRED | Const | Always `Citation` |
| `citationType` | REQUIRED | Enum | Source category (see 5.4.3) |
| `title` | REQUIRED | String | Citation title |
| `url` | REQUIRED | URI | Valid URL or URI |
| `citationRole` | REQUIRED | Enum | Relationship to the concept (see 5.4.4) |
| `author` | OPTIONAL | EntityReference, array of EntityReference, or String | One or more entity references, or plain text |
| `date` | OPTIONAL | Date | Publication date (ISO 8601) |
| `accessed` | OPTIONAL | Date | Access date (ISO 8601) |
| `relevance` | OPTIONAL | Decimal | Relevance score (0.0-1.0) |
| `note` | OPTIONAL | String | Free-form annotation |

#### 5.4.3 Citation Types

| Type | Description | Example |
| --- | --- | --- |
| `article` | Journal article, blog post | arXiv paper, Medium article |
| `book` | Published book | O'Reilly book, academic text |
| `paper` | Conference/research paper | ACM paper, IEEE publication |
| `website` | General website | Documentation site, homepage |
| `documentation` | Technical documentation | API docs, user guides |
| `repository` | Code repository | GitHub repo, GitLab project |
| `video` | Video content | YouTube tutorial, conference talk |
| `podcast` | Podcast episode | Tech podcast, interview |
| `specification` | Technical specification | W3C spec, RFC document |
| `dataset` | Data source | Kaggle dataset, research data |
| `tool` | Software tool or service | SaaS product, CLI tool |
| `other` | Miscellaneous source | Catch-all category |

Custom types MAY use namespace prefixes: `acme:internal-memo`, `research:lab-notes`

#### 5.4.4 Citation Roles

| Role | Description | Use Case |
| --- | --- | --- |
| `supports` | Provides supporting evidence | Confirming research, alignment |
| `refutes` | Contradicts or disputes | Opposing viewpoint, correction |
| `background` | General context/reference | Related reading, foundation |
| `methodology` | Method or approach source | Technique borrowed, framework |
| `contradicts` | Conflicts with claims | Disagreement, alternative view |
| `extends` | Builds upon cited work | Evolution, expansion |
| `derived` | Direct derivation source | Adapted from, based on |
| `source` | Primary source material | Original data, quote |
| `example` | Illustrative example | Case study, demo |
| `review` | Critical review/analysis | Critique, evaluation |

Custom roles MAY use namespace prefixes: `research:replicates`, `legal:cites-precedent`

#### 5.4.5 Body Section Syntax

An optional `## Citations` section MAY appear in the concept body for detailed annotations. When present, corresponding entries MUST exist in frontmatter.

```markdown
## Citations

- [Memory Systems in AI Agents](https://arxiv.org/abs/2024.12345) by Jane Smith (2024)
  - **Type**: article
  - **Role**: supports
  - **Relevance**: 0.95
  - Foundational paper on semantic memory structures. Introduces bi-temporal
    model that informed MIF's temporal design.

- [JSON-LD 1.1](https://www.w3.org/TR/json-ld11/) by W3C
  - **Type**: documentation
  - **Role**: background
  - **Accessed**: 2026-01-18
  - Reference for the JSON-LD projection format.
```

#### 5.4.6 Author Entity References

A citation `author` MAY be plain text or one or more `EntityReference` objects (see 7.5):

```yaml
# Plain text
author: "Jane Smith et al."

# Single author as an entity reference
author:
  "@type": EntityReference
  entity:
    "@id": urn:mif:entity:person:jane-smith
  entityType: Person
  name: Jane Smith

# Multiple authors
author:
  - "@type": EntityReference
    entity: { "@id": urn:mif:entity:person:jane-smith }
    entityType: Person
    name: Jane Smith
  - "@type": EntityReference
    entity: { "@id": urn:mif:entity:organization:anthropic }
    entityType: Organization
    name: Anthropic
```

#### 5.4.7 Citation Validation

Implementations SHOULD validate citations according to these rules:

##### Required Field Constraints

| Field | Constraint |
| --- | --- |
| `@type` | MUST be `Citation` |
| `citationType` | MUST be a value from Section 5.4.3 or a custom namespaced type (e.g., `acme:memo`) |
| `title` | MUST be a non-empty string |
| `url` | MUST be a valid URI (http, https, or custom schemes) |
| `citationRole` | MUST be a value from Section 5.4.4 or a custom namespaced role (e.g., `legal:precedent`) |

##### Optional Field Constraints

| Field | Constraint |
| --- | --- |
| `author` | SHOULD be an `EntityReference` (or array of them) or plain text |
| `date` | MUST be ISO 8601 date format (`YYYY-MM-DD`) |
| `accessed` | MUST be ISO 8601 date format (`YYYY-MM-DD`) |
| `relevance` | MUST be decimal between 0.0 and 1.0 inclusive |
| `note` | MUST be 1000 characters or fewer; longer notes SHOULD use the body section |

##### Validation Errors

This table is for a tool that imports citations from another system. A tool MAY repair
a value as the table says. The citation that it writes MUST meet the constraints above:
a citation that does not meet them is not valid MIF.

| Error | Severity | Action on import |
| --- | --- | --- |
| Missing required field | Error | Reject citation |
| Invalid `citationType` value | Warning | Write `citationType: other` |
| Invalid `citationRole` value | Warning | Write `citationRole: background` |
| Malformed URL | Error | Reject citation |
| `relevance` out of range | Warning | Clamp to 0.0-1.0 |
| Invalid date format | Warning | Leave the date out, and keep its text in `note` |

### 5.6 Compression (Level 3)

Compression replaces the body of a large concept with a summary, so that a reader or a tool loads less text. It is typically applied by a maintenance process.

#### 5.6.1 Compression Fields

| Field | Required | Type | Description |
| --- | --- | --- | --- |
| `summary` | OPTIONAL | String | Concise 2-3 sentence summary (max 500 characters) |
| `compressedAt` | OPTIONAL | DateTime | When compression was applied (ISO 8601) |

##### Frontmatter Schema

```yaml
# === OPTIONAL: Compression (Level 3) ===
summary: "User prefers dark mode for reduced eye strain during extended coding sessions. Applies to IDE, terminal, and web applications."
compressedAt: 2026-01-24T10:00:00Z
```

#### 5.6.2 Compression Criteria

Implementations MAY apply compression when concepts meet these criteria:

| Condition | Threshold |
| --- | --- |
| Age AND Size | Age > 30 days AND content > 100 lines |
| Decay AND Size | Strength `< 0.3` AND content > 100 lines |

#### 5.6.3 Compression Behavior

- The `content` field SHOULD be replaced with the compressed summary
- The `## Relationships` section of the body MUST be kept, because it mirrors the
  frontmatter relationships (§5.3)
- The original `content` SHOULD be kept, in `extensions.original_content` or in
  another place that the implementation documents. Without it, the original text is lost
- The `summary` field contains the generated summary text
- The `compressedAt` timestamp indicates when compression occurred
- Compressed concepts retain all other metadata (relationships, entities, etc.)

#### 5.6.4 Compression Validation

| Field | Constraint |
| --- | --- |
| `summary` | MUST be 500 characters or fewer |
| `compressedAt` | MUST be ISO 8601 datetime format |

---

## 6. JSON-LD Projection (derived)

> **Markdown is canonical ([Invariant 2](#invariants)).** The JSON-LD form below is a *derived*
> projection: regenerate it from the `.md` source with `scripts/mif_convert.py`.
> It uses the `.jsonld` extension and MUST NOT use `.md` (so OKF's `*.md` glob never ingests it) and
> MUST round-trip losslessly back to markdown. If the two disagree, markdown wins.

### 6.1 Structure

```json
{
  "@context": "https://mif-spec.dev/schema/context.jsonld",
  "@type": "Concept",
  "@id": "urn:mif:550e8400-e29b-41d4-a716-446655440000",

  "content": "User prefers dark mode for all applications",
  "conceptType": "semantic",
  "title": "Dark Mode Preference",

  "created": "2026-01-15T10:30:00Z",
  "modified": "2026-01-20T14:22:00Z",
  "timestamp": "2026-01-20T14:22:00Z",

  "namespace": "semantic/preferences",
  "tags": ["preference", "ui", "accessibility"],

  "entities": [...],
  "relationships": [...],
  "temporal": {...},
  "provenance": {...},
  "embedding": {...},
  "extensions": {...}
}
```

The projection always includes the OKF-legible mirror field `timestamp` (the
value of `modified`, or `created` when there is no `modified`). When the source
has a `summary`, it also includes `description` (mapped from `summary`). These
are derived mirrors of the canonical frontmatter; markdown remains
authoritative.

**Identifiers.** A concept's `@id` is `urn:mif:<uuid>`, where `<uuid>` is the
concept's frontmatter `id` (§4.1). Any `urn:mif:` reference to a concept,
including a relationship `target`, MUST use this form. The following
sub-namespaces of `urn:mif:` are reserved and never identify a concept:
`urn:mif:entity:…` (entities, §7), `urn:mif:agent:…` and `urn:mif:activity:…`
(provenance, §12), `urn:mif:conversation:…` (provenance sources, §12),
`urn:mif:vector:…` (embedding vectors, §11), and `urn:mif:bundle:…` (bundles, in the
[Container Profile](docs/CONTAINER-PROFILE.md)). Because a UUID can never equal a
sub-namespace name, a consumer distinguishes a concept URN by whether the
remainder after `urn:mif:` parses as a UUID.

### 6.2 Full Example

```json
{
  "@context": "https://mif-spec.dev/schema/context.jsonld",
  "@type": "Concept",
  "@id": "urn:mif:550e8400-e29b-41d4-a716-446655440000",

  "content": "User prefers dark mode for all applications. This applies to:\n- IDE themes\n- Terminal colors\n- Web applications\n- Mobile apps\n\n## Relationships\n\n- relates-to [High Contrast Preference](/semantic/preferences/high-contrast-preference.md)\n- supersedes [Light Mode Preference](/semantic/preferences/light-mode-preference.md)",
  "conceptType": "semantic",
  "title": "Dark Mode Preference",

  "created": "2026-01-15T10:30:00Z",
  "modified": "2026-01-20T14:22:00Z",
  "timestamp": "2026-01-20T14:22:00Z",

  "ontology": {
    "@type": "OntologyReference",
    "id": "mif-base",
    "version": "1.0.0"
  },

  "namespace": "semantic/preferences",
  "tags": ["preference", "ui", "accessibility"],
  "aliases": ["Dark Mode Preference", "UI Theme Choice"],

  "entities": [
    {
      "@type": "EntityReference",
      "entity": {"@id": "urn:mif:entity:person:jane-doe"},
      "role": "subject"
    },
    {
      "@type": "EntityReference",
      "entity": {"@id": "urn:mif:entity:concept:dark-mode"},
      "role": "topic"
    }
  ],

  "relationships": [
    {
      "type": "relates-to",
      "target": "/semantic/preferences/high-contrast-preference.md",
      "strength": 0.85
    },
    {
      "type": "supersedes",
      "target": "/semantic/preferences/light-mode-preference.md"
    }
  ],

  "temporal": {
    "@type": "TemporalMetadata",
    "validFrom": "2026-01-15T00:00:00Z",
    "validUntil": null,
    "recordedAt": "2026-01-15T10:30:00Z",
    "ttl": "P90D",
    "decay": {
      "model": "exponential",
      "halfLife": "P7D",
      "currentStrength": 0.85
    },
    "accessCount": 5,
    "lastAccessed": "2026-01-20T14:22:00Z"
  },

  "provenance": {
    "@type": "prov:Entity",
    "sourceType": "user_explicit",
    "wasGeneratedBy": {
      "@id": "urn:mif:activity:extraction:mem-001",
      "@type": "prov:Activity",
      "wasAssociatedWith": {
        "@id": "urn:mif:agent:claude-3-opus",
        "@type": "prov:SoftwareAgent"
      }
    },
    "wasDerivedFrom": {
      "@id": "urn:mif:conversation:conv-456"
    },
    "wasAttributedTo": {
      "@id": "urn:mif:entity:person:jane-doe"
    },
    "confidence": 0.95,
    "trustLevel": "user_stated"
  },

  "embedding": {
    "@type": "EmbeddingReference",
    "model": "text-embedding-3-small",
    "modelVersion": "2024-01",
    "dimensions": 1536,
    "sourceText": "User prefers dark mode for all applications",
    "vectorUri": "urn:mif:vector:550e8400-e29b-41d4-a716-446655440000"
  },

  "citations": [
    {
      "@type": "Citation",
      "citationType": "article",
      "citationRole": "supports",
      "title": "Dark Mode UI Benefits for Developer Productivity",
      "url": "https://example.com/dark-mode-research",
      "author": {
        "@type": "EntityReference",
        "entity": {"@id": "urn:mif:entity:person:jane-smith"},
        "entityType": "Person",
        "name": "Jane Smith"
      },
      "date": "2024-03-15",
      "accessed": "2026-01-18",
      "relevance": 0.92,
      "note": "Research supporting dark mode preference for reduced eye strain"
    }
  ],

  "extensions": {
    "subcog": {
      "domain": "user",
      "hash": "sha256:4c04b32ddc2053b5..."
    }
  }
}
```

---

## 7. Entity Types

MIF provides an **extensible entity type system**. Implementations SHOULD support the core types for interoperability, but MAY define custom types for domain-specific needs.

### 7.1 Entity Type Architecture

Entity types are **not hard-coded**. They are defined in bundle configuration and can be extended per-project:

```yaml
# .mif/config.yaml
entity_types:
  # Core types (RECOMMENDED for interoperability)
  - name: Person
    description: Human individual
    icon: 👤
    color: blue
  - name: Organization
    description: Company, team, or group
    icon: 🏢
    color: purple
  - name: Technology
    description: Tool, language, or framework
    icon: 🔧
    color: green
  - name: Concept
    description: Abstract idea or topic
    icon: 💡
    color: yellow
  - name: File
    description: Document or code file
    icon: 📄
    color: gray

  # Custom types (domain-specific)
  - name: Project
    description: Work initiative or product
    icon: 📦
    color: orange
  - name: Event
    description: Meeting, deadline, or occurrence
    icon: 📅
    color: red
  - name: Location
    description: Physical or virtual place
    icon: 📍
    color: teal
```

The `name` here is a display name. In a concept, `entityType` holds one of the five
core names exactly as written, or a custom type in lowercase with hyphens and
without a prefix: `Project` is written `project`, and `BoardGame` is written
`board-game`.

These entries are not the `entity_types` of an ontology file (§10.8.3), although the
key has the same name. An ontology's entity types always use lowercase names and
have a `base`.

### 7.2 Core Entity Types (Recommended)

For maximum interoperability, implementations SHOULD recognize these five core types:

| Type | Description | Example | URI |
| --- | --- | --- | --- |
| `Person` | Human individual | User, team member | `mif:Person` |
| `Organization` | Company, team, or group | Acme Corp | `mif:Organization` |
| `Technology` | Tool, language, or framework | Python, React | `mif:Technology` |
| `Concept` | Abstract idea or topic | Dark Mode | `mif:Concept` |
| `File` | Document or code file | src/main.py | `mif:File` |

The URI applies where the type is written as `@type`. The value of `entityType` stays text
in RDF: `Person`, not `mif:Person`.

`mif:Concept` is also the class of every MIF document (§6). An entity whose type is
`Concept` is an abstract idea; its `urn:mif:entity:` identifier tells the two apart.

### 7.3 Custom Entity Types

Providers MAY define additional entity types using namespaced URIs. In a concept's
`entityType`, this type is written `animal` (§7.1):

```yaml
# Custom type definition
entity_types:
  - name: Animal
    namespace: farm        # Results in URI: farm:Animal
    description: Livestock or pet
    properties:
      - name: breed
        type: string
      - name: birth_date
        type: date
      - name: registry_id
        type: string
```

#### JSON-LD representation of custom types

```json
{
  "@context": [
    "https://mif-spec.dev/schema/context.jsonld",
    {"farm": "https://example.org/farm/"}
  ],
  "@type": "farm:Animal",
  "@id": "urn:mif:entity:animal:sheep-001",
  "name": "Dolly",
  "farm:breed": "Dorper",
  "farm:birth_date": "2025-03-15"
}
```

#### 7.3.1 Entity Subtyping (`subtype_of`)

An entity type MAY declare `subtype_of`, naming one or more parent entity types it
specializes. A subtype is **substitutable** for any of its supertypes wherever the
supertype is admissible — most notably a relationship endpoint domain: an edge whose
`from`/`to` names a parent type also admits any of its subtypes. `subtype_of` is
declared on an entity type in an ontology file (§10.8.3):

```yaml
entity_types:
  - name: incident-report
    base: episodic
  - name: security-incident
    base: episodic
    subtype_of: [incident-report]   # substitutable wherever incident-report is admissible
```

Rules (enforced by `scripts/validate-ontologies.py`):

- Every parent MUST resolve to a declared entity type — in this ontology, or in
  one it `extends` (resolved across the full extends chain, §10.8.7).
- A subtype's `required` set MUST include every `required` field of each parent
  (substitutability). A subtype SHOULD add, not retype, parent fields (retyping is
  not machine-checked).
- The `subtype_of` graph MUST be acyclic, and a type cannot be its own subtype.

`subtype_of` is optional and additive; ontologies that omit it are unaffected. It
projects to JSON-LD as `mif:subtypeOf` (a set of entity-type `@id`s).

### 7.4 Entity Schema

**Markdown (in `.mif/entities/` directory):**

```yaml
# .mif/entities/person/jane-doe.yaml
id: jane-doe
type: Person
name: Jane Doe
aliases:
  - J. Doe
  - jdoe
properties:
  email: jane@example.com
  role: Engineer
```

#### JSON-LD

```json
{
  "@context": "https://mif-spec.dev/schema/context.jsonld",
  "@type": "Person",
  "@id": "urn:mif:entity:person:jane-doe",
  "name": "Jane Doe",
  "aliases": ["J. Doe", "jdoe"],
  "properties": {
    "email": "jane@example.com",
    "role": "Engineer"
  }
}
```

#### Finding an entity

A relationship target `urn:mif:entity:<type>:<id>` names the entity whose record has
that `type` and that `id`. The type in the target is in lowercase with hyphens, as
§7.1 says for a custom type, and the core types are written that way too: a record with
`type: HarborPilot` and `id: ada-reyes` is `urn:mif:entity:harbor-pilot:ada-reyes`.

A concept that describes the entity (§7.6) claims it too. Its `entity.entity_id` is the
full identifier, or only the `<id>`: with `entity_type: harbor-pilot`, the short
`entity_id: ada-reyes` names the same entity. A value that starts with `urn:` or contains
`://` is never a short form.

A tool looks for the entity in the bundle that holds the relationship: in the records
of `.mif/entities/`, and in the concepts that describe entities. It does not look in
linked bundles.

One entity SHOULD have one claim in a bundle. Several files claim it when their
identifiers are the same, whether written short or in full. None of them holds then: the
entity counts as found, but a tool does not judge it as the end of a relationship
(§10.8.8). A tool that checks concepts against their ontologies MUST report the identifier
(§4.3).

### 7.5 Entity References in Concepts

Entity references are declared in the frontmatter `entities[]` array as `EntityReference` objects.

#### Frontmatter

```yaml
entities:
  - "@type": EntityReference
    entity: { "@id": urn:mif:entity:person:jane-doe }
    entityType: Person
    name: Jane Doe
    role: mentions
  - "@type": EntityReference
    entity: { "@id": urn:mif:entity:technology:python }
    entityType: Technology
    name: Python
    role: uses
```

#### JSON-LD

```json
"entities": [
  {
    "@type": "EntityReference",
    "entity": {"@id": "urn:mif:entity:person:jane-doe"},
    "entityType": "Person",
    "name": "Jane Doe",
    "role": "mentions"
  },
  {
    "@type": "EntityReference",
    "entity": {"@id": "urn:mif:entity:technology:python"},
    "entityType": "Technology",
    "name": "Python",
    "role": "uses"
  }
]
```

### 7.6 The Entity a Concept Describes

A concept can describe one entity of a type that its ontology defines. The singular
`entity` block holds that entity's data. It is not the `entities` array (§7.5), which
lists the entities that a concept mentions.

| Field | Required | Type | Description |
| --- | --- | --- | --- |
| `name` | REQUIRED | String | Human-readable name |
| `entity_type` | OPTIONAL | String | The entity type, by the name that the ontology gives it (§10.8.3): lowercase with hyphens |
| `entity_id` | OPTIONAL | String | Identifier of the entity: the full `urn:mif:entity:<type>:<id>`, or only its `<id>` beside an `entity_type` (§7.4) |

All other keys are fields that the ontology's entity type declares, directly or through
its traits:

```yaml
type: semantic
ontology:
  id: regenerative-agriculture
entity:
  name: North pasture
  entity_type: field
  entity_id: north-pasture     # urn:mif:entity:field:north-pasture
  acres: 30
  farm_id: hillside-farm
```

The ontology describes these fields, and a tool that has the ontology MAY check them.
The MIF schema checks only the three fields in the table. All fields are in the JSON-LD
document. What is in the RDF that is made from it depends on the contexts that the document
names:

- With the context of its ontology (§14.3), each field that the ontology defines has an
  address of its own (§10.8.9), whatever its name is.
- With the MIF context alone, a name that is not a MIF term, such as `acres`, is left out,
  and one that is, such as `summary`, gets the meaning of that term. `id` is then the
  identifier of the entity and `type` its class. If one of them is not text, the whole
  concept cannot be converted to RDF. An ontology SHOULD NOT use these two names.

---

## 8. Relationship Types

MIF provides an **extensible relationship type system**. Implementations SHOULD support the core types for interoperability, but MAY define custom relationship types for domain-specific needs.

### 8.1 Relationship Type Architecture

Relationship types are **not hard-coded**. They are defined in bundle configuration and can be extended per-project:

```yaml
# .mif/config.yaml
relationship_types:
  # Core types (RECOMMENDED for interoperability)
  - name: RelatesTo
    description: General semantic relationship
    symmetric: true
    icon: 🔗
  - name: DerivedFrom
    description: Concept created based on source
    inverse: Derives
    icon: ⬅️
  - name: Supersedes
    description: Replaces an older concept
    inverse: SupersededBy
    icon: ⏫
  - name: ConflictsWith
    description: Contradicts another concept
    symmetric: true
    icon: ⚠️
  - name: PartOf
    description: Component of a larger whole
    inverse: Contains
    icon: 🧩
  - name: Implements
    description: Realizes a concept or pattern
    inverse: ImplementedBy
    icon: ✅
  - name: Uses
    description: Utilizes a technology or tool
    inverse: UsedBy
    icon: 🔧
  - name: Created
    description: The concept created the target
    inverse: CreatedBy
    icon: ✍️
  - name: MentionedIn
    description: Referenced within a concept
    inverse: Mentions
    icon: 📎

  # Custom types (domain-specific)
  - name: Reinforces
    namespace: subcog
    description: Strengthens confidence in another concept
    inverse: ReinforcedBy
    icon: 💪
  - name: Contradicts
    namespace: subcog
    description: Provides evidence against another concept
    inverse: ContradictedBy
    icon: ❌
  - name: BreedsWith
    namespace: farm
    description: Animal breeding relationship
    symmetric: false
    properties:
      - name: breeding_date
        type: date
      - name: success
        type: boolean
```

#### 8.1.1 Type Tokens

A declared `name` is a PascalCase display name, as
`schema/relationship-types-config.schema.json` requires. An `inverse` SHOULD have the
same form; the schema does not check it. The token that is
stored in frontmatter `relationships[].type`, written in the body mirror
(§5.3), and emitted in JSON-LD is derived from it mechanically:

1. Insert a hyphen before every uppercase letter except the first character,
   then lowercase the result: `DerivedFrom` → `derived-from`,
   `ConflictsWith` → `conflicts-with`, `Uses` → `uses`.
2. If the declaration has a `namespace`, prefix the token with
   `<namespace>:`. For example, `name: BreedsWith` with `namespace: farm`
   becomes `farm:breeds-with`. Core types have no namespace and no prefix. A
   declaration without a `namespace` names the core type, or the type that an
   ontology defines, with the same token: `RealizedBy` names `realized-by`.
3. An `inverse` maps by the same rule, under the same namespace prefix as its
   type: `Derives` (inverse of `DerivedFrom`) becomes `derives`, and
   `ReinforcedBy` (inverse of `subcog`'s `Reinforces`) becomes
   `subcog:reinforced-by`. A symmetric type is its own inverse.

Every token produced this way matches the schema's `Relationship.type`
pattern, `^[a-z0-9][a-z0-9-]*(:[a-z0-9][a-z0-9-]*)?$`. Rule 1 splits at every
capital, so names SHOULD NOT contain consecutive capitals: write `HttpProxy`
(→ `http-proxy`), not `HTTPProxy` (→ `h-t-t-p-proxy`).

A relationship SHOULD be stored in the forward direction. Only the nine core types
of §8.2 have published `mif:` IRIs; the tokens of their inverses, such as
`superseded-by`, have none.

##### Relationships that an ontology defines

An ontology file defines relationships of its own (§10.8.8). Such a relationship
is written as the ontology names it, in lowercase with hyphens and without a prefix:
`uses-claim`, `located-on`. The concept's `ontology` reference (§4.3) gives the name
its meaning. A name with an underscore does not match the token pattern above, so a concept
cannot use it. A tool does not turn `part_of` into `part-of`, and SHOULD report such a name.

In RDF, such a name has an address of its ontology (§10.8.9), if the JSON-LD document names
the context of that ontology (§14.3). With the MIF context alone, it becomes an address in
the MIF namespace, for example `https://mif-spec.dev/ns/located-on`. The MIF vocabulary does
not define that address, and two ontologies that use one name for different things get the
same one. A name that is a term of the MIF context, such as `author`, then gets the address
of that term.

### 8.2 Core Relationship Types (Recommended)

For maximum interoperability, implementations SHOULD recognize these nine core types:

| Type | Description | Inverse | Symmetric |
| --- | --- | --- | --- |
| `RelatesTo` | General relationship | `RelatesTo` | Yes |
| `DerivedFrom` | Created based on source | `Derives` | No |
| `Supersedes` | Replaces older concept | `SupersededBy` | No |
| `ConflictsWith` | Contradicts another concept | `ConflictsWith` | Yes |
| `PartOf` | Component of larger whole | `Contains` | No |
| `Implements` | Realizes a concept/pattern | `ImplementedBy` | No |
| `Uses` | Utilizes a technology/tool | `UsedBy` | No |
| `Created` | The concept created the target | `CreatedBy` | No |
| `MentionedIn` | Referenced in concept | `Mentions` | No |

#### Which Declaration Holds

Both a declaration in `.mif/config.yaml` and the definition in an ontology (§10.8.8) can state the
`symmetric`, the `inverse` and the `weight` of a relationship type. The table above fixes the
first two for the core types, whatever a bundle or an ontology states. For all else, each field
comes from the first of these that states it:

1. The declaration in the `.mif/config.yaml` of the bundle, if it gives the same type (§8.1.1).
2. The ontology of the concept that has the relationship, with its chain (§10.8.7). The
   ontology of the target has no part in this. A field in conflict counts as not stated.
3. The default: the type is not symmetric, has no inverse name, and has the weight 1.

A field is stated where it is written. A default in a schema is not a statement.

`symmetric` is settled first. A symmetric type is its own inverse, whatever states another one.

`weight` is a number from 0 to 1. It says how much following a relationship of this type is worth,
against other types. As 1 is the default, a weight can only put a type below the others:

```yaml
# .mif/config.yaml
relationship_types:
  - name: RelatesTo      # a core type
    weight: 0.3
  - name: LocatedOn      # `located-on` of the ontology
    weight: 0.5
```

- A tool that ranks by relationship type SHOULD use these weights, and SHOULD NOT put its own
  in their place unless its user asks for that.
- `weight` is about the type, and `strength` (§8.5) about one relationship. A tool that uses both
  SHOULD multiply them. An absent `strength` counts as 1 here. A weight is no confidence.
- An `inverse` is a name for display. A tool SHOULD NOT write an inverse relationship into a
  concept, because it follows from the one that is there.
- A tool SHOULD report a `symmetric` or an `inverse` that does not hold for a core type, and
  an `inverse` of a symmetric type that is not the type itself. It SHOULD follow `symmetric`.

### 8.3 Custom Relationship Types

Providers MAY define additional relationship types using namespaced URIs:

```yaml
# .mif/config.yaml
namespaces:
  farm: https://example.org/farm/   # the IRI of the prefix; ends with / or #
relationship_types:
  - name: BreedsWith
    namespace: farm           # Results in type token: farm:breeds-with (§8.1.1)
    description: Animal breeding relationship
    symmetric: false
    properties:
      - name: breeding_date
        type: date
      - name: success
        type: boolean
```

A property can limit its values: `enum` lists the values that a `string` may have, and
`range` gives the lowest and the highest value of an `integer` or a `decimal`, for example
`range: [0.0, 1.0]`. A `date` has the form `YYYY-MM-DD`.

`namespaces` gives each prefix its IRI. The converter writes it into the `@context` of
the projection: `emit-jsonld` always, and `to-jsonld` when `--bundle` names the bundle. A
prefix without an entry is not expanded: RDF then has the address `farm:breeds-with`
itself, which leads nowhere. An IRI SHOULD end with `/` or `#`, because JSON-LD does not
expand the prefix otherwise. A prefix has only lowercase letters and digits, and starts
with a letter. It SHOULD NOT be a term of the MIF context, such as `title`, because it
would replace that term.

Once a bundle has the key `relationship_types`, each type with a prefix that its concepts
use MUST be declared there, as a type or as the `inverse` of one. The core types (§8.2)
need no declaration.

#### JSON-LD representation of custom relationship types

```json
{
  "@context": [
    "https://mif-spec.dev/schema/context.jsonld",
    {"farm": "https://example.org/farm/"}
  ],
  "relationships": [
    {
      "type": "farm:breeds-with",
      "target": "urn:mif:entity:animal:ram-001",
      "strength": 1.0,
      "metadata": {
        "farm:breeding_date": "2025-10-15",
        "farm:success": true
      }
    }
  ]
}
```

### 8.4 Relationship Schema

#### Markdown syntax

Relationships are mirrored in the body as standard markdown links under a `## Relationships` section:

```markdown
## Relationships

- relates-to [Other Concept](/semantic/other-concept.md)
- derived-from [Source Concept](/episodic/source-concept.md)
- supersedes [Old Concept](/semantic/old-concept.md)
- conflicts-with [Contradicting Concept](/semantic/contradicting-concept.md)
- part-of [Parent Concept](/semantic/parent-concept.md)
```

Each line is `- <type> [Text](<target>)`. The type is a kebab-case token derived from the configured type name (§8.1.1); the target is a bundle-relative path to the target concept or a `urn:mif:` identifier. The frontmatter `relationships[]` array is authoritative; the body links are its OKF-legible mirror.

Same-bundle targets SHOULD be bundle-relative paths, with `urn:mif:` targets reserved for out-of-bundle concepts (§5.3). §5.3.1 says how a tool finds such a concept.

The matching frontmatter (one entry per body link):

```yaml
relationships:
  - type: relates-to
    target: /semantic/other-concept.md
  - type: derived-from
    target: /episodic/source-concept.md
  - type: supersedes
    target: /semantic/old-concept.md
  - type: conflicts-with
    target: /semantic/contradicting-concept.md
  - type: part-of
    target: /semantic/parent-concept.md
```

#### JSON-LD schema

The JSON-LD projection carries each `target` unchanged from frontmatter. A
same-bundle target stays a bundle-relative path; only an out-of-bundle target
is a `urn:mif:<uuid>`:

```json
"relationships": [
  {
    "type": "derived-from",
    "target": "/episodic/source-concept.md",
    "strength": 0.9,
    "metadata": {
      "reason": "Extracted key insight",
      "extractedAt": "2026-01-15T10:30:00Z"
    }
  }
]
```

### 8.5 Relationship Properties

| Property | Type | Required | Description |
| --- | --- | --- | --- |
| `type` | String | Yes | Type identifier (kebab-case; optional `ns:` prefix) |
| `target` | String | Yes | Bundle-relative path to the target concept, or a `urn:mif:` identifier (resolved as §5.3.1 says) |
| `strength` | Decimal | No | Relationship strength (0.0-1.0) |
| `metadata` | Object | No | Additional relationship metadata. An ontology can say which keys a relationship takes (§10.8.8) |

#### When a Relationship Holds

Two keys in `metadata` say when the relationship holds. Each is a date-time with a zone, or
null, as the keys of the same names are for a concept (§9.1). They work for every
relationship type:

```yaml
relationships:
  - type: uses
    target: /semantic/old-library.md
    metadata:
      validFrom: 2026-02-01T00:00:00Z
      validUntil: 2026-06-01T00:00:00Z
```

- The relationship holds from `validFrom` until just before `validUntil`. A key that is absent
  or null sets no limit on its side.
- If both are there, `validUntil` SHOULD be later than `validFrom`. Otherwise the relationship
  holds at no time, and a validator SHOULD report it.
- The two keys are about the relationship alone. They do not change when its concepts hold,
  and a relationship to a concept that has ended still holds. So `supersedes` goes on pointing
  at what was replaced.
- The two keys are always allowed. An ontology that lists the metadata of a relationship (§10.8.8) does
  not have to name them, and what it states for them changes nothing.
- A tool that answers for a point in time SHOULD leave out a relationship that does not hold then.
- A custom type SHOULD NOT declare a property `validFrom` or `validUntil`, and a validator
  SHOULD report one that does. Such a property is written with a prefix (§8.3), and no tool
  reads from it when the relationship holds.

The JSON-LD holds the two keys as they are. In RDF they are part of the one JSON value of
`metadata`, not terms of their own.

---

## 9. Temporal Model

MIF's temporal model answers OKF's open "live vs. stale" question with
**validity windows and freshness**. It uses a bi-temporal model distinguishing
between:

1. **Transaction Time**: When the concept was recorded in the system
2. **Valid Time**: When the fact represented by the concept is true

### 9.1 Temporal Properties

| Property | Type | Description |
| --- | --- | --- |
| `validFrom` | DateTime | When fact becomes valid (null = not known) |
| `validUntil` | DateTime | When fact expires (null = indefinite). The fact holds until just before this time |
| `recordedAt` | DateTime | When recorded (transaction time) |
| `ttl` | Duration | Time-to-live (ISO 8601 duration) |
| `decay` | Object | Decay model parameters |
| `accessCount` | Integer | Times accessed |
| `lastAccessed` | DateTime | Last access time |
| `reinforcementHistory` | Array | Earlier reinforcements |

Each entry of `reinforcementHistory` has these fields and no others:

| Field | Required | Type | Description |
| --- | --- | --- | --- |
| `timestamp` | Yes | DateTime | When the reinforcement took place |
| `event` | Yes | String | What caused it |
| `strengthDelta` | No | Number | How much the strength changed |
| `context` | No | String | More about it |

### 9.2 Decay Models

| Model | Formula | Use Case |
| --- | --- | --- |
| `none` | No decay | Permanent concepts |
| `linear` | strength = max(0, 1 - t/ttl) | Simple linear decay |
| `exponential` | strength = 0.5^(t/halfLife) | Gradual freshness decay |
| `step` | strength = 1 if t < ttl else 0 | Hard expiration |

`t` is the time since the concept was last current. This version does not say which
field `t` starts from. Strength is never below 0. When the duration that a model needs
is absent (`ttl` for `linear` and `step`, `halfLife` for `exponential`), a tool computes
no decay.

The `decay` object has these fields, all OPTIONAL:

| Field | Type | Description |
| --- | --- | --- |
| `model` | String | A model from the table above |
| `halfLife` | Duration | Time in which strength halves |
| `currentStrength` | Decimal | Strength when it was last computed (0.0-1.0) |
| `strength` | Decimal | Alias for `currentStrength`; new documents use `currentStrength` |
| `lastReinforced` | DateTime | When the concept was last reinforced |

### 9.3 Freshness Rationale

In the core model, the temporal decay function expresses **freshness** — how
current a piece of knowledge is — and answers OKF's open "live vs. stale"
question. The decay half-life defaults (P7D, P14D, P30D) are **pragmatic
defaults** for how quickly knowledge of a given kind loses currency; they are
not prescriptive.

The `strength = 0.5^(t/halfLife)` curve models a value that is fully current when
recorded and decays gradually toward stale, with `validFrom`/`validUntil`
windows bounding the interval in which a fact is asserted to hold.

A concept without `decay` does not decay. Low strength says that a concept may be out
of date; it is not by itself a reason to delete the concept.

#### Why These Specific Values?

| Half-Life | Use Case | Rationale |
| --- | --- | --- |
| **P7D** | Short-term context | Aligns with weekly work cycles |
| **P14D** | Medium-term projects | Spans typical sprint/iteration boundaries |
| **P30D** | Long-term knowledge | Corresponds to monthly review cycles |
| **P90D** | Default TTL | Quarterly relevance for most organizational knowledge |

Implementations SHOULD tune these based on:

- Knowledge kind (`episodic` records go stale faster than `semantic` facts)
- Organizational context (high-velocity vs. stable environments)
- Access patterns (frequently accessed knowledge can reinforce slower decay)

The `lastAccessed` and `accessCount` fields let implementations model
reinforcement — each access can reset or slow the freshness decay.

> **Cognitive-memory origin.** This exponential curve originates in the
> cognitive-science account of human memory decay. That rationale — including
> the underlying experimental references and decay tuning for retrieval-oriented
> systems — now lives in the **AI Memory profile**
> (`profiles/ai-memory/SPECIFICATION.md`), keeping the core framed purely as
> freshness.

### 9.4 Example

```yaml
temporal:
  validFrom: 2026-01-15T00:00:00Z
  validUntil: null
  recordedAt: 2026-01-15T10:30:00Z
  ttl: P90D
  decay:
    model: exponential
    halfLife: P7D
    currentStrength: 0.85
    lastReinforced: 2026-01-18T09:00:00Z
  accessCount: 5
  lastAccessed: 2026-01-20T14:22:00Z
```

---

## 10. Namespace Model

### 10.1 Namespace Structure

Namespaces use a flexible scoping model with reserved prefixes for cross-organization sharing:

```text
{root}/{scope}+[/{session}]
```

Where `{root}` is either:

- **Organization name** - private to that organization
- **Reserved name** - special namespace with defined semantics. Two kinds of
  reserved names exist: **visibility prefixes** that control sharing scope and
  begin with `_`, and **base-type roots** that name the base knowledge type.
  Both are defined in 10.2.

Each segment contains only letters, digits, underscores, and hyphens.

### 10.2 Reserved Namespace Prefixes

Names beginning with underscore (`_`) are reserved for special namespaces, and
so are the three base-type roots. Two kinds exist: **visibility prefixes** that
control sharing scope, and **base-type roots** that name the base knowledge type.

#### Visibility Prefixes

| Prefix | Visibility | Description |
| --- | --- | --- |
| `_public` | Global | Publicly accessible by anyone |
| `_shared` | Negotiated | Cross-organization sharing with explicit agreements |
| `_local` | Local only | Never synchronized or exported |
| `_system` | Implementation | Reserved for system/implementation use |

#### Base-Type Roots

A namespace path names its base type with the root `semantic`, `episodic`, or
`procedural`, as the folders of a bundle do (see 3.3). Each base-type root
corresponds to a base knowledge `type` (see 4.2) and is the top-level root of
the base ontology's namespace hierarchy (see 10.8.2). An organization name
therefore cannot be one of these three words.

| Root | Base type | Description |
| --- | --- | --- |
| `semantic` | `semantic` | Facts, concepts, relationships - declarative knowledge |
| `episodic` | `episodic` | Events, experiences, timelines - time-bound records |
| `procedural` | `procedural` | Step-by-step processes - how-to knowledge |

`type` is authoritative for the base knowledge type. A base-type root SHOULD match it:
a concept with `type: semantic` belongs under `semantic`, not under `episodic`. A
base-type root says nothing about visibility.

**The older form.** Until version 1.9.0, the form to write had an underscore:
`_semantic`, `_episodic`, and `_procedural`. These mean the same as `semantic`,
`episodic`, and `procedural`. A tool that compares two namespaces MUST treat the
two forms of a root as equal: `_semantic/decisions` in an ontology declares
`semantic/decisions` in a concept, and the other way round. Writers SHOULD use the
form without the underscore. A concept or an ontology that uses the older form
stays valid, and a tool MUST NOT report the form as a problem. A tool that names a
namespace, such as in the place of a problem, SHOULD name it without the underscore.

This holds for the first segment and for these three words only. In every other
place, a name with an underscore and one without it are two names: `_public` is
not `public`, and below the root `_land` is not `land`.

#### Examples

```text
# Public knowledge (globally accessible)
_public/python/async-patterns
_public/react/hooks-best-practices
_public/security/owasp-top-10

# Shared between organizations (requires agreement)
_shared/cncf/kubernetes/patterns           # CNCF member consortium
_shared/acme-bigcorp/integration-api       # Bilateral agreement
_shared/industry-healthcare/hipaa-compliance

# Organization-private (default)
acme-corp/jane-doe/preferences
acme-corp/project-x/architecture-decisions
acme-corp/team-frontend/patterns
```

### 10.3 Flexible Scopes Within Organizations

Within an organization, scopes are **peer-level** - users, projects, teams, and other organizational units are treated equally:

```text
{organization}/{scope}+

Examples:
- acme-corp/jane-doe                    # user scope
- acme-corp/project-x                   # project scope
- acme-corp/team-frontend               # team scope
- acme-corp/jane-doe/project-x          # user + project (order flexible)
- acme-corp/project-x/jane-doe          # same as above
- acme-corp/team-frontend/project-x     # team + project
```

**Key principle:** Within an organization, there is no enforced hierarchy between users, projects, or teams. The path segments represent scope intersection, not parent-child relationships.

### 10.4 Shared Namespace Agreements

The `_shared` prefix requires explicit agreements between organizations:

```yaml
# .mif/shared-agreements/acme-bigcorp.yaml
id: acme-bigcorp
type: bilateral
parties:
  - acme-corp
  - bigcorp-inc
created: 2026-01-15T00:00:00Z
namespaces:
  - _shared/acme-bigcorp/integration-api
  - _shared/acme-bigcorp/data-formats
access:
  read: [acme-corp, bigcorp-inc]
  write: [acme-corp, bigcorp-inc]
```

For consortiums or communities:

```yaml
# .mif/shared-agreements/cncf.yaml
id: cncf
type: consortium
admin: cncf-foundation
members:
  - google
  - microsoft
  - redhat
  # ... (member list or reference)
namespaces:
  - _shared/cncf/*
access:
  read: members
  write: approved-contributors
```

### 10.5 Custom Reserved Prefixes

Implementations MAY define additional reserved prefixes following the underscore convention:

```yaml
# .mif/config.yaml
reserved_prefixes:
  _archive:
    description: Archived concepts (read-only)
    access: read-only
  _experimental:
    description: Experimental/unstable concepts
    ttl: P30D
  _imported:
    description: Concepts imported from external systems
    provenance_required: true
```

### 10.6 Namespace URIs

The `mif://` form is **reserved**. This version does not define how to resolve it, and no
schema or tool here uses it. To refer to a concept in another system, use its identifier,
`urn:mif:{uuid}` (§5.3.1). The reserved form is:

```text
mif://{authority}/{namespace}/{concept-id}
```

For example, `mif://registry/_public/python/async-patterns/550e8400-e29b-41d4-a716-446655440000`.

### 10.7 Namespace Inheritance

Child namespaces MAY inherit properties from parents:

```yaml
# .mif/namespaces/acme-corp.yaml
id: acme-corp
type: organization
default_ttl: P365D
default_visibility: private

# .mif/namespaces/acme-corp/project-x.yaml
id: project-x
parent: acme-corp
default_tags: [project-x]
# Inherits default_ttl and default_visibility from parent
```

### 10.8 Ontology Definition

Ontologies define namespace hierarchies, entity types, relationships, and discovery patterns.
They enable domain-specific customization while maintaining MIF compatibility.

#### 10.8.1 Ontology Files

Ontologies are defined in YAML files with optional JSON-LD export. The YAML file is the
source, and `scripts/yaml2jsonld.py` makes the export. An export made with version 1.6.0
or earlier leaves out `extends`, `content_patterns`, and `file_patterns`. A tool that makes the
export MUST name each key that it does not carry, and where the key stands. In `yaml2jsonld.py`
this is a warning, and an error with `--strict`:

```text
.mif/ontologies/
├── mif-base.ontology.yaml       # Base ontology (semantic/episodic/procedural)
├── mif-base.ontology.jsonld     # JSON-LD export for semantic web
└── domain/
    └── software-engineering.ontology.yaml
```

#### 10.8.2 Base Type Hierarchy

The base ontology has three roots, one for each base knowledge type, and each root has
children. The roots are the base-type roots defined in 10.2:

```yaml
namespaces:
  semantic:                   # Facts, concepts, relationships
    type_hint: semantic
    children:
      decisions: {}
      knowledge: {}
      entities: {}
  episodic:                   # Events, experiences, timelines
    type_hint: episodic
    children:
      incidents: {}
      sessions: {}
      blockers: {}
  procedural:                 # Step-by-step processes
    type_hint: procedural
    children:
      runbooks: {}
      patterns: {}
      migrations: {}
```

#### 10.8.3 Entity Type Definition

Entity types define structured data with traits and JSON Schema:

```yaml
entity_types:
  - name: component
    base: semantic
    traits: [versioned, documented]
    schema:
      required: [name, responsibility]
      properties:
        name: { type: string }
        responsibility: { type: string }
        dependencies: { type: array, items: { type: string } }
```

An entity type MAY also have three lists that help a tool suggest a type for a text:
`aliases` (other names), `exemplars` (typical examples), and `negative_examples` (texts
that look like this type and are not). ADR-020 gives guidance on using them.

#### 10.8.4 Discovery Patterns

Ontologies can define patterns for suggesting entity types:

```yaml
discovery:
  enabled: true
  confidence_threshold: 0.8
  patterns:
    - content_pattern: "\\b(PostgreSQL|MySQL|MongoDB)\\b"
      suggest_entity: technology
      suggest_namespace: semantic/entities
    - file_pattern: "**/services/**/*.py"
      suggest_entity: component
      suggest_namespace: semantic/components
```

`confidence_threshold` is the lowest confidence at which a pattern gives a suggestion.
How a tool scores a match is its own choice.

##### Strategies

An ontology MAY also name routes through its relationships, so that a person or an agent knows
which way leads to what:

```yaml
discovery:
  description: Ways from a decision to what came of it.
  strategies:
    - name: decision-lineage
      description: From a decision to what realizes it, and to what replaced it
      start: decision-record
      follow:
        - { type: realized-by, direction: outgoing }
        - { type: supersedes, direction: incoming }
```

`discovery.description` says what the strategies are for. Each strategy has:

| Key | Required | Description |
| --- | --- | --- |
| `name` | Yes | A name in lowercase with hyphens, unique in the ontology |
| `description` | No | What the route finds |
| `start` | Yes | The entity type that the route starts from |
| `follow` | Yes | The relationship types that the route may follow. There is at least one |

An entry of `follow` is the name of a type, or an object with a `type` and a `direction`:

| Direction | The relationship is followed |
| --- | --- |
| `outgoing` | From the concept that has it to its target |
| `incoming` | From the target to the concept that has it |
| `either` | From either end. This also holds for an entry that states no direction |

- A route starts at a concept of the `start` type. From each concept that it reaches, also from
  the first, it may follow each relationship that an entry admits. It can thus follow one type
  several times in a row.
- The order of the entries has no meaning. A type is in one entry only.
- A route sets no depth. A tool chooses how far to go, and SHOULD NOT visit a concept twice.
- `follow` names types that the chain (§10.8.7) defines, and core types (§8.2). It does not name
  an inverse: `direction: incoming` follows a relationship from its target.
- A tool that checks ontologies SHOULD report a `start` or a type that nothing defines, and a
  name or a type that is there twice. If the type is a declared inverse, the tool SHOULD name
  the type to use with `direction: incoming`.
- Strategies are hints. A tool MAY ignore them. `enabled` does not govern them, because it is
  about suggesting entity types.

In the JSON-LD export (§10.8.1), each entry of `follow` is an object with its direction, and each
type has its address (§10.8.9).

#### 10.8.5 Ontology Resolution

Ontologies are loaded from multiple sources with precedence:

1. MIF base ontology (built-in)
2. User ontology (an implementation-defined per-user location, e.g.
   `~/.mif/ontologies/`)
3. Project ontology (`.mif/ontologies/` at the bundle root; see §10.8.1)

Later sources can extend or override earlier definitions.

#### 10.8.6 Trait Inheritance and Conflict Resolution

Traits support inheritance via the `extends` field, enabling composition:

```yaml
traits:
  timestamped:
    fields:
      created: { type: string, format: date-time }
      modified: { type: string, format: date-time }

  auditable:
    extends: [timestamped]
    fields:
      audit_log: { type: array }
      last_audited: { type: string, format: date-time }

  lifecycle:
    extends: [timestamped]
    fields:
      status: { type: string, enum: [draft, active, archived] }
```

##### Conflict Resolution Strategy

When multiple traits define the same field (e.g., both `auditable` and `lifecycle` inherit `created` from `timestamped`), implementations MUST apply the following resolution rules:

| Scenario | Resolution | Rationale |
| --- | --- | --- |
| Same field inherited via different paths | Use shared ancestor definition | Diamond inheritance resolved to common base |
| Same field defined differently in multiple independent traits | Error at composition time | Ambiguous definition requires explicit resolution |
| Field in trait overrides inherited field | Child definition wins | Explicit override is intentional |
| Field overridden on one path, and inherited unchanged on another | The override wins | The unchanged path adds no definition of its own |
| Field in entity overrides trait field | Entity definition wins | Most specific wins |

Two identical definitions of a field are no conflict. Two paths that override one
inherited field differently are a conflict, as two independent traits are. No value of a
field in conflict is judged.

§10.8.7 says which definition of a trait holds when two ontologies of a chain define it.

A trait's `requires` lists MIF fields, such as `citations`. A concept whose entity type
has the trait MUST have them. An empty list is a value, and `null` is not.

A trait takes over the `requires` of every trait that it extends, directly or through
another. Its own `requires` adds to them. Where a later ontology of a chain defines a trait
again (§10.8.7), the `requires` and `extends` of the earlier definition no longer count. The
later definition has its own `requires`, and takes over those of the traits that it extends.

`scripts/validate-ontologies.py` does not check these rules of traits. `scripts/okf_validate.py
--ontologies` does, for each ontology that a concept of the bundle uses.

##### Example - Diamond Inheritance

```yaml
# Both auditable and lifecycle inherit timestamped
entity_types:
  - name: document
    base: semantic
    traits: [auditable, lifecycle]  # No conflict: `created` from shared `timestamped`
```

##### Example - Override on One Path

```yaml
traits:
  reviewed:
    extends: [timestamped]
    fields:
      modified: { type: string, format: date }   # overrides `modified` of `timestamped`

entity_types:
  - name: report
    base: semantic
    traits: [auditable, reviewed]  # No conflict: `modified` is the one of `reviewed`
```

##### Example - Conflict Requiring Resolution

```yaml
traits:
  trait_a:
    fields:
      status: { type: string, enum: [open, closed] }

  trait_b:
    fields:
      status: { type: string, enum: [draft, published] }

entity_types:
  - name: conflicting-entity
    base: semantic
    traits: [trait_a, trait_b]   # ERROR: `status` is defined differently in both traits
```

The entity type resolves the conflict when it defines the field itself:

```yaml
entity_types:
  - name: resolved-entity
    base: semantic
    traits: [trait_a, trait_b]
    schema:
      properties:
        status: { type: string, enum: [draft, open, published, closed] }
```

##### Implementation Guidance

1. **Validation**: Implementations SHOULD detect conflicts at ontology load time
2. **Error Messages**: Include both conflicting definitions and their sources
3. **Explicit Override**: When conflicts exist, entity-level schema takes precedence
4. **Documentation**: Ontology authors SHOULD document intentional overrides

#### 10.8.7 Extending an Ontology

An ontology names the ontologies it builds on in `ontology.extends`:

```yaml
ontology:
  id: harbor-story
  version: "1.0.0"
  extends: [shared-universe]
```

An ontology inherits the namespaces, entity types, traits, relationships,
discovery patterns and strategies of every ontology it extends, directly or through another. `harbor-story` MAY use an
entity type that `shared-universe` declares without declaring it again.

The chain is read parents first:

1. For each id in `extends`, in the order listed, that ontology's own chain is
   read, then the ontology itself.
2. An ontology that is reached more than once is read once, at its first
   place.
3. The extending ontology is read last.

When two ontologies of a chain define the same name:

| Definition | Which one holds |
| --- | --- |
| Entity type | The one read later, as a whole |
| Trait | The one read later, as a whole |
| Relationship | For each field, the one in the nearest ontology that states the field |
| Discovery pattern | All of them. Of two with the same text, the one in the extending ontology |
| Discovery strategy | All of them. Of two with the same name, the one in the extending ontology |
| Namespace | A path is declared when at least one ontology of the chain declares it. For its `description` and `type_hint`, the one in the nearest ontology that states it |

##### Entity Types

An entity type read later replaces an entity type of the same name read
earlier, as a whole; their fields are not merged. An ontology's own entity
type therefore replaces an inherited one of the same name. After replacement,
the entity types of the chain MUST still meet the `subtype_of` rules of
§7.3.1.

##### Traits

A trait read later replaces a trait of the same name read earlier, as a whole:
its `fields`, `extends` and `requires`. Nothing of the earlier one is kept. The
replacement holds for the whole chain, so an inherited entity type or trait
that names the trait gets the later definition too. The rules of §10.8.6 apply
after replacement.

```yaml
# shared-universe
traits:
  dated:
    fields:
      decision_date: { type: string, format: date }
      review_date: { type: string, format: date }

# harbor-story, which extends shared-universe
traits:
  dated:
    fields:
      event_date: { type: string, format: date }
```

In `harbor-story`, `dated` has `event_date` only. To add a field and keep the
inherited ones, define a trait with a new name that extends the inherited one.

##### Relationships

Each field of a relationship, such as `from`, `to`, `symmetric` or `weight`, is resolved
on its own:

- A field is stated where it is written. A default is not a statement. An empty
  `from` or `to` is one: it takes away an inherited limit (§10.8.8).
- A statement in an ontology comes before a statement in an ontology that it
  extends, directly or through another.
- Where the statements that are left give the same value, that value holds. The
  order of the entity types in `from` and `to` has no meaning, so two lists with
  the same types are the same value.
- Where they give different values, the field is in conflict. A tool SHOULD
  report the conflict, and treats the field as not stated. The order of
  `extends` does not decide it. A field that §8.2 fixes, such as `symmetric` of a core type,
  is never in conflict.
- `metadata` is one field, as `from` and `to` are. A block in an ontology replaces an
  inherited one as a whole. A child that adds a key repeats the inherited ones.
- `phrases` is one field too, with both directions. The order in its lists has no meaning, and
  neither has upper or lower case, or how many spaces are between and around the words. Two
  blocks that differ only in this are the same value.
- A `description` is for people. Two that differ are no conflict to report.

```yaml
# shared-universe
relationships:
  moors-at:
    from: [ferry]
    to: [berth]

# harbor-story, which extends shared-universe
relationships:
  moors-at:
    to: [berth, buoy]
```

In `harbor-story`, `moors-at` goes from `ferry` to `berth` or `buoy`. An
ontology settles a conflict between two that it extends by stating the field
itself. A conflict that arises in one of its parents has to be settled in that parent.
Stating the field further down gives it a value there, and the parent stays in conflict.

##### Namespaces

An ontology declares each path that it, or an ontology of its chain, lists
under `namespaces`. A path below a declared one is not declared by it: where
`semantic/harbors` is listed and has no children, `semantic/harbors/north` is
not declared.

An ontology MAY declare an inherited path again. Its `description` and its
`type_hint` are each resolved on their own: a statement in an ontology comes before
a statement in an ontology that it extends, and what it leaves out is inherited.
Two unrelated ontologies that describe a path differently are no conflict to
report. Where they state a different `type_hint`, it is in conflict, as a
relationship field is: a tool SHOULD report the conflict, and treats the
`type_hint` as not stated until the extending ontology states it.

##### Discovery Patterns

An ontology uses the discovery patterns (§10.8.4) of every ontology of its chain. Its
own patterns add to the inherited ones. A pattern with the same text as an inherited
one, for the same purpose (content or file paths), replaces it, with all that it
suggests. This version does not say what holds when two unrelated ontologies have the
same pattern with different suggestions.

An ontology also uses the strategies (§10.8.4) of every ontology of its chain. Its own add to
them, and one with the name of an inherited one replaces it as a whole.

`enabled`, `confidence_threshold` and the `description` of `discovery` are not inherited. Those of the ontology that a
tool uses hold for all its patterns, also for the inherited ones. Where that ontology
leaves one out, its default holds: `false` for `enabled`, and 0.8 for
`confidence_threshold`.

##### Using the Chain

A chain MAY be any depth.

A concept whose `ontology` reference (§4.3) names an ontology MAY use any
entity type of that ontology's chain.

The `extends` graph MUST be acyclic. A tool MUST NOT loop on a cycle and
SHOULD report it. A tool SHOULD report an id in `extends` that it cannot find.

The JSON-LD export of an ontology (§10.8.1) holds its own definitions, and names
the ontologies it extends. A reader resolves the chain by the same rules, from the
JSON. RDF has no statement for an empty list, so a reader of the RDF alone cannot
see that an empty `from` or `to` replaces an inherited one.

A tool that checks concepts against their ontologies MUST report a missing ontology and a
conflict, as §4.3 says.

#### 10.8.8 Relationships

An ontology defines its relationships under `relationships`, by name:

```yaml
relationships:
  located-on:
    description: The herd or equipment is on this land
    from: [herd, equipment]
    to: [field, farm]
    symmetric: false
```

| Key | Required | Description |
| --- | --- | --- |
| `description` | No | What the relationship means |
| `from` | No | Entity types that the relationship can start from. An empty list allows any |
| `to` | No | Entity types that it can lead to. An empty list allows any |
| `symmetric` | No | `true` when the relationship holds in both directions |
| `inverse` | No | The name of the relationship read from its target, such as `realizes` for `realized-by`. It is written like the name itself, and needs no definition |
| `weight` | No | A number from 0 to 1: how much following the relationship is worth, against others. The default is 1 |
| `metadata` | No | The keys that `metadata` can have in a concept, each with its type |
| `phrases` | No | The ordinary words that people use for the relationship |

§8.2 says what `inverse` and `weight` are for, and which statement holds when
`.mif/config.yaml` states `symmetric`, `inverse` or `weight` too.

`metadata` declares each key as a field of an entity type is declared: `type` is REQUIRED,
and `format`, `enum`, and other keywords of JSON Schema can limit the value further.

```yaml
relationships:
  tends:
    from: [keeper]
    to: [lighthouse]
    metadata:
      shift: { type: string, enum: [day, night] }
      since: { type: string, format: date }
```

A concept then uses these keys:

```yaml
relationships:
  - type: tends
    target: /semantic/low-light.md
    metadata:
      shift: night
```

Its JSON-LD holds the same `metadata`, and RDF holds it as one JSON value. No key is
required. A tool that checks a concept against its ontology (§4.3) reports a value that
does not fit, and a key that is not declared. A relationship without the block takes any
metadata. One with an empty block takes none. `validFrom` and `validUntil` are always allowed,
with or without a block (§8.5).

`phrases` holds the ordinary words for a relationship. A search tool can use them to see which
relationship a question means, and in which direction:

```yaml
relationships:
  tends:
    from: [keeper]
    to: [lighthouse]
    phrases:
      forward: ["tends", "looks after"]
      backward: ["is looked after by"]
```

- `forward` reads from the concept with the relationship to its target: "Ada looks after Low
  Light". `backward` reads the other way: "Low Light is looked after by Ada".
- Either list can be left out, but not both. Each has at least one phrase, and a phrase has at
  least one word. All phrases of an ontology are in one language.
- A symmetric relationship has only `forward`. This also holds where `.mif/config.yaml` makes it
  symmetric (§8.2), which a check of the ontology alone does not see.
- Two relationships can have the same phrase. It then means either of them. One relationship can
  have the same phrase in both directions. It then does not say the direction.

A phrase MUST NOT consist of small words only, because these stand in almost every question. They
are "a", "an", "the", and the forms of "be", "do" and "have": "am", "are", "be", "been", "being",
"is", "was", "were", "did", "do", "does", "doing", "done", "had", "has", "have" and "having". A
word is a run of letters and digits, and upper and lower case are the same. A tool that uses
phrases SHOULD report such a phrase, and `backward` of a symmetric relationship, and MUST NOT use
them. It still uses the other phrases.

A tool MAY ignore the endings of verbs when it compares a phrase with a question, so that "are
looked after by" matches "is looked after by". It MUST still keep "looks after" and "is looked
after by" apart, because the two directions often differ only in this. If several phrases match,
the longest one holds. `phrases` changes nothing about which concepts are valid.

A symmetric relationship may run against `from` and `to`: it may also start from
a type that `to` names and lead to one that `from` names. Where it fits in neither
direction, a tool judges its ends as if it were not symmetric. §8.2 says
which relationships are symmetric. A core type is only what its table says, also where an ontology
or a bundle states something else.

The two ends of a relationship can name different ontologies. The ontology of the concept
that holds the relationship says what `from` and `to` are. An end fits when its entity type,
or a type that it is a subtype of (§7.3.1), is in the list. A subtype counts if the chain of
that ontology or the chain of the ontology that the end itself names defines it.

The target can also be an entity (`urn:mif:entity:…`), which §7.4 says how to find. The entity
type in its record is judged like that of a concept. A record in `.mif/entities/` names no
ontology, so the ontology of the concept that holds the relationship decides alone. An entity
that a concept describes has the entity type and the ontology of that concept.

An absent `from` or `to` sets no limit, and neither does an empty list: the relationship may
start from, or lead to, any entity type. In a chain the two differ: an empty list replaces an
inherited one, and an absent one leaves it as it is (§10.8.7).

A concept uses the name as its relationship `type` (§8.1.1), so a name SHOULD be in
lowercase with hyphens, not underscores. `schema/ontology/ontology.schema.json` is the
field reference for the whole ontology file.

#### 10.8.9 Mappings and Addresses

##### Mappings to Outside Vocabularies

An entity type, a relationship, and an attribute (a field of an entity type or of a trait) MAY
each have `mappings`. It names terms of other vocabularies, by how close their meaning is:

| Key | The outside term |
| --- | --- |
| `exactMatch` | Means the same |
| `closeMatch` | Means nearly the same |
| `broadMatch` | Has a wider meaning |
| `narrowMatch` | Has a narrower meaning |
| `relatedMatch` | Is related, and neither wider nor narrower |

Each key takes a list of full addresses, never a short form such as `schema:height`. The keys
are the mapping properties of [SKOS](https://www.w3.org/TR/skos-reference/#mapping).

```yaml
entity_types:
  - name: lighthouse
    base: semantic
    mappings:
      closeMatch: ["https://schema.org/LandmarksOrHistoricalBuildings"]
    schema:
      properties:
        height:
          type: number
          mappings:
            exactMatch: ["https://schema.org/height"]
```

The JSON-LD export (§10.8.1) of this ontology, with id `harbor`, has:

```json
{
  "entity_types": [
    {
      "@id": "mif:entityType/lighthouse",
      "mappings": { "closeMatch": ["https://schema.org/LandmarksOrHistoricalBuildings"] }
    }
  ],
  "attributes": {
    "height": {
      "@id": "https://mif-spec.dev/ns/ontology/harbor/attribute/height",
      "@type": "mif:Attribute",
      "name": "height",
      "mappings": { "exactMatch": ["https://schema.org/height"] }
    }
  }
}
```

In RDF, each match is a SKOS statement about the entity type, the relationship, or the
attribute. Mappings change nothing for a concept: a check (§4.3) does not read them, and two
ontologies that map one relationship differently are not in conflict.

##### Addresses

The relationships and attributes of an ontology have addresses of their own in RDF, so that two
ontologies can use one name for different things:

| What | Address |
| --- | --- |
| A relationship | `https://mif-spec.dev/ns/ontology/<id>/relationship/<name>` |
| An attribute | `https://mif-spec.dev/ns/ontology/<id>/attribute/<name>` |

`<id>` is the id of the ontology. In `<name>`, a character that an address cannot hold is
percent-encoded. The nine core relationships (§8.2) keep their `mif:` addresses, also where an
ontology defines them. The fields `name`, `entity_type`, and `entity_id` (§7.6) keep their MIF
terms.

An ontology that is published elsewhere MAY state an address of its own in
`ontology.base_uri`. It ends with a slash, and takes the place of
`https://mif-spec.dev/ns/ontology/<id>/`:

```yaml
ontology:
  id: harbor
  version: "1.0.0"
  base_uri: https://example.org/harbor/     # …/harbor/relationship/tends
```

A name keeps one address through a chain (§10.8.7):

- A name that a parent has, from its own file or inherited, keeps the address that it has
  there, also if the child defines it again.
- Where parents that do not extend each other give a name different addresses, the name has an
  address of the ontology that extends them.
- One attribute name has one address in an ontology, also if several entity types and traits
  define it. The matches of all these definitions hold for it.

A tool that makes the export needs the whole chain to know these addresses. It MUST say so
when an ontology of the chain is missing.

---

## 11. Embedding References

### 11.1 Model-Agnostic Approach

MIF stores embedding metadata, not raw vectors:

```yaml
embedding:
  model: text-embedding-3-small
  modelVersion: "2024-01"
  dimensions: 1536
  sourceText: "The text that was embedded"
  normalized: true
```

This allows:

- Re-embedding on import with different models
- Smaller file sizes
- Model migration without data loss

### 11.2 Optional Vector Storage

For providers that need vector portability:

#### External Reference

```yaml
embedding:
  model: text-embedding-3-small
  sourceText: "..."
  vectorUri: "urn:mif:vector:550e8400-e29b-41d4-a716-446655440000"
```

#### JSON-LD with external vector URI

```json
"embedding": {
  "model": "text-embedding-3-small",
  "sourceText": "...",
  "vectorUri": "urn:mif:vector:550e8400-e29b-41d4-a716-446655440000"
}
```

---

## 12. Provenance

MIF provenance has two layers. The **core** is a lightweight, always-available
set of fields — `sourceType`, `confidence`, `trustLevel`, plus optional
`sourceRef` / `agent` / `agentVersion` — that captures how a unit came to exist
and how much to trust it. Layered on top is an **optional W3C-PROV-aligned** set
of fields (`wasGeneratedBy`, `wasAttributedTo`, `wasDerivedFrom`) that lets a
unit carry a real PROV entity/activity/agent lineage when richer provenance is
needed. The entity/activity/agent roles are expressed through the `@type`
values (`prov:Entity`, `prov:Activity`, `prov:SoftwareAgent`) on the provenance
object and its nested nodes.

Both layers are OPTIONAL and additive: a conforming unit MAY omit provenance
entirely, MAY use only the lightweight core, or MAY include the PROV-aligned
fields. The PROV fields project to the W3C PROV vocabulary (`prov:`) through the
JSON-LD context, so a full PROV graph is expressible but never required.

`sourceRef` can be any text. RDF needs an identifier there, such as
`conversation:conv-456` or a URL. A sentence is valid MIF, but it is left out of RDF.

### 12.1 Source Types

| Type | Description | Confidence Range |
| --- | --- | --- |
| `user_explicit` | User directly stated | 0.90 - 1.00 |
| `user_implicit` | Inferred from user actions | 0.70 - 0.89 |
| `agent_inferred` | AI reasoning from context | 0.50 - 0.69 |
| `external_import` | From external data source | 0.30 - 0.70 |
| `system_generated` | Automatically generated | 0.20 - 0.50 |

### 12.2 Trust Levels

| Level | Description |
| --- | --- |
| `verified` | Confirmed by multiple sources |
| `user_stated` | User explicitly provided |
| `high_confidence` | Strong inference |
| `moderate_confidence` | Reasonable inference |
| `low_confidence` | Weak inference |
| `uncertain` | Unverified |

### 12.3 Provenance Schema

The lightweight core (all fields here are OPTIONAL within an OPTIONAL block):

```yaml
provenance:
  sourceType: user_explicit                 # how the unit was created
  sourceRef: conversation:conv-456          # reference to the originating source
  agent: claude-3-opus                      # creating agent
  agentVersion: "20240229"                  # creating-agent version
  confidence: 0.95                          # confidence score (0-1)
  trustLevel: user_stated                   # trust classification
```

In RDF, the PROV statements belong to the provenance node, which has no name of its own,
and not to the concept's `@id`. A consumer reads them as statements about the concept
that has the node as its `mif:provenance`.

To attach a W3C-PROV-aligned lineage, add the OPTIONAL PROV fields. Keys stay
plain (no `prov:` prefix) and are mapped to the W3C PROV vocabulary by the
JSON-LD context; the `@type` values use the `prov:` prefix:

```yaml
provenance:
  '@type': prov:Entity
  sourceType: user_explicit
  confidence: 0.95
  trustLevel: user_stated
  wasGeneratedBy:                           # prov:wasGeneratedBy
    '@id': urn:mif:activity:extraction:mem-001
    '@type': prov:Activity
    wasAssociatedWith:                      # prov:wasAssociatedWith
      '@id': urn:mif:agent:claude-3-opus
      '@type': prov:SoftwareAgent
  wasAttributedTo:                          # prov:wasAttributedTo
    '@id': urn:mif:entity:person:jane-doe
  wasDerivedFrom:                           # prov:wasDerivedFrom
    '@id': urn:mif:conversation:conv-456
```

Two more OPTIONAL PROV fields record the history of the concept as a record:

| Field | PROV term | Value | Meaning |
| --- | --- | --- | --- |
| `wasRevisionOf` | `prov:wasRevisionOf` | A node, or a list of nodes | The earlier version or versions that this concept revises |
| `invalidatedAtTime` | `prov:invalidatedAtTime` | A date-time with a zone | When this concept was withdrawn as a record |

```yaml
provenance:
  wasRevisionOf:                            # prov:wasRevisionOf
    '@id': urn:mif:0b5f1c0e-7a43-4c1e-9b1d-2f6f0a4a8e11
  invalidatedAtTime: 2026-06-01T00:00:00Z   # prov:invalidatedAtTime
```

`wasRevisionOf` is lineage: it says which record this one was made from by
revising it. It does not replace the `supersedes` relationship (§8.2), which
is the edge a tool follows in the bundle. A concept that revises and replaces
another SHOULD carry the `supersedes` relationship, and MAY also carry
`wasRevisionOf`.

`invalidatedAtTime` is about the record, and `temporal.validUntil` (§9.1) is
about the fact. A fact that stopped being true has a `validUntil`. A record
that was withdrawn, for example because it was entered by mistake, has an
`invalidatedAtTime`, and the fact it stated may never have been true. A
consumer SHOULD NOT treat a concept that has an `invalidatedAtTime` in the past
as current.

### 12.4 Confidence in One Statement

`provenance.confidence` holds for the whole concept. One concept can hold a certain and an
uncertain statement. The OPTIONAL list `provenance.statements` gives single statements a
confidence of their own:

```yaml
entity:
  name: Low Light
  entity_type: lighthouse
  height: 31.5
  built: 1860
relationships:
  - type: part-of
    target: /semantic/north-harbor.md
provenance:
  confidence: 0.95
  statements:
    - attribute: built
      confidence: 0.4
    - relationship: { type: part-of, target: /semantic/north-harbor.md }
      confidence: 0.7
```

Each entry has a `confidence` from 0 to 1, and exactly one of these:

| Key | The statement |
| --- | --- |
| `attribute` | The value of this field of the `entity` block (§7.6) |
| `relationship` | The entry of `relationships` with this `type` and `target`, both written as there |

The concept MUST have what an entry names, and two entries MUST NOT name the same statement.
A tool that checks concepts SHOULD report both. `provenance.confidence` holds for every
statement that is not in the list. `strength` (§8.5) says how strong a relationship is, not
how certain it is.

The JSON-LD holds the list as it is:

```json
"provenance": {
  "confidence": 0.95,
  "statements": [
    { "attribute": "built", "confidence": 0.4 },
    {
      "relationship": { "type": "part-of", "target": "/semantic/north-harbor.md" },
      "confidence": 0.7
    }
  ]
}
```

In RDF, each entry is a node under `mif:statements` with its `mif:confidence`, and with
`mif:aboutAttribute` or `mif:aboutRelationship`. With the context of the ontology (§14.3),
the attribute is named by its address (§10.8.9), or by
`https://mif-spec.dev/ns/undefined/<name>` if the ontology does not define it. JSON-LD does not
encode such a name: one with a colon is read as an address itself, and one with a character that
an address cannot hold, such as a space, leaves the entry without its attribute in RDF. A tool
names both cases, as §14.3 requires for every undefined attribute. With the MIF context alone,
the attribute is named by its text.

---

## 13. Conformance Levels

The levels grade implementations, not documents. An implementation supports a field
when it reads the field, keeps it, and writes it back.

### 13.1 Level 1: Core (REQUIRED for conformance)

- `id` (UUID), `type`, `created` frontmatter fields and a non-empty Markdown body
  (projected as the `content` property in JSON-LD; see §4.1)
- Valid OKF bundle shape (a directory of `.md` concept files)
- Relationships, when the concept has them: the frontmatter `relationships[]` entries and
  the matching Markdown links in a `## Relationships` section (§5.3)

### 13.2 Level 2: Standard (RECOMMENDED)

- All Level 1 requirements
- Namespace support
- Entity references
- Relationship types
- Temporal metadata (timestamps)

### 13.3 Level 3: Full (OPTIONAL)

- All Level 2 requirements
- Bi-temporal model
- Decay functions
- Optional W3C-PROV-aligned provenance layer
- Confidence in one statement (§12.4)
- Embedding references
- Citations with rich metadata
- Compression support
- Extension support

### 13.4 Conformance Statement

Implementations SHOULD declare their conformance level:

```yaml
# .mif/config.yaml
mif_version: "1.9.0"
conformance_level: 2
extensions:
  - subcog
  - custom-provider
```

`mif_version` is the version of this specification that the implementation declares it
conforms to. It is not the version of a schema or of the bundle.

### 13.5 Checking a Bundle

Two checks together show that a bundle is valid. The first covers the OKF rules, the
relationship mirror, and the round trip. It does not notice a missing `id`, a wrong
`type`, or a relationship in a form that the schema refuses: a type such as `RelatesTo` in
place of `relates-to`, the key `relationshipType`, or a `target` that is an object. The
second check does, against `schema/mif.schema.json`; it also refuses a MIF field whose
DateTime has no time zone. The first check refuses a top-level key that is not a MIF field, because the
round trip loses it (§15), and a type with a prefix that the bundle should have declared
(§8.3). With `--ontologies <folder>`, it also checks each concept against the ontology that
the concept names (§4.3). Neither check compares a
`## Citations` section with the frontmatter (§5.4.5). Run them in a checkout of the MIF
repository.

```bash
pip install pyyaml jsonschema rfc3987   # once
python scripts/okf_validate.py <bundle>

python scripts/mif_convert.py emit-jsonld <bundle> --out-dir dist/jsonld
npm ci   # once: installs ajv
# ajv reads .json files, so check a .json copy of each emitted .jsonld file
npx ajv validate -s schema/mif.schema.json -r "schema/definitions/*.schema.json" \
  -d <file>.json --spec=draft2020 -c ajv-formats
```

---

## 14. JSON-LD Context

### 14.1 Context URL

```text
https://mif-spec.dev/schema/context.jsonld
```

### 14.2 Context Definition

The canonical JSON-LD context is maintained in `schema/context.jsonld` at the
root of this repository and is served at:

```text
https://mif-spec.dev/schema/context.jsonld
```

That file defines the JSON-LD term mappings for MIF documents. A projection MUST
name the context by this URL and MUST NOT contain a copy of it. A tool that expands the
JSON-LD MAY use a stored copy of the context, for example `.mif/context.jsonld` (§3.3),
and needs no network access. The context
is versioned alongside the schema; breaking changes to term mappings require a
new major version of the specification. A change that alters only the RDF, while every valid
record stays valid, MAY be part of a minor version. The changelog MUST call it "Breaking for RDF".

Inside each `relationships[]` entry, `type` is scoped to `mif:relationshipType`,
and its kebab-case values map to the published `mif:` IRIs (`relates-to` →
`mif:RelatesTo`, `derived-from` → `mif:DerivedFrom`, …). The deprecated v0.1 terms
`memoryType` and `Memory` remain defined (as their own `mif:` IRIs) for
backward compatibility; new documents use `conceptType` and `Concept`.

Two values are not absolute identifiers: a bundle-relative `target`, and a short
`ontology.id` such as `mif-base`. JSON-LD expands them against the address of the
document, so the result depends on where the document is. Read them from the JSON values,
not from the expanded form.

### 14.3 The Context of an Ontology

The MIF context has no terms for what an ontology defines. A second context, made from the
ontology and all that it extends, gives its attributes and relationships their addresses
(§10.8.9). It is at one of these addresses, which do not depend on the version:

| The ontology | Address of its context |
| --- | --- |
| Has no `base_uri` | `https://mif-spec.dev/ontologies/<id>.context.jsonld` |
| Has a `base_uri` | `<base_uri>context.jsonld` |

A projection MAY name this context. It comes after the MIF context and before the prefixes of
the bundle (§8.3):

```json
{
  "@context": [
    "https://mif-spec.dev/schema/context.jsonld",
    "https://mif-spec.dev/ontologies/harbor.context.jsonld"
  ],
  "@type": "Concept",
  "ontology": { "id": "harbor", "version": "1.0.0" },
  "entity": { "name": "Low Light", "entity_type": "lighthouse", "height": 31.5 }
}
```

In Markdown nothing changes: `ontology.id` already names the ontology, so this address is
derived, as the rest of the projection is. The RDF of this concept has the height at
`https://mif-spec.dev/ns/ontology/harbor/attribute/height`.

```bash
python scripts/yaml2jsonld.py --context harbor.ontology.yaml     # makes harbor.context.jsonld
python scripts/mif_convert.py emit-jsonld <bundle> --out-dir jsonld --ontologies <folder>
```

A tool that makes RDF needs the file behind each context. Where nothing is published at the
address, such as for a private ontology, it uses a stored copy (§14.2). Without one, the
conversion fails.

How a value reaches RDF depends on how the ontology defines the attribute:

| Definition | In RDF |
| --- | --- |
| `string`, `number`, `integer`, or `boolean` | A literal |
| An `array` with `items` of one of these types | An RDF list, in the same order |
| Anything else, or two definitions of one name with different forms | One JSON value |

A tool that names the context MUST say which attributes and relationships of the concept get
no address of the ontology: one that the ontology does not define, and one whose name JSON-LD
cannot use, because it has a colon or a slash or looks like `@name`. The core relationships
(§8.2) and types with a prefix of the bundle (§8.3) need none. An attribute that the ontology
does not define is left out of RDF, also if its name is a MIF term. Only a name with a colon,
such as `a:b`, stays in RDF, because JSON-LD reads it as an address. When the ontology or one of its chain is missing, the tool MUST
say so, and MUST NOT name a context. In `mif_convert.py` these are warnings, and errors with
`--strict`.

The records in a [Container Profile](docs/CONTAINER-PROFILE.md) file have no context of an ontology.

---

## 15. Conversion Rules

Markdown is canonical; the JSON-LD projection is regenerated from it
([Invariant 2](#invariants)). The round trip MUST be lossless
([Invariant 4](#invariants)).

**Lossless** means that every MIF field has the same data afterwards, and that the body
is the same text, apart from blank lines at the start and blank space at the end. The
YAML may be written differently: comments, quoting, key order, and the written form of a
date-time are not kept.

**A top-level frontmatter key that is not a MIF field is not carried** into the
projection. A tool that converts such a file MUST NOT drop the key silently; it warns.
Data that MIF does not define belongs under `extensions`, which is carried unchanged.

### 15.1 Markdown to JSON-LD

1. Parse the YAML frontmatter, including the authoritative `relationships[]` and `entities[]`, and map each property into the JSON-LD projection: `id` becomes `@id` (`urn:mif:<id>`), `type` becomes `conceptType`, and the other MIF fields pass through under the context.
2. Take the full Markdown body as the `content` field, without blank lines at the start and blank space at the end. The OKF-legible `## Relationships` body mirror is part of the body, so it is carried inside `content`.
3. If the ontologies are given, name the context of the concept's ontology after the MIF context (§14.3).
4. Add the projection mirror fields the converter always emits: `timestamp` (= `modified`, else `created`) and, when `summary` is present, `description` (= `summary`). Both are derived. Markdown never holds them, and a file that has one of them as a top-level key loses it, with a warning.

### 15.2 JSON-LD to Markdown

1. Recover the frontmatter from the JSON-LD properties: `@id` (`urn:mif:<uuid>`) becomes `id` (`<uuid>`), `conceptType` becomes `type` (or the deprecated `memoryType` does, when there is no `conceptType`; the key `memoryType` itself is kept as well), and the remaining MIF properties (including `relationships[]`) pass through.
2. Write the `content` field back as the Markdown body, unchanged. Any `## Relationships` body mirror is authored content preserved unchanged, which is what keeps the round trip lossless.

### 15.3 Example Conversion

#### Input (JSON-LD)

```json
{
  "@context": "https://mif-spec.dev/schema/context.jsonld",
  "@type": "Concept",
  "@id": "urn:mif:550e8400-e29b-41d4-a716-446655440000",
  "conceptType": "semantic",
  "title": "Dark Mode",
  "content": "# Dark Mode\n\nUser prefers dark mode\n\n## Relationships\n\n- relates-to [UI Preferences](/semantic/ui-prefs.md)",
  "created": "2026-01-15T10:30:00Z",
  "timestamp": "2026-01-15T10:30:00Z",
  "relationships": [
    {"type": "relates-to", "target": "/semantic/ui-prefs.md"}
  ]
}
```

#### Output (Markdown)

The `content` field is written back verbatim as the body; `relationships[]` passes through to frontmatter; the derived `timestamp` mirror (§6.1) is dropped, since Markdown never stores it. The round trip is lossless:

```markdown
---
id: 550e8400-e29b-41d4-a716-446655440000
type: semantic
created: 2026-01-15T10:30:00Z
title: Dark Mode
relationships:
  - type: relates-to
    target: /semantic/ui-prefs.md
---

# Dark Mode

User prefers dark mode

## Relationships

- relates-to [UI Preferences](/semantic/ui-prefs.md)
```

### 15.4 Citations Conversion

#### Markdown to JSON-LD

1. Parse the frontmatter `citations` array. Each entry is already a `Citation`
   object authored in its final shape (`@type: Citation`, `citationType`,
   `citationRole`, `title`, `url`, ...).
2. Pass each citation through to the JSON-LD projection verbatim — the converter
   performs no field renaming. Author values are preserved as written (plain
   text or an `EntityReference`).
3. Any `## Citations` body section is authored content carried inside `content`;
   the frontmatter `citations` array remains authoritative.

#### JSON-LD to Markdown

1. Write the `citations` array back to frontmatter verbatim — each entry is already a `Citation` object (`@type: Citation`, `citationType`, `citationRole`, ...) with `author` as plain text or an `EntityReference`; the converter performs no rewriting.
2. Any `## Citations` body section is authored content carried inside `content` and is preserved unchanged.

Each entry is a `Citation` object: `@type`, `citationType`, `citationRole`,
`title`, and `url` are required; `author`, `date`, `accessed`, `relevance`, and
`note` are optional. The `author` value is plain text, an `EntityReference`, or
an array of `EntityReference` (for multiple authors).

#### Example

```yaml
# Frontmatter
citations:
  - "@type": Citation
    citationType: article
    title: "Research Paper"
    url: https://example.com/paper
    citationRole: supports
    author:
      "@type": EntityReference
      entity: { "@id": urn:mif:entity:person:jane-smith }
      entityType: Person
      name: Jane Smith
```

Converts to (passed through verbatim, so the fields are identical):

```json
"citations": [{
  "@type": "Citation",
  "citationType": "article",
  "title": "Research Paper",
  "url": "https://example.com/paper",
  "citationRole": "supports",
  "author": {
    "@type": "EntityReference",
    "entity": {"@id": "urn:mif:entity:person:jane-smith"},
    "entityType": "Person",
    "name": "Jane Smith"
  }
}]
```

---

## 16. Examples

### 16.1 Minimal Concept (Level 1)

#### Markdown

```markdown
---
id: 550e8400-e29b-41d4-a716-446655440000
type: semantic
created: 2026-01-15T10:30:00Z
---

User prefers dark mode for all applications.
```

#### JSON-LD

```json
{
  "@context": "https://mif-spec.dev/schema/context.jsonld",
  "@type": "Concept",
  "@id": "urn:mif:550e8400-e29b-41d4-a716-446655440000",
  "conceptType": "semantic",
  "content": "User prefers dark mode for all applications.",
  "created": "2026-01-15T10:30:00Z",
  "timestamp": "2026-01-15T10:30:00Z"
}
```

### 16.2 Decision Concept (Level 2)

#### Markdown

```markdown
---
id: 3f2b8c1e-6d4a-4e9b-a7c5-1b2d3e4f5a6b
type: semantic
created: 2026-01-10T09:00:00Z
modified: 2026-01-12T14:30:00Z
namespace: semantic/decisions
tags:
  - frontend
  - architecture
entities:
  - "@type": EntityReference
    entity: { "@id": urn:mif:entity:technology:react }
    entityType: Technology
    name: React
  - "@type": EntityReference
    entity: { "@id": urn:mif:entity:technology:vuejs }
    entityType: Technology
    name: Vue.js
  - "@type": EntityReference
    entity: { "@id": urn:mif:entity:organization:project-x }
    entityType: Organization
    name: Project X
relationships:
  - type: relates-to
    target: /semantic/frontend-architecture.md
  - type: supersedes
    target: /semantic/vue-exploration.md
---

# Use React over Vue for the dashboard

## Context

We need to choose a frontend framework for the new dashboard.

## Decision

We will use React because:
- Team has more React experience
- Better TypeScript integration
- Larger ecosystem for our needs

## Consequences

- Need to set up Create React App or Vite
- Will use React Query for data fetching
- Component library: Radix UI

## Relationships

- relates-to [Frontend Architecture](/semantic/frontend-architecture.md)
- supersedes [Vue Exploration](/semantic/vue-exploration.md)
```

### 16.3 Full Concept (Level 3)

See Section 6.2 for a complete Level 3 example.

---

## 17. Migration

System-specific migration guides for individual AI-memory providers are part
of the AI Memory profile, not the core model:
see [`profiles/ai-memory/SPECIFICATION.md`](profiles/ai-memory/SPECIFICATION.md).

## 18. Security Considerations

### 18.1 Data Privacy

- MIF files MAY contain sensitive personal information
- Implementations SHOULD support encryption at rest
- Namespace isolation SHOULD be enforced
- Export functions MUST respect access controls

### 18.2 Integrity

- Implementations SHOULD compute content hashes
- A provider MAY store a hash in its own block under `extensions`. This version does not say which bytes such a hash covers, or with which algorithm, so only the provider that wrote it can verify it
- Import functions SHOULD verify a hash that they can compute, such as the `hash` of a document reference (§4.5)

### 18.3 Provenance Trust

- `provenance.trustLevel` indicates data reliability
- Implementations SHOULD NOT elevate trust levels on import
- External sources SHOULD be marked as `external_import`

### 18.4 Linked Bundles

- A `location` in `linked_bundles` (§5.3.1) is written by the bundle's author. A tool that resolves links reads it
- A tool MUST NOT read a location that the bundle does not declare in order to resolve a target
- A tool SHOULD NOT read a network location unless its user has allowed that
- A tool SHOULD NOT read a location that is the declaring bundle's root or a folder that holds it, such as `..` or `/`
- A concept found in a linked bundle is content from another source. A tool SHOULD NOT give it more trust than the bundle it came from has

---

## 19. IANA Considerations

MIF has registered nothing with IANA. This section says which names MIF uses.

### 19.1 Media Types

MIF uses two media types that exist already, with these parameters:

#### Markdown Format

- Type name: text
- Subtype name: markdown
- Parameters: `variant=mif`, and optionally `version`

#### JSON-LD Format

- Type name: application
- Subtype name: ld+json
- Parameters: `profile="https://mif-spec.dev"`

### 19.2 Identifiers

- **`urn:mif:`** begins every MIF identifier (§6.1). `mif` is not a registered URN
  namespace. A registration would follow RFC 8141.
- **`mif:`** is a reserved URI scheme, not registered and not yet defined for use (§10.6).

---

## Appendix A: YAML Frontmatter Quick Reference

```yaml
---
# Required
id: uuid                         # any version
type: semantic|episodic|procedural
created: ISO-8601-datetime

# Recommended
modified: ISO-8601-datetime
ontology:
  id: ontology-identifier        # Matches ontology.id in definition
  version: "1.0.0"               # Semantic version or `latest` (optional)
  uri: https://example.com/ont   # Ontology URL (optional)
namespace: hierarchical/path
title: "Human Title"
tags: [tag1, tag2]

# Optional
aliases: ["Alt Name 1", "Alt Name 2"]

entity:                          # the entity this concept describes (§7.6)
  name: string                   # required
  entity_type: kebab-case-name   # optional
  entity_id: string              # optional
  # other keys: fields that the ontology's entity type declares

entities:
  - "@type": EntityReference
    entity: { "@id": urn:mif:entity:<type>:<slug> }
    entityType: Person|Organization|Technology|Concept|File|custom-type   # optional
    name: string                 # optional
    role: string                 # optional
relationships:
  - type: kebab-case-token       # optional ns: prefix (§8.5)
    target: bundle-relative-path | urn:mif:<uuid>
    strength: 0.0-1.0            # optional
    metadata: {}                 # optional
properties:
  key: string|number|boolean|null   # scalar literals only
documents:
  - "@type": DocumentReference   # required
    url: uri                     # url or id: at least one is required
    id: string                   # stable identifier when no resolvable url
    documentType: string         # optional
    hash: { algorithm: sha256, value: hex-digest }   # optional
    # also optional: contentType, byteLength, version, retrievedAt, title

temporal:
  validFrom: ISO-8601-datetime
  validUntil: ISO-8601-datetime | null
  recordedAt: ISO-8601-datetime
  ttl: ISO-8601-duration
  decay:
    model: none|linear|exponential|step
    halfLife: ISO-8601-duration
    currentStrength: 0.0-1.0     # `strength` is an alias
    lastReinforced: ISO-8601-datetime
  accessCount: integer
  lastAccessed: ISO-8601-datetime
  reinforcementHistory:          # see §9.1
    - timestamp: ISO-8601-datetime
      event: string
      strengthDelta: number
      context: string

provenance:
  sourceType: user_explicit|user_implicit|agent_inferred|external_import|system_generated
  sourceRef: string              # RDF keeps it only if it is an identifier
  agent: string
  agentVersion: string
  confidence: 0.0-1.0
  trustLevel: verified|user_stated|high_confidence|moderate_confidence|low_confidence|uncertain
  # Optional W3C-PROV-aligned layer (see §12.3): wasGeneratedBy, wasAttributedTo,
  # wasDerivedFrom, wasRevisionOf, invalidatedAtTime
  # Optional confidence in one statement (see §12.4)
  statements:
    - attribute: string            # or relationship: {type: string, target: string}
      confidence: 0.0-1.0

embedding:
  model: string
  modelVersion: string
  dimensions: integer
  sourceText: string
  normalized: boolean
  vectorUri: uri

extensions:
  provider_name:
    custom_field: value

# Optional (Level 3)
citations:
  - "@type": Citation
    citationType: string
    citationRole: string
    title: string
    url: uri
    # optional: author, date, accessed, relevance, note (Appendix D)
summary: string                  # max 500 characters
compressedAt: ISO-8601-datetime
---
```

---

## Appendix B: Relationship Types Quick Reference

Relationships appear in a `## Relationships` body section as
`- <type> [Text](<target>)`, mirroring the authoritative frontmatter
`relationships[]`, where `<target>` is a bundle-relative path or a `urn:mif:`
identifier (§5.3).

| Body Markdown Syntax | JSON-LD `type` | Description |
| --- | --- | --- |
| `- relates-to [X](<target>)` | `relates-to` | General relationship |
| `- derived-from [X](<target>)` | `derived-from` | Created from source |
| `- supersedes [X](<target>)` | `supersedes` | Replaces older |
| `- conflicts-with [X](<target>)` | `conflicts-with` | Contradicts |
| `- part-of [X](<target>)` | `part-of` | Component of |
| `- implements [X](<target>)` | `implements` | Realizes |
| `- uses [X](<target>)` | `uses` | Utilizes |
| `- created [X](<target>)` | `created` | The concept created the target |
| `- mentioned-in [X](<target>)` | `mentioned-in` | Referenced in |

---

## Appendix C: Entity Reference Syntax

Entity references are declared in the frontmatter `entities[]` array as `EntityReference` objects:

| Field | Required | Meaning |
| --- | --- | --- |
| `@type` | REQUIRED | Always `EntityReference` |
| `entity.@id` | REQUIRED | Entity URN (`urn:mif:entity:<type>:<slug>`) |
| `entityType` | OPTIONAL | `Person`, `Organization`, `Technology`, `Concept`, `File`, or a custom type in lowercase with hyphens (§7.1) |
| `name` | OPTIONAL | Display name |
| `role` | OPTIONAL | Role in the concept (e.g. `author`, `mentions`, `uses`) |

```yaml
entities:
  - "@type": EntityReference
    entity: { "@id": urn:mif:entity:person:jane-doe }
    entityType: Person
    name: Jane Doe
    role: mentions
```

---

## Appendix D: Citations Quick Reference

### Citation Types

| Type | Description |
| --- | --- |
| `article` | Journal article, blog post |
| `book` | Published book |
| `paper` | Conference/research paper |
| `website` | General website |
| `documentation` | Technical documentation |
| `repository` | Code repository |
| `video` | Video content |
| `podcast` | Podcast episode |
| `specification` | Technical specification |
| `dataset` | Data source |
| `tool` | Software tool or service |
| `other` | Miscellaneous source |

### Citation Roles

| Role | Description |
| --- | --- |
| `supports` | Provides supporting evidence |
| `refutes` | Contradicts or disputes |
| `background` | General context/reference |
| `methodology` | Method or approach source |
| `contradicts` | Conflicts with claims |
| `extends` | Builds upon cited work |
| `derived` | Direct derivation source |
| `source` | Primary source material |
| `example` | Illustrative example |
| `review` | Critical review/analysis |

### Frontmatter Syntax

```yaml
citations:
  - "@type": Citation          # REQUIRED
    citationType: article      # REQUIRED
    title: "Citation Title"    # REQUIRED
    url: https://example.com   # REQUIRED
    citationRole: supports     # REQUIRED
    author: "Author Name"      # OPTIONAL (string, EntityReference, or array of EntityReference)
    date: 2024-06-15           # OPTIONAL
    accessed: 2026-01-20       # OPTIONAL
    relevance: 0.95            # OPTIONAL (0-1)
    note: "Annotation"         # OPTIONAL
```

### Body Section Syntax

```markdown
## Citations

- [Title](url) by Author Name (date)
  - **Type**: article
  - **Role**: supports
  - **Relevance**: 0.95
  - Long-form annotation here.
```

---

## Appendix E: Modeling Guidance

This appendix is not normative. It adds no rule. It says which existing part
of the format fits three things that authors often need to record.

### E.1 Saying More About a Relationship

A relationship has a `type`, a `target`, a `strength`, and an open `metadata`
object (§8.5). There are two ways to say more about it.

**In `metadata`**, when the extra facts are simple values that belong to the
edge alone:

```yaml
relationships:
  - type: part-of
    target: /semantic/harbor-crew.md
    metadata:
      role: first mate
      since_chapter: 4
```

Nothing checks those keys, except the form of `validFrom` and `validUntil` (§8.5): `metadata` is open, and `part-of` is a core type.
A custom type, which has a namespace, can declare its properties (§8.3). They
are then written under that namespace's prefix, for example
`farm:breeding_date`, and a validator checks their values.

**In a concept of its own**, when the statement needs what only a concept has:
a body, provenance, citations, or relationships of its own. When a relationship holds needs no
concept: `validFrom` and `validUntil` in `metadata` say it (§8.5).
The statement becomes a concept, and it relates to both ends:

```yaml
# /semantic/keeper-joins-crew.md
type: semantic
title: The keeper joins the harbor crew
relationships:
  - type: relates-to
    target: /semantic/keeper.md
  - type: relates-to
    target: /semantic/harbor-crew.md
```

Other concepts can then cite, supersede or contradict that statement, which
they cannot do to an entry in another concept's `relationships[]`.

### E.2 Time Inside the Subject Matter

`temporal` (§9) is about the concept as a record: when the fact it states
holds, when it was recorded, and how fresh it is. Its values are date-times,
and tools use them to decide what is current.

A time that belongs to the subject is a different thing: the day in a story on
which a scene happens, a geological period, a fiscal quarter, the third age of
an invented world. Such a time often is not a date-time at all, and it says
nothing about whether the concept is current.

Record it as a field of the subject:

- a field that the ontology's entity type declares (§10.8.3), where the
  ontology can give it a form and require it. A concept carries those fields
  in its `entity` block (§7.6); the
  examples under `docs/examples/memories/` use it. Or
- a key in `properties`, for a scalar value with no ontology behind it.

```yaml
ontology:
  id: harbor-story
  version: "1.0.0"
entity:
  name: The storm
  entity_type: story-event
  story_day: 12
  era: Second Lamp
temporal:
  recordedAt: 2026-03-01T00:00:00Z   # when the author wrote this down, not when the storm happens
```

Do not put subject time in `temporal`. A scene set a thousand years ago is not
a stale concept.

### E.3 One Thing Inside Another

A `namespace` (§10) is a scope: it says where a concept is filed and who
shares it. The folder a concept is in (§3.3) is where its file is kept.
Neither says that one thing is part of another, and both can change without
the subject changing.

To say that one thing is part of another, use a typed relationship: the core
type `PartOf`, written `part-of` (§8.1.1, §8.2), or a relationship that an
ontology defines. An ontology's relationship can name the entity types it runs
from and to (`from` and `to` in `schema/ontology/ontology.schema.json`); a
type declared in `.mif/config.yaml` cannot.

```yaml
relationships:
  - type: part-of
    target: /semantic/harbor-district.md
```

A tool can follow that edge, and it stays true when the concept is moved to
another folder or namespace.

---

## References

- [RFC 2119: Key words for use in RFCs](https://www.rfc-editor.org/rfc/rfc2119)
- [JSON-LD 1.1](https://www.w3.org/TR/json-ld11/)
- [Dublin Core Metadata Terms](https://www.dublincore.org/specifications/dublin-core/dcmi-terms/)
- [W3C PROV-DM](https://www.w3.org/TR/prov-dm/)
- [ISO 8601: Date and Time Format](https://www.iso.org/iso-8601-date-and-time-format.html)
- [CommonMark Specification](https://spec.commonmark.org/)

---

*This specification is open source and contributions are welcome.*
