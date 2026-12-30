---
id: e26c2666-0679-4341-88c2-706581aa0b1f
type: semantic
created: '2026-07-01T00:00:00Z'
diataxis_type: reference
---

# MIF API Reference

This document describes `yaml2jsonld.py`, and how to create and validate MIF documents in
Python and JavaScript. For the other scripts, run them with `--help`, or see:

- `okf_validate.py` and `mif_convert.py`: [OKF Conformance](./okf-conformance.md)
- `validate_container.py`: [Container Profile](./CONTAINER-PROFILE.md)

## Scripts

### yaml2jsonld.py

Converts MIF ontology YAML files to JSON-LD format for semantic web compatibility.

**Location:** `scripts/yaml2jsonld.py`

#### Usage

```bash
# Convert a single file
python scripts/yaml2jsonld.py <input.yaml> [output.jsonld]

# Convert every *.ontology.yaml under a directory
python scripts/yaml2jsonld.py --all --path <path-to-directory>
```

#### Arguments

| Argument | Required | Description |
|----------|----------|-------------|
| `input` | Yes* | Input YAML file path |
| `output` | No | Output JSON-LD file path (default: same name with `.jsonld` extension) |
| `--all` | No | Convert every `*.ontology.yaml` file under `--path` |
| `--path` | No | Directory to scan with `--all`; see note below on the default |
| `--context` | No | Make the JSON-LD context of the ontology in place of the ontology itself. The output is `<name>.context.jsonld` |
| `--ontologies` | No | Folder with the ontologies that the input extends, looked through with its subfolders. The folder of the input itself is always looked through, without its subfolders. With `--all`, so is the folder of `--path`, with its subfolders |
| `--strict` | No | Do not write a file that would lose a key, or whose parent ontology is not found, and exit 1 |

A key that JSON-LD has no place for, such as `source_vocab` in an entity type, is dropped. A
warning on standard error names it. Another warning names an ontology that the input extends
and that is not found: the addresses of inherited attributes come from there.

*Required unless `--all` is specified.

#### Examples

```bash
# Basic conversion
python scripts/yaml2jsonld.py <path-to-ontology>.yaml
# Output: <path-to-ontology>.jsonld

# Custom output path
python scripts/yaml2jsonld.py <path-to-ontology>.yaml output/<name>.jsonld

# Batch conversion against an explicit corpus (e.g. a checked-out ontologies
# repo, or this repo's own vendored public/ontologies/ after
# vendor-ontologies.py runs)
python scripts/yaml2jsonld.py --all --path <path-to-directory>
# Converts every *.ontology.yaml under that directory.

# Batch conversion with no --path falls back to this repo's own ontologies/
# directory, which no longer exists here -- ontology content is now
# authored in the modeled-information-format/ontologies repo (ADR-018) --
# so this always converts 0 files unless --path is given.
python scripts/yaml2jsonld.py --all
```

#### Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | Error (missing input, invalid YAML, a lost key with `--strict`, etc.) |

#### Dependencies

- Python 3.12+
- PyYAML (`pip install pyyaml`)
- The other files of `scripts/`: run it in a checkout of the repository

---

## Python API

The `yaml2jsonld.py` script provides functions that can be imported and used programmatically.

### Functions

#### `convert_file(input_path, output_path=None, strict=False, ontologies=None, context=False) -> Path`

Convert a single YAML ontology file to JSON-LD.

**Parameters:**
- `input_path` (Path): Path to input YAML file
- `output_path` (Path, optional): Path for output file. Defaults to input path with `.jsonld` extension.
- `strict` (bool, optional): Raise an error for a key that would be lost. Without it, such a key gives a warning on standard error.
- `ontologies` (Path, optional): Folder with the ontologies that this one extends.
- `context` (bool, optional): Make the context of the ontology (`<name>.context.jsonld`).

**Returns:** Path to created JSON-LD file

**Raises:**
- `FileNotFoundError`: If input file doesn't exist
- `ValueError`: If YAML file is empty or invalid, or with `strict` if a key would be lost

