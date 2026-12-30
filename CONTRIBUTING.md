# Contributing to MIF

Thank you for your interest in contributing to the Modeled Information Format specification.

## Ways to Contribute

### 1. Open an Issue for Discussion

Before making changes to the specification, please open an issue to discuss:
- Proposed new features or fields
- Clarifications to existing sections
- Use cases that aren't well supported
- Compatibility concerns

### 2. Submit PRs for Specification Changes

For specification changes:
1. Fork the repository
2. Create a feature branch (`git checkout -b feature/add-xyz-field`)
3. Make your changes to `SPECIFICATION.md`, and run `python scripts/build_spec_pages.py` to
   regenerate the site pages from it. CI fails when they differ
4. Edit schemas in `schema/` only. A released folder `public/schema/<version>/` never changes
5. Update examples if needed
6. Update `CHANGELOG.md` under `[Unreleased]`
7. Run the checks that [`validate.yml`](.github/workflows/validate.yml) lists, at least
   `python scripts/okf_validate.py examples profiles/ai-memory/examples docs/examples/memories`
8. Submit a pull request. A change of a rule or of a schema also needs a
   [decision record](docs/adr/README.md)

### 3. Implement and Share Converters

Help grow the ecosystem by building:
- Import/export converters for memory providers
- Validation tools
- Editor plugins and integrations (VS Code, etc.)

### 4. Validate with JSON Schema

Use the provided schemas to validate your implementations:

```bash
# Requires: npm install -g ajv-cli ajv-formats
# Validate the JSON-LD projection of a MIF document.
# The converter emits .jsonld; ajv-cli reads .json, so validate a .json copy.
npx ajv validate -s schema/mif.schema.json -r "schema/definitions/*.schema.json" \
  -d your-memory.json --spec=draft2020 -c ajv-formats

# Validate citations
npx ajv validate -s schema/citation.schema.json -r "schema/definitions/*.schema.json" \
  -d citation.json --spec=draft2020 -c ajv-formats
```

## Specification Change Guidelines

### Backward Compatibility

- Additive changes (new optional fields) are preferred
- Breaking changes require major version bump
- A minor version MAY refuse a value that the specification never allowed, if the changelog
  names it. This is no breaking change
- A change that alters only the RDF made from MIF documents or ontologies, while every valid
  record stays valid, MAY be part of a minor version. The changelog MUST call it "Breaking for RDF"
- Use conformance levels to add features progressively

### Documentation Requirements

All specification changes must include:
- Clear description of the change
- Rationale for the addition
- Example in both Markdown and JSON-LD formats
- Impact on conformance levels (if any)

### Code Examples

When adding examples:
- Use language tags on all code blocks
- Ensure JSON is valid and parseable
- Ensure YAML frontmatter is valid
- Ensure relationship markdown links use the `- <type> [Text](<target>)` form, where `<target>` is a bundle-relative path (`/path.md`) or a `urn:mif:` identifier

## Style Guide

### Specification Language

- Use RFC 2119 keywords (MUST, SHOULD, MAY) appropriately
- Be precise and unambiguous
- Include rationale for design decisions

### Markdown Formatting

- Use ATX-style headers (`#`, `##`, etc.)
- Use fenced code blocks with language tags
- Use tables for structured comparisons
- Keep lines under 120 characters when possible

## Questions?

Open an issue with the `question` label or reach out to the maintainers.
