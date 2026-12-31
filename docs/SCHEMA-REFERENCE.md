---
diataxis_type: reference
---

# MIF Schema Reference

This document describes the MIF JSON Schemas for concepts, citations, and ontologies. The
schema files are the authority; they also have the limits that these tables leave out.

## Overview

MIF provides these JSON Schemas for validation:

| Schema | Purpose | Location |
|--------|---------|----------|
| `mif.schema.json` | Complete MIF document validation | `schema/mif.schema.json` |
| `citation.schema.json` | Standalone citation validation | `schema/citation.schema.json` |
| `ontology.schema.json` | Ontology definition validation | `schema/ontology/ontology.schema.json` |
| `container.schema.json` | A `*.corpus.json` container; see [Container Profile](./CONTAINER-PROFILE.md) | `schema/container.schema.json` |
| `document-reference.schema.json` | A document reference by itself | `schema/document-reference.schema.json` |
| `entity-reference.schema.json` | An entity reference, used by the first two | `schema/definitions/entity-reference.schema.json` |
| `relationship-types-config.schema.json` | `.mif/config.yaml`; see SPECIFICATION.md §8.1 | `schema/relationship-types-config.schema.json` |

All schemas use JSON Schema Draft 2020-12.

---

## MIF Document Schema

**File:** `schema/mif.schema.json`
**ID:** `https://mif-spec.dev/schema/mif.schema.json`

### Required Fields

| Field | Type | Description |
|-------|------|-------------|
| `@context` | string/array/object | JSON-LD context |
| `@type` | `"Concept"` (or array containing `"Concept"`; the deprecated alias `"Memory"` is also accepted) | Document type |
| `@id` | string (pattern: `^urn:mif:[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$`) | Concept URN `urn:mif:<uuid>`; `<uuid>` is the frontmatter `id` (SPECIFICATION.md §6.1) |
| `conceptType` | enum | Knowledge taxonomy classification |
| `content` | string (minLength: 1) | Memory content |
| `created` | string (date-time) | Creation timestamp |

> `memoryType` is a **deprecated** v0.1 alias for `conceptType`, retained for
> backward compatibility. New documents MUST use `conceptType`.

### Knowledge Types

MIF uses three base knowledge types:

```json
"conceptType": {
  "enum": [
    "semantic",    // Facts, concepts, decisions, preferences, knowledge
    "episodic",    // Events, experiences, sessions, incidents
    "procedural"   // Processes, runbooks, patterns, how-to guides
  ]
}
```

(The deprecated v0.1 alias `memoryType` accepts the same enum.)

| Type | Description | Use For |
|------|-------------|---------|
| `semantic` | Declarative knowledge | Facts, decisions, preferences, concepts |
| `episodic` | Time-bound experiences | Incidents, sessions, conversations |
| `procedural` | How-to knowledge | Runbooks, patterns, migration guides |

Ontologies can define extended types that map to these base types via namespace conventions (e.g., `_semantic/decisions`, `_episodic/incidents`).

### Optional Fields

#### Basic Metadata

| Field | Type | Description |
|-------|------|-------------|
| `title` | string | Human-readable title |
| `description` | string | OKF-recommended description (mapped from MIF `summary`) |
| `modified` | date-time | Last modification timestamp |
| `timestamp` | date-time | OKF-recommended mirror of `modified` (or `created`) |
| `namespace` | string (pattern) | Hierarchical scope |
| `tags` | array of strings | Classification tags |
| `aliases` | array of strings | Alternative names |
| `properties` | object (string → string/number/boolean/null) | First-class scalar key/value pairs (e.g. from a knowledge-graph literal-object triple) with no concept target, so they cannot be a relationship. Values MUST be scalar; nested objects/arrays are out of scope at Level 1 |

#### Ontology Reference

```json
"ontology": {
  "@type": "OntologyReference",
  "id": "ontology-identifier",
  "version": "0.1.0",
  "uri": "https://example.com/ontology.yaml"
}
```

| Field | Required | Description |
|-------|----------|-------------|
| `id` | Yes | Ontology identifier (pattern: `^[a-z][a-z0-9-]*$`) |
| `version` | No | Semantic version, or the literal `latest` for the version of the definition the consumer has loaded (pattern: `^(latest|\d+\.\d+\.\d+.*)$`) |
| `uri` | No | URL to ontology definition |

