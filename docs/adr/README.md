---
id: reference-mif-adr-index
type: semantic
created: '2026-06-30T12:00:00Z'
modified: '2026-12-31T12:00:00Z'
namespace: reference/adr
title: Architecture Decision Records
tags:
  - reference
  - adr
  - index
temporal:
  '@type': TemporalMetadata
  validFrom: '2026-06-30T00:00:00Z'
  recordedAt: '2026-06-30T12:00:00Z'
  ttl: P1Y
relationships:
  - type: relates-to
    target: ADR-018-ontology-corpus-dedicated-repository-and-serving.md
ontology:
  '@type': OntologyReference
  id: mif-docs
  version: 1.0.0
  uri: https://mif-spec.dev/ontologies/mif-docs
entity:
  name: Architecture Decision Records
  entity_type: reference-document
---

# Architecture Decision Records

This directory contains Architecture Decision Records (ADRs) for the Modeled Information Format (MIF) project.

## Format

ADRs follow the **Structured MADR** format — an extension of [MADR](https://adr.github.io/madr/) (Markdown Architectural Decision Records) that adds YAML frontmatter, full risk-assessed option analysis, split Positive/Negative/Neutral consequences, and a required code-grounded Audit section.

## Index

| ADR | Title | Status | Description |
|-----|-------|--------|-------------|
| [ADR-001](ADR-001-cognitive-triad-taxonomy.md) | Cognitive Triad Taxonomy | Accepted | Adopts the cognitive triad (semantic, episodic, procedural) as the foundational concept taxonomy — MIF's answer to OKF's absent concept-type system |
| [ADR-002](ADR-002-dual-format-design.md) | Dual-Format Design (Markdown + JSON-LD) | Accepted | Supports both Markdown and JSON-LD as first-class formats (refined by ADR-011: Markdown is canonical) |
| [ADR-003](ADR-003-obsidian-compatibility.md) | Obsidian Compatibility | Superseded (by ADR-017) | Originally adopted Obsidian-specific conventions (wiki-links, `@[[]]`, block references); reverted by ADR-017 for vendor neutrality |
| [ADR-004](ADR-004-three-tier-trait-inheritance.md) | Three-Tier Trait Inheritance | Accepted (amended → any depth) | Defines a three-level trait inheritance model: mif-base, shared-traits, domain ontologies; amended 2026-12 by ADR-029, so that a chain may be any depth |
| [ADR-005](ADR-005-underscore-namespace-prefix.md) | Underscore Namespace Prefix Convention | Superseded (by ADR-038) | Originally used an underscore prefix for the base types in the `namespace` value; ADR-030 made the three roots mean the same without it, and ADR-038 made that form the one to write |
| [ADR-006](ADR-006-entitydata-vs-entityreference.md) | EntityData vs EntityReference | Accepted | Distinguishes inline structured entity data from lightweight entity references |
| [ADR-007](ADR-007-github-raw-urls-for-schema-ids.md) | GitHub Raw URLs for Schema IDs | Accepted (amended → mif-spec.dev) | Originally used GitHub raw URLs for schema $id values; amended to use mif-spec.dev |
| [ADR-008](ADR-008-decay-model-rationale.md) | Decay Model Rationale | Accepted (amended → `0.5^(t/halfLife)`) | Implements configurable exponential decay with half-life for memory relevance ranking |
| [ADR-009](ADR-009-okf-compliance-superset.md) | OKF Compliance as a Superset (Pinned OKF v0.1) | Accepted (amended → criteria are restated) | MIF is a superset of a conformant OKF v0.1 bundle and pins the criteria, restated in its own words — no floating dependency (Invariant 5) |
| [ADR-010](ADR-010-modeled-information-format-repositioning.md) | Repositioning to Modeled Information Format | Accepted (amended → knowledge types stay in the core) | Renames/repositions MIF as a general OKF-compliant content model; AI memory becomes the first domain profile |
| [ADR-011](ADR-011-markdown-canonical-derived-jsonld.md) | Markdown-Canonical with Derived JSON-LD Projection | Accepted | Markdown `.md` is the source of truth; JSON-LD is a derived projection (Invariant 2) — refines ADR-002 |
| [ADR-012](ADR-012-okf-conformance-tested-invariant.md) | OKF Conformance Enforced as a Tested CI Invariant | Accepted (amended → `validate-ontologies` scope) | Enforces OKF conformance, lossless round-trip, and schema validity as gating CI checks; ontology content is validated in the `ontologies` repo, to which it moved per ADR-018/019 |
| [ADR-013](ADR-013-provenance-lightweight-core-optional-prov-layer.md) | Provenance: Lightweight Core + Optional W3C-PROV Layer | Accepted (amended → two more fields) | Lightweight provenance core (`sourceType`/`trustLevel`) plus an OPTIONAL, additive W3C-PROV-aligned layer (`wasGeneratedBy`, `wasAttributedTo`, `wasDerivedFrom`, `wasRevisionOf`, `invalidatedAtTime`, and others); full PROV graphs stay optional |
| [ADR-014](ADR-014-document-reference-not-embed.md) | Document References, Not Embedded Vendor Schema | Accepted | Source documents travel by vendor-neutral `DocumentReference` (pointer + integrity metadata), not by embedding a vendor model like DoclingDocument (reframes issue #77) |
| [ADR-015](ADR-015-attested-release-orchestration.md) | Attested Release Orchestration | Accepted (amended → draft-first publication) | Every release is SLSA-attested (provenance + CycloneDX SBOM, fail-closed verify) via a draft-first publication flow, with the full SAST/DAST/SCA/posture gate suite wired to the org's central reusable workflows (each independently SHA-pinned) |
| [ADR-016](ADR-016-versioned-schema-mirror-publication.md) | Per-Version Schema Mirror Publication | Accepted (amended → four exceptions) | Each release publishes an immutable versioned schema mirror (`/schema/X.Y.Z/`, `latest/`, `vMAJOR/`), keeping canonical `$id` values unversioned per ADR-007 |
| [ADR-017](ADR-017-revert-obsidian-compatibility.md) | Revert Obsidian Compatibility | Accepted (amended → three corrections) | Supersedes ADR-003: drops Obsidian-specific notation (wiki-links, `@[[]]`, block references, embeds) for vendor-neutral CommonMark with markdown-link relationships and frontmatter `EntityReference`s |
| [ADR-018](ADR-018-ontology-corpus-dedicated-repository-and-serving.md) | Ontology Corpus: Dedicated Repository, Flat Layout, and Versioned Serving | Accepted (propagation mechanism replaced by ADR-019) | Resolves discussion #168: ontologies live in the dedicated `ontologies` repo (source of record) while the schema/context stay in MIF; served at `mif-spec.dev/ontologies/` with immutable corpus-release mirrors per the ADR-016 model |
| [ADR-019](ADR-019-deploy-time-attested-ontology-vendoring.md) | Deploy-Time, Attestation-Verified Ontology Vendoring | Accepted (amended → the `ontologies` repository serves its files) | Amends ADR-018's propagation mechanism: the deploy fetches the ontologies repo's signed release tarball and fail-closed verifies it with `gh attestation verify`, replacing the committed `public/ontologies/` mirror and its unbuilt PR-propagation follow-up |
| [ADR-020](ADR-020-confidence-tier-entity-type-classification.md) | Confidence-Tiered Entity-Type Classification | Accepted | Adopts the two-threshold, three-tier confidence-score policy (auto-classify-eligible / flag-for-review / trigger-expansion) as the MIF-level classification pattern and adds optional entity_type fields `aliases`, `exemplars`, `negative_examples` (ontology schema 1.1.0) |
| [ADR-021](ADR-021-container-profile.md) | Container Profile: A Derived Transport Envelope for Multi-Memory Corpora | Accepted (amended → what a container leaves out) | Defines an OPTIONAL, single-file `*.corpus.json` transport envelope derived from a Bundle, with vendor-specific corpus metadata (compression manifests, version DAGs) routed through a generalized `extensions` mechanism rather than native MIF vocabulary (reframes issue #77) |
| [ADR-022](ADR-022-ontology-reference-version-latest.md) | `latest` as the Version of an Ontology Reference | Accepted | An ontology reference's `version` may be the literal `latest`, meaning the version of the definition the consumer has loaded for that `id`; a definition's own version stays a semantic version |
| [ADR-023](ADR-023-relationship-inverse-and-weight.md) | `inverse` and `weight` on Relationship Definitions | Accepted | An ontology relationship definition may name its `inverse` and give a default `weight` for following it; a bundle declaration, which already has `inverse`, gets `weight`; a type with no declared weight has the weight 1 |
| [ADR-024](ADR-024-ontology-discovery-strategies.md) | Discovery Strategies in an Ontology | Accepted | An ontology may name routes through its relationships (`discovery.strategies`, with `discovery.description`): a start type and the set of relationship types to follow, each from either end or in a stated direction; the JSON-LD projection keeps them. |
| [ADR-025](ADR-025-conformance-level-of-every-field.md) | A Conformance Level for Every Concept Field | Proposed | States the conformance level of `title`, `modified`, `tags`, `aliases`, `ontology`, `entity`, `properties`, core `provenance`, a relationship's `strength` and `metadata`, and `documents`, which had none in the specification, as a SHOULD in the 1.x line, and lists the level of every concept field. Places the frontmatter edge of a relationship at Level 1 |
| [ADR-026](ADR-026-one-decay-formula.md) | One Formula for Exponential Decay | Proposed, except the formula (accepted 2026-12-27) | Exponential decay is `0.5^(t/halfLife)`, a true half-life as ADR-008 notes, counted from a strength of 1 at the last reinforcement; the `strength` alias of `decay.currentStrength` is deprecated |
| [ADR-027](ADR-027-relationship-validity-window.md) | Validity of a Relationship, in its `metadata` | Accepted | A relationship may say when it holds: `validFrom` and `validUntil` in its `metadata`, with the values that a concept's keys take; the window is about the relationship alone |
| [ADR-028](ADR-028-links-between-bundles.md) | Links Between Bundles: Declared Bundles and One Resolution Rule | Accepted | A bundle names the bundles it links to in `.mif/config.yaml` (`linked_bundles`); a `urn:mif:<uuid>` target resolves by concept `id` against the bundle itself, then those bundles in the order declared; a target that does not resolve is kept and reported, and never makes a concept invalid |
| [ADR-029](ADR-029-ontology-extends-inherits-entity-types.md) | An Ontology Inherits Entity Types Through `extends` | Accepted (amended → traits, relationships, and namespaces of a chain) | An ontology inherits the entity types, traits and relationships of every ontology in its `extends` chain; the chain is read parents first, and an entity type read later replaces one of the same name whole; a chain may be any depth, which amends ADR-004; amended 2026-12 by ADR-030 |
| [ADR-030](ADR-030-definitions-of-one-name-in-an-extends-chain.md) | Which Definition Holds When a Chain Defines a Name Again | Accepted (amended → `requires` of an extended trait; empty `from` and `to`, discovery patterns, fields of a namespace; links to entities; several claims on one entity; a second conflict on one field) | A trait defined again replaces the inherited one whole; a relationship is resolved field by field, the nearest ontology first, and unrelated ontologies that differ are a conflict; an override on one path wins over the unchanged field on another; namespaces are inherited; the three base-type roots mean the same with and without the underscore |
| [ADR-031](ADR-031-name-keys-lost-in-the-jsonld-export.md) | The JSON-LD Export of an Ontology Names Each Key It Loses | Accepted | An export names each key of an ontology that it does not carry: a warning, and an error with `--strict` |
| [ADR-032](ADR-032-declared-metadata-of-a-relationship.md) | An Ontology Declares the Metadata That a Relationship Takes | Accepted | A relationship can declare its metadata keys and their types; only then is its metadata checked; the block is one field in a chain |
| [ADR-033](ADR-033-mappings-to-outside-vocabularies.md) | Mappings of an Ontology to Outside Vocabularies | Accepted | `mappings` on entity types, relationships and attributes, under the five SKOS match properties; `source_vocab` and `source_class` are not converted |
| [ADR-034](ADR-034-address-of-each-ontology-s-relationships.md) | Relationships and Attributes Have the Address of Their Ontology | Accepted | Each relationship and attribute has an address under its ontology; an inherited one keeps the parent address; the core relationships keep theirs; `base_uri` sets another base |
| [ADR-035](ADR-035-json-ld-context-of-each-ontology.md) | A JSON-LD Context Made From Each Ontology | Accepted | `yaml2jsonld.py --context` makes a context from an ontology and its chain; a projection can name it, so attributes and relationships reach RDF |
| [ADR-036](ADR-036-confidence-in-one-statement.md) | Confidence in One Statement of a Concept | Accepted | `provenance.statements` gives one attribute or one relationship a confidence of its own; `provenance.confidence` holds for the rest |
| [ADR-037](ADR-037-ordinary-words-for-a-relationship.md) | An Ontology Holds the Ordinary Words for a Relationship | Accepted | A relationship can have `phrases`, with the lists `forward` and `backward`, in one language; the block is one field in a chain; a phrase of small words only is reported and not used |
| [ADR-038](ADR-038-base-type-namespaces-without-the-underscore.md) | Base-Type Namespaces Are Written Without the Underscore | Accepted | Supersedes ADR-005: a namespace names its base type as `semantic`, `episodic` or `procedural`; the form with the underscore is still read and no check reports it; the visibility prefixes keep their underscore |

## Creating New ADRs

1. Copy the structure from a recent ADR (e.g. [ADR-009](ADR-009-okf-compliance-superset.md)) as the Structured MADR exemplar
2. Use sequential numbering: `ADR-NNN-short-title.md`
3. Fill in all sections: frontmatter, Status, Context, Decision Drivers, Considered Options (with risk assessments), Decision, Consequences (Positive/Negative/Neutral), Decision Outcome, Related Decisions, Links, More Information, and Audit
4. In the **Audit** section, cite an anchor you have opened and confirmed; if a finding cannot be confirmed, set the audit `Status: Pending` rather than inventing a citation. Prefer a durable anchor (job id, step `name:`, heading text, field name — something `grep -n` still finds after the file changes) over a raw `file:line` range into a file that churns, such as a CI workflow: raw line numbers silently drift as steps are added/removed, and a citation that no longer points at what it claims defeats the point of auditing (see ADR-012's Audit section for the pattern, and #241 for the existing ADRs still on raw line numbers). Also record the **audited revision** (commit SHA) for each dated Audit entry: an anchor persisting across commits doesn't guarantee what it *does* hasn't changed underneath it — pin the commit so a future reader can `git show <sha>:<file>` and verify the citation against exactly what was true at audit time, not just against whatever currently has a matching anchor

   The records moved from `adr/` to `docs/adr/` in December 2026. An Audit entry
   dated before the move cites `adr/` paths, because that is where the files
   were at its audited revision: `git show <sha>:adr/<file>` resolves there and
   `git show <sha>:docs/adr/<file>` does not. Do not rewrite those paths. An
   entry audited after the move cites `docs/adr/`.

5. Update this index, and name related ADRs in the `related` frontmatter. Where the new record changes an earlier one, name it there too

## Status Values

Structured MADR frontmatter uses the standard MADR status enum:

- **proposed** - Under discussion
- **accepted** - Decision approved and in effect
- **deprecated** - No longer recommended
- **superseded** - Replaced by another ADR

An amended decision keeps `status: accepted` and documents the change in its `## Status` line plus an `## Amendment` section (see [ADR-007](ADR-007-github-raw-urls-for-schema-ids.md)).
