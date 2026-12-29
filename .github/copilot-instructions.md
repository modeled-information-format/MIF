# MIF Project - Copilot Instructions

## About This Project

MIF (Modeled Information Format) is an opinionated, OKF-compliant content model for
agent-readable knowledge. Markdown is the canonical form. JSON-LD is derived from it, and is
never edited by hand. AI memory is the first domain profile of MIF, not its identity.

## Rules

- `SPECIFICATION.md` is the source of the specification. The pages under
  `src/content/docs/specification/` are generated from it: run `python scripts/build_spec_pages.py`.
- Never edit a released copy under `public/schema/<version>/`. Edit `schema/`, and make a new
  version (`public/schema/VERSIONING.md`).
- Never rewrite an accepted decision record in `docs/adr/`. Add an amendment, or a new record.
- Before you commit, run the checks that your change affects. `.github/workflows/validate.yml`
  has them all.

## Ontology Management

This project defines the ontology system, and has its schema and tools. The ontologies
themselves are in the `modeled-information-format/ontologies` repository.
When working with ontology files (`.ontology.yaml`):

- Use the ontology manager agent: `.github/agents/ontology-manager.agent.md`
- Scripts: `.claude/skills/ontology-manager/scripts/`
- Schema: `schema/ontology/ontology.schema.json`

### Quick Commands

```bash
# Validate an ontology. Always pass the schema
bash .claude/skills/ontology-manager/scripts/validate_ontology.sh <file.yaml> schema/ontology/ontology.schema.json

# More checks, with the parent ontologies in the same folder. Run both in a MIF checkout
npm ci && export PATH="$PWD/node_modules/.bin:$PATH"   # once: the script looks for ajv on the PATH
python scripts/validate-ontologies.py --path <folder>

# Conflicts between traits or relationships, for the ontologies that a bundle uses
python scripts/okf_validate.py <bundle> --ontologies <folder>

# Scaffold a new ontology
bash .claude/skills/ontology-manager/scripts/scaffold_ontology.sh <id> <ver> > out.yaml

# Inspect ontology contents
bash .claude/skills/ontology-manager/scripts/inspect_ontology.sh <file.yaml>

# Convert formats
bash .claude/skills/ontology-manager/scripts/convert_format.sh yaml2json <in.yaml>
```

### Key Conventions

- Ontology IDs: lowercase with hyphens (`my-domain`)
- Entity names: lowercase with hyphens (`support-ticket`)
- Base types: `semantic`, `episodic`, `procedural`
- Namespaces follow the cognitive triad: `_semantic/`, `_episodic/`, `_procedural/`
- Version strings: semver (`0.1.0`)
- All ontologies should typically extend `mif-base`

## Project Structure

```
SPECIFICATION.md            # The specification
schema/                     # JSON Schemas and JSON-LD contexts (the sources)
  ontology/                 # Ontology schema and context
public/schema/<version>/    # Released copies. Never edited
docs/                       # Guides and references
  adr/                      # Decision records
  examples/                 # Example concepts of three domains
examples/                   # A small general bundle, and containers
profiles/ai-memory/         # The AI Memory profile, its ontology, and its examples
scripts/                    # Converters, validators, and their tests
src/content/docs/           # The specification site
```