**Example:**

```python
from pathlib import Path
from scripts.yaml2jsonld import convert_file

# Basic usage
output = convert_file(Path("ontologies/my-ontology.yaml"))
print(f"Created: {output}")

# Custom output path
output = convert_file(
    Path("ontologies/my-ontology.yaml"),
    Path("output/my-ontology.jsonld")
)
```

#### `convert_all_ontologies(ontologies_dir=None) -> list`

Convert every `*.ontology.yaml` file under `ontologies_dir`. Without it, the function looks
in this repository's `ontologies/` folder, which is gone, and returns an empty list.

**Returns:** List of paths to created JSON-LD files

**Example:**

```python
from pathlib import Path
from scripts.yaml2jsonld import convert_all_ontologies

converted = convert_all_ontologies(Path(".mif/ontologies"))
print(f"Converted {len(converted)} files")
for path in converted:
    print(f"  - {path}")
```

#### `yaml_to_jsonld(yaml_data, others=None) -> dict`

Convert parsed YAML data to JSON-LD format.

**Parameters:**
- `yaml_data` (dict): Parsed YAML ontology data
- `others` (dict, optional): The parsed data of the ontologies that it extends, by id

**Returns:** JSON-LD document as dictionary

**Example:**

```python
import yaml
from scripts.yaml2jsonld import yaml_to_jsonld

# Load YAML manually
with open("ontologies/my-ontology.yaml") as f:
    yaml_data = yaml.safe_load(f)

# Convert to JSON-LD
jsonld = yaml_to_jsonld(yaml_data)

# Use the result
print(jsonld["@id"])
print(jsonld["namespaces"])
```

#### `lost_keys(yaml_data) -> list`

Name each key that `yaml_to_jsonld` does not carry, as a section, the name of the entry, and the key.

#### `load_context() -> dict`

Load the JSON-LD context file.

**Returns:** Context dictionary from `schema/ontology/ontology.context.jsonld`

**Raises:**
- `FileNotFoundError`: If context file doesn't exist

#### Transform Functions

Lower-level functions for transforming specific ontology elements:

```python
from scripts.yaml2jsonld import (
    transform_namespace,
    transform_entity_type,
    transform_trait,
    transform_relationship,
    transform_discovery_pattern
)

# Transform a namespace
ns_jsonld = transform_namespace("semantic", {
    "description": "Facts and concepts",
    "type_hint": "semantic",
    "children": {
        "decisions": {"description": "Decisions"}
    }
})

# Transform an entity type
et_jsonld = transform_entity_type({
    "name": "component",
    "base": "semantic",
    "description": "Software component",
    "traits": ["versioned"]
})

# Transform a trait
trait_jsonld = transform_trait("versioned", {
    "description": "Supports versioning",
    "fields": {
        "version": {"type": "string"}
    }
})

# Transform a relationship
rel_jsonld = transform_relationship("moors-at", {
    "description": "The ship lies at this berth",
    "from": ["ship"],
    "to": ["berth"],
    "symmetric": False
}, address="https://mif-spec.dev/ns/ontology/harbor/relationship/moors-at")

# Transform a discovery pattern
pattern_jsonld = transform_discovery_pattern({
    "content_pattern": r"\b(PostgreSQL|MySQL)\b",
    "suggest_entity": "technology"
}, index=0, ontology_id="my-ontology")
```

---

## JSON-LD Context

The MIF JSON-LD context provides vocabulary mappings for semantic web compatibility.

**Location:** `schema/context.jsonld` for concepts, which the tables below describe.
Ontologies have their own: `schema/ontology/ontology.context.jsonld`.

### Core Types

| Type | URI | Description |
|------|-----|-------------|
| `Concept` | `mif:Concept` | A concept. `Memory` is the deprecated name |
| `Entity` | `mif:Entity` | Named entity |
| `Relationship` | `mif:Relationship` | Entity relationship |
| `EntityReference` | `mif:EntityReference` | Reference to entity |
| `OntologyReference` | `mif:OntologyReference` | Reference to ontology |
| `Citation` | `mif:Citation` | Citation reference |
| `TemporalMetadata` | `mif:TemporalMetadata` | Temporal data |
| `EmbeddingReference` | `mif:EmbeddingReference` | Embedding reference |

