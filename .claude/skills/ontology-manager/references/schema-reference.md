# MIF Ontology Schema Reference

Source: `schema/ontology/ontology.schema.json`

## Top-Level Structure

```yaml
ontology:        # REQUIRED - metadata block
  id:            # REQUIRED - ^[a-z][a-z0-9-]*$
  version:       # REQUIRED - semver (X.Y.Z)
  description:   # optional
  schema_url:    # optional, format: uri
  extends:       # optional, array of ontology IDs

namespaces:      # Hierarchical cognitive triad
entity_types:    # Array of entity definitions
traits:          # Reusable mixin definitions
relationships:   # Relationship type definitions
discovery:       # Pattern matching configuration
```

## Namespace Definition

```yaml
namespaces:
  _semantic:                    # key = namespace name
    description: "..."
    type_hint: semantic         # semantic|episodic|procedural
    replaces: "old_namespace"   # migration hint
    children:
      decisions:                # child namespace
        description: "..."
        type_hint: semantic
```

Top-level namespaces follow the cognitive triad:
- `_semantic` - Facts, concepts, relationships
- `_episodic` - Events, experiences, timelines
- `_procedural` - Step-by-step processes

## Entity Type Definition

```yaml
entity_types:
  - name: my-entity          # REQUIRED, ^[a-z][a-z0-9-]*$
    base: semantic            # REQUIRED, semantic|episodic|procedural
    description: "..."
    subtype_of:               # parent entity types, here or in an extended ontology
      - parent-entity
    aliases: ["..."]          # synonyms and label variations
    exemplars: ["..."]        # example phrases or instances (2-5 recommended)
    negative_examples: ["..."] # texts that look like this type but are not
    traits:                   # array of trait names
      - timestamped
      - confidence
    schema:
      required:               # array of required field names
        - field_name
      properties:
        field_name:
          type: string        # string|number|integer|boolean|array|object|null
          description: "..."
          format: date-time   # optional format hint
          pattern: "^..."     # optional regex
          items: {}           # for array type
          enum: [a, b, c]     # allowed values
          mappings: {}        # as below
    mappings:                 # outside terms, by full address; also on a relationship
      exactMatch: ["https://schema.org/height"]
      closeMatch: []          # leave out an empty list; also broadMatch, narrowMatch, relatedMatch
```

## Trait Definition

```yaml
traits:
  my-trait:
    description: "..."
    extends:                  # inherit fields from other traits
      - parent-trait
    fields:
      field_name:
        type: string
        description: "..."
    requires:                 # MIF fields this trait depends on
      - some_mif_field
```

## Relationship Definition

```yaml
relationships:
  my-relationship:
    description: "..."
    from:                     # source entity types (empty = any)
      - entity-a
    to:                       # target entity types (empty = any)
      - entity-b
    symmetric: false          # default: false
    inverse: my-inverse       # its name read from the target, for display
    weight: 0.6               # 0.0-1.0, default 1.0: how much following it is worth
```

## Discovery Configuration

Three pattern array styles (can mix content_patterns + file_patterns, or use unified patterns):

### Content Patterns
```yaml
discovery:
  enabled: true
  confidence_threshold: 0.8   # 0.0-1.0
  content_patterns:
    - pattern: "\\bregex\\b"  # matched against content
      namespace: _semantic/decisions
      namespaces: [_semantic/decisions]  # instead of namespace, for more than one
      suggest_entity: my-entity
      context: "human hint"
```

### File Patterns
```yaml
  file_patterns:
    - pattern: "auth|login"   # matched against file paths
      namespaces:
        - _semantic/knowledge
        - _semantic/decisions
      context: "authentication"
      suggest_entity: my-entity
```

### Unified Patterns
```yaml
  patterns:
    - content_pattern: "\\bregex\\b"
      suggest_namespace: _semantic/decisions
      suggest_entity: my-entity
    - file_pattern: "*.test.*"
      suggest_namespace: _procedural/patterns
```

### Strategies
```yaml
  description: "..."            # what the strategies are for
  strategies:                   # named routes through the relationships
    - name: decision-lineage
      description: "..."
      start: decision-record    # entity type
      follow:                   # at least one relationship type, each once
        - realized-by           # from either end
        - { type: supersedes, direction: incoming }   # outgoing, incoming, or either
```

## Full Validation

```bash
# More checks, with the parent ontologies in the same folder. Run both in a MIF checkout
npm ci && export PATH="$PWD/node_modules/.bin:$PATH"   # once: the script looks for ajv on the PATH
python scripts/validate-ontologies.py --path <folder>
```

It needs `pip install pyyaml jsonschema` too. This is the only tool here that checks `subtype_of` across files. `scripts/okf_validate.py
<bundle> --ontologies <folder>` also checks `extends`, and reports traits, relationships, and
the `type_hint` of a namespace in conflict, for the ontologies that the bundle uses.

## Validation Rules Summary

| Field | Rule |
|-------|------|
| `ontology.id` | Required. `^[a-z][a-z0-9-]*$` |
| `ontology.version` | Required. Semver `^\d+\.\d+\.\d+` |
| `ontology.base_uri` | Optional. `http(s)` address that ends with `/`, for the addresses in RDF |
| `entity_types[].name` | Required. `^[a-z][a-z0-9-]*$` |
| `entity_types[].base` | Required. `semantic\|episodic\|procedural` |
| `namespace.type_hint` | `semantic\|episodic\|procedural` |
| `relationship.symmetric` | Boolean, default false |
| `relationship.inverse` | Text. A symmetric relationship has no other inverse than itself |
| `relationship.weight` | 0.0-1.0, default 1 |
| `relationship.metadata` | The keys that `metadata` can have in a document, each with a `type` |
| `relationship.phrases` | Ordinary words for the relationship: lists `forward` and `backward`, each with at least one phrase |
| `discovery.confidence_threshold` | 0.0-1.0, default 0.8 |
| `discovery.strategies[]` | `name`, `start` and `follow` are required. `direction`: `outgoing\|incoming\|either` |
| `property.type` | `string\|number\|integer\|boolean\|array\|object\|null` |

## Existing Ontologies for Reference

Every ontology (base and domain) now lives in the `modeled-information-format/ontologies`
repo, not in this repo — fetch/browse there for reference examples:

| ID | Purpose |
|----|---------|
| mif-base | Base cognitive triad and base relationships |
| shared-traits | Reusable traits library |
| software-engineering | Dev domain example |
| biology-research-lab | Science domain |
| regenerative-agriculture | Agriculture domain |

The full list is at <https://mif-spec.dev/ontologies/index.json>.