#### Entities

```json
"entities": [
  {
    "@type": "EntityReference",
    "entity": { "@id": "urn:mif:entity:person:jane-doe" },
    "entityType": "Person",
    "name": "Jane Doe",
    "role": "author"
  }
]
```

| Field | Required | Description |
|-------|----------|-------------|
| `@type` | Yes | Must be `"EntityReference"` |
| `entity` | Yes | Object with `@id` (pattern: `^urn:mif:entity:`) |
| `entityType` | No | `Person`, `Organization`, `Technology`, `Concept`, `File`, or a custom type of an ontology (pattern: `^[a-z][a-z0-9-]*$`) |
| `name` | No | Display name |
| `role` | No | Role in memory context |

#### Entity

The entity that the concept describes, typed by its ontology (SPECIFICATION.md §7.6).

| Field | Required | Description |
|-------|----------|-------------|
| `name` | Yes | Display name |
| `entity_type` | No | Entity type, by its name in the ontology |
| `entity_id` | No | Identifier of the entity: the full `urn:mif:entity:<type>:<id>`, or only its `<id>` beside an `entity_type` |
| any other | No | Fields that the entity type defines. The MIF schema does not check them |

#### Documents

Source documents, by reference (SPECIFICATION.md §4.5). Each entry has `"@type":
"DocumentReference"` and a `url` or an `id`, and may have `title`, `documentType`,
`contentType`, `byteLength`, `hash`, `version`, and `retrievedAt`.

#### Relationships

```json
"relationships": [
  {
    "type": "derived-from",
    "target": "/episodic/source-concept.md",
    "strength": 0.9,
    "metadata": { "reason": "Extracted insight" }
  }
]
```

| Field | Required | Description |
|-------|----------|-------------|
| `type` | Yes | Kebab-case token (e.g. `derived-from`); optional `ns:` prefix |
| `target` | Yes | String path or URN identifying the related concept |
| `strength` | No | 0.0-1.0 relationship strength |
| `metadata` | No | Additional properties. `validFrom` and `validUntil`, each a date-time with a zone or null, say when the relationship holds. The end is not part of it |

**Relationship Types:**

| Type | Description |
|------|-------------|
| `relates-to` | General relationship |
| `derived-from` | Created based on source |
| `supersedes` | Replaces older memory |
| `conflicts-with` | Contradicts another memory |
| `part-of` | Component of larger whole |
| `implements` | Realizes a concept/pattern |
| `uses` | Utilizes a technology/tool |
| `created` | The concept created the target |
| `mentioned-in` | Referenced in memory |

#### Temporal Metadata

```json
"temporal": {
  "@type": "TemporalMetadata",
  "validFrom": "2026-01-26T00:00:00Z",
  "validUntil": null,
  "recordedAt": "2026-01-26T10:00:00Z",
  "ttl": "P90D",
  "decay": {
    "model": "exponential",
    "halfLife": "P7D",
    "currentStrength": 0.85
  },
  "accessCount": 5,
  "lastAccessed": "2026-01-26T14:00:00Z"
}
```

| Field | Type | Description |
|-------|------|-------------|
| `validFrom` | date-time or null | When fact becomes valid |
| `validUntil` | date-time or null | When fact expires. The fact holds until just before this time |
| `recordedAt` | date-time | Transaction time |
| `ttl` | ISO 8601 duration | Time-to-live |
| `decay.model` | enum | `none`, `linear`, `exponential`, `step` |
| `decay.halfLife` | ISO 8601 duration | Decay half-life |
| `decay.currentStrength` | 0.0-1.0 | Current strength (alias: `strength` in Markdown frontmatter) |
| `decay.lastReinforced` | date-time | When memory was last reinforced |
| `accessCount` | integer | Times accessed |
| `lastAccessed` | date-time | Last access time |
| `reinforcementHistory` | array | Array of reinforcement events (see below) |

**Reinforcement History Entry:**

| Field | Required | Type | Description |
|-------|----------|------|-------------|
| `timestamp` | Yes | date-time | When reinforcement occurred |
| `event` | Yes | string | What triggered the reinforcement |
| `strengthDelta` | No | number | Strength change amount |
| `context` | No | string | Additional context about the reinforcement |