### Entity Types

| Type | URI |
|------|-----|
| `Person` | `mif:Person` |
| `Organization` | `mif:Organization` |
| `Technology` | `mif:Technology` |
| `Concept` | `mif:Concept` |
| `File` | `mif:File` |

### Properties

| Property | URI | Type |
|----------|-----|------|
| `content` | `mif:content` | string |
| `conceptType` | `mif:conceptType` | `semantic`, `episodic`, or `procedural`. `memoryType` is the deprecated name |
| `namespace` | `mif:namespace` | string |
| `created` | `dc:created` | dateTime |
| `modified` | `dc:modified` | dateTime |
| `ontology` | `mif:ontology` | OntologyReference |

### Using the Context

Reference the context in your JSON-LD documents:

```json
{
  "@context": "https://mif-spec.dev/schema/context.jsonld",
  "@type": "Concept",
  "@id": "urn:mif:550e8400-e29b-41d4-a716-446655440000",
  ...
}
```

Or extend with custom vocabulary:

```json
{
  "@context": [
    "https://mif-spec.dev/schema/context.jsonld",
    {
      "myns": "https://example.com/ns/",
      "customField": "myns:customField"
    }
  ],
  "@type": "Concept",
  "customField": "value"
}
```

---

## Validation API

### JSON Schema Validation

Install `jsonschema` and `rfc3339-validator`. Without the second one, dates are not
checked, and no message says so.

```python
import json
from pathlib import Path

import jsonschema
from referencing import Registry, Resource

SCHEMAS = [json.loads(f.read_text()) for f in Path("schema").rglob("*.schema.json")]
REGISTRY = Registry().with_resources((s["$id"], Resource.from_contents(s)) for s in SCHEMAS)


def errors(document: dict, schema_file: str = "schema/mif.schema.json") -> list[str]:
    """Every error in the document. An empty list means that it is valid."""
    validator = jsonschema.Draft202012Validator(
        json.loads(Path(schema_file).read_text()),
        registry=REGISTRY,  # finds the schemas that this one refers to, without a network
        format_checker=jsonschema.FormatChecker(),
    )
    return [f"{e.json_path}: {e.message}" for e in validator.iter_errors(document)]
```

Pass `schema/citation.schema.json` or `schema/ontology/ontology.schema.json` as
`schema_file` to check a citation or an ontology.

### Using ajv (JavaScript/Node.js)

```javascript
const Ajv2020 = require('ajv/dist/2020');
const addFormats = require('ajv-formats');
const fs = require('fs');
const path = require('path');

const ajv = new Ajv2020({ allErrors: true });
addFormats(ajv);

// Register the referenced definition schemas so $refs resolve
const defsDir = 'schema/definitions';
for (const file of fs.readdirSync(defsDir)) {
  if (file.endsWith('.schema.json')) {
    ajv.addSchema(JSON.parse(fs.readFileSync(path.join(defsDir, file))));
  }
}

const validateMif = ajv.compile(JSON.parse(fs.readFileSync('schema/mif.schema.json')));
const validateCitation = ajv.compile(JSON.parse(fs.readFileSync('schema/citation.schema.json')));

// Validate a derived JSON-LD projection (produced by scripts/mif_convert.py emit-jsonld).
// Node reads .jsonld directly (unlike ajv-cli, which needs a .json file).
const document = JSON.parse(fs.readFileSync('memory.jsonld'));
if (!validateMif(document)) {
  console.log('MIF validation errors:', validateMif.errors);
}

// Validate a citation object
const citation = JSON.parse(fs.readFileSync('citation.json'));
if (!validateCitation(citation)) {
  console.log('Citation validation errors:', validateCitation.errors);
}
```

---

## Integration Examples

### Python: Creating MIF Memories

