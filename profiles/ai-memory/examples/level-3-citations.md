---
id: a1b2c3d4-5e6f-7a8b-9c0d-1e2f3a4b5c6d
type: semantic
created: '2026-01-20T10:00:00Z'
modified: '2026-01-24T15:30:00Z'
namespace: _semantic/decisions
title: Adopt MIF for AI Memory Portability
tags:
- architecture
- memory-systems
- integration
- ai
aliases:
- MIF Adoption Decision
- Memory Format Choice
relationships:
- type: supersedes
  target: /proprietary-memory-format-2024.md
- type: relates-to
  target: /ai-infrastructure-standards.md
- type: part-of
  target: /platform-architecture-decisions.md
- type: implements
  target: /memory-portability-requirement.md
temporal:
  ttl: P730D
  decay:
    model: none
    strength: 1.0
  '@type': TemporalMetadata
  validFrom: '2026-01-20T00:00:00Z'
  validUntil: null
  recordedAt: '2026-01-20T10:00:00Z'
  accessCount: 12
  lastAccessed: '2026-01-24T15:30:00Z'
provenance:
  sourceRef: meeting:arch-review-2026-01-20
  agent: claude-3-opus
  agentVersion: '20240229'
  confidence: 0.98
  sourceType: user_explicit
  trustLevel: verified
embedding:
  model: text-embedding-3-small
  dimensions: 1536
  normalized: true
  '@type': EmbeddingReference
  modelVersion: 2024-01
  sourceText: Decision to adopt the Modeled Information Format (MIF) for portable AI
    memory representation
citations:
- '@type': Citation
  citationType: specification
  title: Modeled Information Format (MIF) Specification
  url: https://github.com/modeled-information-format/MIF/blob/main/SPECIFICATION.md
  citationRole: source
  author: Robert Allen
  date: '2026-01-23'
  accessed: '2026-01-24'
  relevance: 1.0
  note: Primary specification document defining the format we are adopting
- '@type': Citation
  citationType: article
  title: The Case for Portable AI Memory
  url: https://example.com/ai-memory-portability
  citationRole: supports
  author: Jane Smith, John Doe
  date: '2025-11-15'
  accessed: '2026-01-18'
  relevance: 0.92
  note: Research article supporting vendor-neutral memory formats
- '@type': Citation
  citationType: documentation
  title: CommonMark Specification
  url: https://spec.commonmark.org/
  citationRole: background
  author: CommonMark
  accessed: '2026-01-19'
  relevance: 0.85
- '@type': Citation
  citationType: paper
  title: Bi-temporal Data Models in Knowledge Systems
  url: https://example.com/papers/bi-temporal-data-models
  citationRole: methodology
  author: Research Group
  date: '2024-08-20'
  relevance: 0.78
  note: Theoretical foundation for MIF's temporal model
- '@type': Citation
  citationType: repository
  title: Subcog Memory System
  url: https://github.com/zircote/subcog
  citationRole: extends
  author: Robert Allen
  accessed: '2026-01-20'
  relevance: 0.88
documents:
- '@type': DocumentReference
  documentType: markdown
  title: Modeled Information Format (MIF) Specification
  url: https://github.com/modeled-information-format/MIF/blob/9db6a24ab3c4081a6d5271b315010870cafacae8/SPECIFICATION.md
  contentType: text/markdown
  byteLength: 42545
  version: 9db6a24ab3c4081a6d5271b315010870cafacae8
  hash:
    algorithm: sha256
    value: 5eeeb341b6ee3a146eeca638918bf8928419faeec1bc5314a05cb5a8f373dd38
  retrievedAt: '2026-01-24T15:30:00Z'
extensions:
  subcog:
    domain: architecture
    hash: sha256:7d8e9f0a1b2c3d4e5f6a7b8c9d0e1f2a
entities:
- "@type": EntityReference
  entity:
    "@id": urn:mif:entity:technology:mif
  entityType: Technology
  name: MIF
- "@type": EntityReference
  entity:
    "@id": urn:mif:entity:technology:subcog
  entityType: Technology
  name: Subcog
- "@type": EntityReference
  entity:
    "@id": urn:mif:entity:technology:json-ld
  entityType: Technology
  name: JSON-LD
- "@type": EntityReference
  entity:
    "@id": urn:mif:entity:organization:engineering-architecture-team
  entityType: Organization
  name: Engineering Architecture Team
---

# Adopt MIF for AI Memory Portability

## Context

Our AI systems currently use proprietary memory formats that are incompatible across different providers (Mem0, Zep, Letta, Subcog). This creates vendor lock-in and prevents memory portability when switching or combining AI memory systems.

## Decision

We will adopt the **Modeled Information Format (MIF)** as our standard for AI memory representation and interchange.

### Key Factors

1. **Dual Representation**: MIF provides both human-readable Markdown and machine-processable JSON-LD formats
2. **Plain-Markdown Compatibility**: Works in any Markdown editor, integrating with our existing knowledge management workflows
3. **Semantic Web Support**: JSON-LD enables RDF tooling and semantic queries
4. **Local-First**: No cloud dependencies, full data ownership
5. **Extensibility**: Custom properties without breaking compatibility

## Consequences

### Positive

- Memories portable between AI providers
- Human-readable format for manual review and editing
- Works in any Markdown editor
- Future-proof with semantic web standards

### Negative

- Migration effort for existing memory stores
- Team training on new format
- Tooling development for format conversion

## Implementation Plan

1. **Phase 1**: Implement MIF export from current Subcog format
2. **Phase 2**: Build import adapters for Mem0, Zep, Letta
3. **Phase 3**: Native MIF storage in new projects
4. **Phase 4**: Deprecate proprietary formats

## Relationships

- supersedes [Proprietary Memory Format 2024](/proprietary-memory-format-2024.md)
- relates-to [Ai Infrastructure Standards](/ai-infrastructure-standards.md)
- part-of [Platform Architecture Decisions](/platform-architecture-decisions.md)
- implements [Memory Portability Requirement](/memory-portability-requirement.md)

## Citations

- [Modeled Information Format (MIF) Specification](https://github.com/modeled-information-format/MIF/blob/main/SPECIFICATION.md) by Robert Allen (2026)
  - **Type**: specification
  - **Role**: source
  - **Relevance**: 1.0
  - Primary specification document defining the format we are adopting. This is the authoritative
    source for MIF structure, conformance levels, and implementation requirements.

- [The Case for Portable AI Memory](https://example.com/ai-memory-portability) by Jane Smith, John Doe (2025)
  - **Type**: article
  - **Role**: supports
  - **Relevance**: 0.92
  - Research article arguing for vendor-neutral memory formats in AI systems. Provides empirical
    evidence for productivity gains and reduced lock-in risks.

- [Bi-temporal Data Models in Knowledge Systems](https://example.com/papers/bi-temporal-data-models) by Research Group (2024)
  - **Type**: paper
  - **Role**: methodology
  - **Relevance**: 0.78
  - Theoretical foundation for MIF's temporal model, explaining valid time vs transaction time
    and decay functions for memory strength.