**Recommended Half-Life Values:**

| Duration | Use Case |
|----------|----------|
| `P7D` | Short-term context, episodic memories |
| `P14D` | Medium-term project context |
| `P30D` | Long-term knowledge, semantic memories |

These values are pragmatic defaults inspired by Ebbinghaus's forgetting curve research, adapted for AI memory systems. See [SPECIFICATION.md Section 9.3](../SPECIFICATION.md#93-freshness-rationale) for detailed rationale and scientific background.

#### Provenance

```json
"provenance": {
  "@type": "prov:Entity",
  "sourceType": "user_explicit",
  "confidence": 0.95,
  "trustLevel": "user_stated"
}
```

| Field | Values | Description |
|-------|--------|-------------|
| `sourceType` | `user_explicit`, `user_implicit`, `agent_inferred`, `external_import`, `system_generated` | How memory was created |
| `confidence` | 0.0-1.0 | Confidence score |
| `trustLevel` | `verified`, `user_stated`, `high_confidence`, `moderate_confidence`, `low_confidence`, `uncertain` | Trust classification |
| `sourceRef` | string | Optional. The original source. RDF keeps it only if it is an identifier |
| `agent` | string | Optional. The tool or person that made the record |
| `agentVersion` | string | Optional. Version of the agent |
| `wasGeneratedBy` | A PROV node | Optional. The activity that made the record (`prov:wasGeneratedBy`) |
| `wasAttributedTo` | A PROV node | Optional. The agent that the record is attributed to (`prov:wasAttributedTo`) |
| `wasDerivedFrom` | A PROV node, or a list of them | Optional. What the record was derived from (`prov:wasDerivedFrom`) |
| `wasRevisionOf` | A PROV node, or a list of them | Optional. The earlier version or versions that this record revises (`prov:wasRevisionOf`) |
| `invalidatedAtTime` | A date-time with a zone | Optional. When this record was withdrawn (`prov:invalidatedAtTime`). Not the end of the fact's validity, which is `temporal.validUntil` |
| `statements` | A list | Optional. The confidence in single statements: each entry has `confidence`, and either `attribute` or `relationship` with `type` and `target` ([SPECIFICATION.md §12.4](../SPECIFICATION.md#124-confidence-in-one-statement)) |

#### Embedding Reference

```json
"embedding": {
  "@type": "EmbeddingReference",
  "model": "text-embedding-3-small",
  "modelVersion": "2024-01",
  "dimensions": 1536,
  "sourceText": "The text that was embedded",
  "vectorUri": "urn:mif:vector:memory-id",
  "normalized": true
}
```

#### Citations

```json
"citations": [
  {
    "@type": "Citation",
    "citationType": "article",
    "citationRole": "supports",
    "title": "Research Paper Title",
    "url": "https://example.com/paper",
    "author": "Jane Smith et al.",
    "date": "2024-06-15",
    "accessed": "2026-01-20",
    "relevance": 0.95,
    "note": "Key supporting evidence"
  }
]
```

See [Citation Schema](#citation-schema) for full details.

#### Compression (Level 3)

| Field | Type | Description |
|-------|------|-------------|
| `summary` | string (max 500 chars) | Compressed content summary |
| `compressedAt` | date-time | When compression was applied |

#### Extensions

```json
"extensions": {
  "subcog": {
    "domain": "user",
    "hash": "sha256:abc123..."
  },
  "custom_provider": {
    "custom_field": "value"
  }
}
```

---

## Citation Schema

**File:** `schema/citation.schema.json`
**ID:** `https://mif-spec.dev/schema/citation.schema.json`

### Required Fields

| Field | Type | Description |
|-------|------|-------------|
| `@type` | `"Citation"` | Must be Citation |
| `citationType` | enum or namespaced | Source category |
| `citationRole` | enum or namespaced | Relationship to memory |
| `title` | string (minLength: 1) | Citation title |
| `url` | URI | Citation URL |

### Citation Types

| Type | Description |
|------|-------------|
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
| `other` | Miscellaneous |

Custom types use namespace prefix: `acme:memo`, `research:lab-notes`

### Citation Roles

| Role | Description |
|------|-------------|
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

Custom roles use namespace prefix: `legal:precedent`, `research:replicates`

### Optional Fields

| Field | Type | Description |
|-------|------|-------------|
| `author` | EntityReference, array, or string | Author(s) |
| `date` | date (YYYY-MM-DD) | Publication date |
| `accessed` | date (YYYY-MM-DD) | Access date |
| `relevance` | 0.0-1.0 | Relevance score |
| `note` | string (max 1000 chars) | Annotation |

### Example

```json
{
  "@type": "Citation",
  "citationType": "article",
  "citationRole": "supports",
  "title": "Memory Systems in AI Agents",
  "url": "https://arxiv.org/abs/2024.12345",
  "author": {
    "@type": "EntityReference",
    "entity": { "@id": "urn:mif:entity:person:jane-smith" },
    "entityType": "Person",
    "name": "Jane Smith"
  },
  "date": "2024-06-15",
  "accessed": "2026-01-20",
  "relevance": 0.95,
  "note": "Foundational paper on semantic memory"
}
```

---

## Ontology Schema

**File:** `schema/ontology/ontology.schema.json`
**ID:** `https://mif-spec.dev/schema/ontology/ontology.schema.json`

### Structure

```yaml
ontology:
  id: my-ontology
  version: "0.1.0"
  description: "Description"
  schema_url: https://example.com/schema

namespaces:
  _semantic:
    description: "Facts and concepts"
    type_hint: semantic
    children:
      decisions: {}
      knowledge: {}

entity_types:
  - name: component
    base: semantic
    traits: [versioned, documented]
    schema:
      required: [name]
      properties:
        name: { type: string }

traits:
  versioned:
    description: "Supports versioning"
    fields:
      version: { type: string }

relationships:
  implements:
    description: "Realizes a concept"
    from: [component]
    to: [concept]
    symmetric: false

discovery:
  enabled: true
  confidence_threshold: 0.8
  patterns:
    - content_pattern: "\\b(PostgreSQL|MySQL)\\b"
      suggest_entity: technology
      suggest_namespace: _semantic/entities
```

### Ontology Metadata

| Field | Required | Description |
|-------|----------|-------------|
| `id` | Yes | Identifier (pattern: `^[a-z][a-z0-9-]*$`) |
| `version` | Yes | Semantic version |
| `description` | No | Human description |
| `schema_url` | No | External schema URL |
| `base_uri` | No | Address, with a slash at its end, under which the relationships and attributes have theirs in RDF. Default: `https://mif-spec.dev/ns/ontology/<id>/` |
| `extends` | No | Array of the ids of the ontologies that this one builds on. It inherits their namespaces, entity types, traits, relationships, discovery patterns, and strategies. [SPECIFICATION.md §10.8.7](../SPECIFICATION.md#1087-extending-an-ontology) says which definition holds when a name is defined again |

### Namespace Definition

| Field | Description |
|-------|-------------|
| `description` | Namespace description |
| `type_hint` | Default base knowledge type: `semantic`, `episodic`, `procedural` |
| `replaces` | Base namespace this replaces |
| `children` | Child namespaces (recursive) |

### Entity Type Definition

| Field | Required | Description |
|-------|----------|-------------|
| `name` | Yes | Type name (pattern: `^[a-z][a-z0-9-]*$`) |
| `base` | Yes | Base type: `semantic`, `episodic`, `procedural` |
| `description` | No | Type description |
| `traits` | No | Array of trait names |
| `subtype_of` | No | Array of parent entity types that this type specializes |
| `aliases` | No | Array of other names for the type |
| `exemplars` | No | Array of typical examples; 2 to 5 are recommended |
| `negative_examples` | No | Array of texts that look like this type and are not. Never part of a text that describes the type to a classifier |
| `schema` | No | JSON Schema for entity fields. A field can have `mappings` too |
| `mappings` | No | Matches to outside terms: `exactMatch`, `closeMatch`, `broadMatch`, `narrowMatch`, `relatedMatch`, each a list of full addresses |

### Trait Definition

| Field | Description |
|-------|-------------|
| `description` | Trait description |
| `extends` | Array of traits whose `fields` and `requires` this trait inherits |
| `fields` | Field definitions (JSON Schema). A field can have `mappings` |
| `requires` | Required MIF fields |

### Relationship Definition

| Field | Description |
|-------|-------------|
| `description` | Relationship description |
| `from` | Source entity types. Absent or empty: any type |
| `to` | Target entity types. Absent or empty: any type |
| `symmetric` | Whether bidirectional |
| `inverse` | The name of the relationship read from its target, for display. Written like the name itself |
| `weight` | How much following the relationship is worth, from 0 to 1. Absent: 1. [SPECIFICATION.md §8.2](../SPECIFICATION.md#82-core-relationship-types-recommended) says which statement holds when `.mif/config.yaml` has one too |
| `metadata` | The keys that `metadata` can have in a concept, each with a required `type` and other JSON Schema keywords. Absent: any metadata |
| `phrases` | The ordinary words for the relationship, in one language: a list `forward`, a list `backward`, or both. A symmetric relationship has only `forward` |
| `mappings` | Matches to outside terms, as for an entity type |

### Discovery Pattern

The `discovery` block also has `enabled` (default `false`) and `confidence_threshold`, the
lowest confidence, from 0 to 1, at which a pattern gives a suggestion (default 0.8). Both are
not inherited, and hold for the inherited patterns too.

| Field | Required | Description |
|-------|----------|-------------|
| `content_pattern` | No | Regex to match content |
| `file_pattern` | No | Glob to match files |
| `suggest_entity` | No | Entity type to suggest |
| `suggest_namespace` | No | Namespace to suggest |

These are the entries of `patterns`. `discovery` may have two other lists instead:
`content_patterns` and `file_patterns`. Their entries have a required `pattern`, and
optionally `namespaces`, `suggest_entity`, and `context`. An entry of `content_patterns`
may also have `namespace`, for a single one.

### Discovery Strategy

`discovery.strategies` lists named routes through the relationships, and `discovery.description`
says what they are for. They are hints, and hold also where `enabled` is `false`.

| Field | Required | Description |
|-------|----------|-------------|
| `name` | Yes | Kebab-case, unique in the ontology |
| `description` | No | What the route finds |
| `start` | Yes | The entity type that it starts from |
| `follow` | Yes | One or more relationship types that may be followed: a name, or an object with `type` and `direction` (`outgoing`, `incoming`, or `either`, the default) |

---

## Validation

### Using ajv-cli

```bash
# Install
npm install -g ajv-cli ajv-formats

# Validate MIF document (ajv-cli reads .json)
npx ajv validate -s schema/mif.schema.json -r "schema/definitions/*.schema.json" \
  -d memory.json --spec=draft2020 -c ajv-formats

# Validate with verbose output
npx ajv validate -s schema/mif.schema.json -r "schema/definitions/*.schema.json" \
  -d memory.json --spec=draft2020 -c ajv-formats --verbose

# Validate a whole bundle: emit its JSON-LD projections, copy each to .json,
# then validate the copies
python scripts/mif_convert.py emit-jsonld my-bundle --out-dir dist/jsonld
find dist/jsonld -name '*.jsonld' -exec sh -c 'cp "$1" "${1%.jsonld}.json"' _ {} \;
npx ajv validate -s schema/mif.schema.json -r "schema/definitions/*.schema.json" \
  -d "dist/jsonld/**/*.json" --spec=draft2020 -c ajv-formats
```

### Using Python

See [JSON Schema Validation](./API-REFERENCE.md#json-schema-validation) in the API reference.
It has a function that also finds the referenced schemas and checks dates.

### Common Validation Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `@id must match pattern` | Not a concept identifier | Use `urn:mif:` and a UUID |
| `conceptType must be equal to one of` | Invalid type | Use valid concept type |
| `created must match format date-time` | Bad timestamp | Use ISO 8601 format |
| `namespace must match pattern` | Invalid namespace | Use alphanumeric with `/` separators |

---

## Schema URLs

Production schemas are available at:

- `https://mif-spec.dev/schema/mif.schema.json`
- `https://mif-spec.dev/schema/citation.schema.json`
- `https://mif-spec.dev/schema/ontology/ontology.schema.json`
- `https://mif-spec.dev/schema/definitions/entity-reference.schema.json`
- `https://mif-spec.dev/schema/context.jsonld` (JSON-LD context)

During development, reference local files or GitHub raw URLs.