```python
import json
import uuid
from datetime import datetime, timezone

def create_mif_memory(
    content: str,
    memory_type: str = "semantic",
    namespace: str = "_semantic/knowledge",
    tags: list = None,
    ontology: dict = None
) -> dict:
    """Create a valid MIF memory document.

    Args:
        content: The memory content text
        memory_type: Base memory type - "semantic", "episodic", or "procedural"
        namespace: Hierarchical scope (e.g., "_semantic/decisions", "_episodic/sessions")
        tags: Classification tags
        ontology: Optional ontology reference dict with "id" and optional "version"
            (a semantic version or "latest")

    Returns:
        A valid MIF document as a dictionary
    """

    # Validate memory_type is base memory types
    valid_types = {"semantic", "episodic", "procedural"}
    if memory_type not in valid_types:
        raise ValueError(f"memory_type must be one of {valid_types}, got '{memory_type}'")

    memory_id = str(uuid.uuid4())

    mif = {
        "@context": "https://mif-spec.dev/schema/context.jsonld",
        "@type": "Concept",
        "@id": f"urn:mif:{memory_id}",
        "conceptType": memory_type,
        "content": content,
        "created": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "namespace": namespace
    }

    if tags:
        mif["tags"] = tags

    if ontology:
        mif["ontology"] = {
            "@type": "OntologyReference",
            **ontology
        }

    return mif


# Usage
memory = create_mif_memory(
    content="User prefers dark mode for all applications.",
    memory_type="semantic",  # Base memory type
    namespace="_semantic/preferences",  # Specific categorization via namespace
    tags=["ui", "accessibility"],
    ontology={"id": "mif-base", "version": "0.1.0"}
)

print(json.dumps(memory, indent=2))
```

### JavaScript: Creating MIF Memories

```javascript
function createMifMemory(content, options = {}) {
  const {
    memoryType = 'semantic',  // Base types: semantic, episodic, procedural
    namespace = '_semantic/knowledge',
    tags,
    ontology
  } = options;

  // Validate memory type
  const validTypes = ['semantic', 'episodic', 'procedural'];
  if (!validTypes.includes(memoryType)) {
    throw new Error(`memoryType must be one of ${validTypes.join(', ')}, got '${memoryType}'`);
  }

  const memoryId = crypto.randomUUID();

  const mif = {
    '@context': 'https://mif-spec.dev/schema/context.jsonld',
    '@type': 'Concept',
    '@id': `urn:mif:${memoryId}`,
    conceptType: memoryType,
    content,
    created: new Date().toISOString(),
    namespace
  };

  if (tags) mif.tags = tags;
  if (ontology) {
    mif.ontology = {
      '@type': 'OntologyReference',
      ...ontology
    };
  }

  return mif;
}

// Usage
const memory = createMifMemory(
  'User prefers dark mode for all applications.',
  {
    memoryType: 'semantic',  // Base memory type
    namespace: '_semantic/preferences',  // Specific categorization via namespace
    tags: ['ui', 'accessibility'],
    ontology: { id: 'mif-base', version: '0.1.0' }
  }
);

console.log(JSON.stringify(memory, null, 2));
```

---

## Error Handling

### Common Errors

| Error | Cause | Solution |
|-------|-------|----------|
| `FileNotFoundError: Context file not found` | Missing `ontology.context.jsonld` | Ensure schema files are present |
| `ValueError: Empty or invalid YAML file` | Malformed YAML | Check YAML syntax |
| `ValidationError: '@id' must match pattern` | Not a concept identifier | Use `urn:mif:` and a UUID |

---

## Version Compatibility

| MIF Version | Python | Node.js | JSON Schema Draft |
|-------------|--------|---------|-------------------|
| 1.x | 3.12+ | 22+ | 2020-12 |

---

## See Also

- [Getting Started](./GETTING-STARTED.md)
- [Schema Reference](./SCHEMA-REFERENCE.md)
- [Migration Guide](./MIGRATION-GUIDE.md)
- [Specification](../SPECIFICATION.md)
