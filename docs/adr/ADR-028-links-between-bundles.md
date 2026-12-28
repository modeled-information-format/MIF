---
title: "Links Between Bundles: Declared Bundles and One Resolution Rule"
description: "A bundle names the bundles it links to in its configuration, and a urn:mif:<uuid> target resolves by concept id against the bundle itself and then against those bundles, in the order declared. A target that does not resolve is kept and may be reported."
type: adr
category: architecture
tags:
  - relationships
  - bundles
  - resolution
status: accepted
created: 2026-12-24
updated: 2026-12-27
author: MIF Maintainers
project: MIF
technologies:
  - json-schema
  - yaml
audience:
  - developers
  - architects
related:
  - ADR-009-okf-compliance-superset.md
  - ADR-012-okf-conformance-tested-invariant.md
---

# ADR-028: Links Between Bundles: Declared Bundles and One Resolution Rule

## Status

Accepted

## Context

### Background and Problem Statement

A relationship's `target` is a bundle-relative path or a `urn:mif:<uuid>`
identifier. The specification says that a `urn:mif:` target SHOULD be reserved
for a concept outside the bundle (§5.3). It says nothing more: not where a tool
looks for that concept, not what a tool does when it cannot find it, and not
how two tools come to the same answer.

So a link out of a bundle is allowed and resolves nowhere. An author who keeps
shared material in one bundle and each work in a bundle of its own can write
the link, and no tool can follow it.

### Current Limitations

1. **No rule for finding the target.** A `urn:mif:<uuid>` names a concept by
   `id`. Nothing says which bundles to search.
2. **No tool resolves one.** `scripts/okf_validate.py` skips every target that
   starts with `urn:`, and refuses to read a file outside the bundle tree.
3. **A bundle does not record what it depends on.** Nothing in a bundle says
   which other bundles its links point into.

## Decision Drivers

### Primary Decision Drivers

1. **Two tools, one answer.** The same bundle resolves the same way in every
   tool that resolves at all.
2. **The bundle records its dependencies.** A reader, or a tool, can see which
   bundles a bundle links to without reading every concept.
3. **Broken links stay tolerated.** OKF tolerates a broken link (ADR-009,
   ADR-012). A link out of a bundle that does not resolve must not make a
   concept invalid.

### Secondary Decision Drivers

1. **No change to a concept.** The relationship object is closed, and existing
   concepts with `urn:mif:` targets stay valid.
2. **A tool never reads a place the author did not name.**

## Considered Options

### Option 1: Bundles declared in the bundle configuration (chosen)

**Description**: `.mif/config.yaml` gets a list, `linked_bundles`. Each entry
has a `name` and a `location`. A `urn:mif:<uuid>` target resolves by concept
`id` against the bundle itself, then against each declared bundle in the order
declared.

**Advantages**:

- The search list is part of the bundle, so every tool has the same one.
- A validator can report a target that resolves nowhere.
- A tool reads only the locations the author declared.

**Disadvantages**:

- A new configuration field, and a schema for it.
- A `location` that is a path only holds on a machine where the other bundle
  is at that path.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low. Tools that do not resolve behave as they do today.

### Option 2: The caller hands the tool a list of bundle roots

**Description**: The specification only says that a tool MAY be given a list
of bundle folders to search. Nothing is recorded in the bundle.

**Advantages**:

- No schema change.

**Disadvantages**:

- Two tools given different lists resolve the same bundle differently.
- The bundle does not record what it depends on.
- A validator cannot tell a broken link from a list that was not given.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Medium. Results depend on how each tool is started.

Not chosen.

### Option 3: Put the location in the target

**Description**: A target names the bundle and the concept, for example
`mif://<authority>/<namespace>/<concept-id>` (§19.2) or a path that leaves the
bundle (`../other/semantic/x.md`).

**Advantages**:

- Each link is complete by itself.

**Disadvantages**:

- A location is repeated in every link, and every link changes when the other
  bundle moves.
- A path that leaves the bundle makes the body link point outside the bundle,
  which a tool that publishes the bundle alone cannot follow.
- §19.2 gives the `mif:` scheme a form and no resolution rule either.

**Risk Assessment**:

- **Technical Risk**: Medium.
- **Schedule Risk**: Medium.
- **Ecosystem Risk**: Medium.

Not chosen.

### Option 4: A registry that maps a concept id to its bundle

**Description**: A shared service or file maps every `id` to a location.

**Advantages**:

- A link resolves from anywhere.

**Disadvantages**:

- MIF is local-first (§2.4). A registry is a service that someone runs.

**Risk Assessment**:

- **Technical Risk**: High.
- **Schedule Risk**: High.
- **Ecosystem Risk**: High.

Not chosen.

## Decision

A bundle MAY declare the bundles it links to, in `.mif/config.yaml`:

```yaml
linked_bundles:
  - name: universe
    location: ../universe
  - name: house-style
    location: https://example.org/bundles/house-style/
```

- `name` is a kebab-case token, unique in the list. It is how a tool names the
  bundle in a report.
- `location` is where the bundle's root is: a path, or an absolute URI. A
  relative path is relative to the root of the bundle that declares it. The
  root of a bundle is the folder that holds its `.mif/` folder, or its concept
  folders when it has none.

A `urn:mif:<uuid>` target of a relationship names the concept whose
frontmatter `id` is that UUID, compared without regard to letter case. A tool
that resolves such a target does this:

1. It looks for the concept in the bundle that holds the relationship.
2. It then looks in each bundle of `linked_bundles`, in the order declared.
   The first bundle that holds the concept is the answer.
3. It does not look anywhere else. The `linked_bundles` of a linked bundle
   are not followed.

- A target that does not resolve is kept as written. The concept that holds it
  stays valid. A tool MUST NOT refuse a concept, or drop a relationship,
  because a `urn:mif:` target did not resolve. A validator SHOULD report it,
  as it reports a broken path link.
- A tool MAY be unable to read a location: a folder that is not there, or a
  URI scheme it does not read. It treats that bundle as holding nothing, and
  SHOULD report the bundle by `name`.
- A `location` that is the root of the declaring bundle, or a folder that
  holds it (`..`, `/`), is not another bundle. A tool SHOULD NOT read it, and
  SHOULD report it in the same way.
- When more than one linked bundle holds the UUID, the first in declared order
  is the answer, and a validator SHOULD report the others.
- Resolving is OPTIONAL. A tool that does not resolve behaves as it does
  today. A tool that says it resolves links between bundles MUST follow the
  steps above.
- The frontmatter entry and its body line keep the `urn:mif:<uuid>` target. A
  tool MAY show a resolved target as a link to the concept's file.
- A tool MUST NOT read a location that the bundle does not declare in order
  to resolve a target, and SHOULD NOT read a network location unless its user
  has allowed that.

The reserved sub-namespaces of `urn:mif:` (§6.1), such as `urn:mif:entity:…`,
never name a concept and are not resolved by this rule.

### Decided by the owner on 2026-12-24

1. Declared bundles in configuration (Option 1), over a list of roots handed
   to the tool (Option 2).

## Consequences

### Positive

1. A link out of a bundle has one defined answer.
2. A bundle shows which bundles it depends on.
3. Every existing bundle and concept stays valid.

### Negative

1. A `location` that is a relative path breaks when either bundle moves and
   the other does not. The link is then unresolved, and reported.
2. Resolution is one level deep. A concept two bundles away is reached only if
   the author declares that bundle too.

### Neutral

1. The change adds one optional configuration key and no MUST for a tool that
   does not resolve. It goes into the next minor version of the
   specification.
2. `.mif/config.yaml` is open to other keys today, so an existing bundle may
   already hold a `linked_bundles` key in another form. It would then fail the
   check of that file. No bundle in this repository has the key. Bundles
   outside it were not checked.

## Decision Outcome

Implemented with this record:

- `SPECIFICATION.md`: §3.3 (the root of a bundle), a new §5.3.1, §8.5, §18
- `schema/relationship-types-config.schema.json` and its served copy:
  `linked_bundles`
- `scripts/okf_validate.py`: `--resolve-links`, which resolves each
  `urn:mif:<uuid>` relationship target and reports, as warnings, a target that
  does not resolve, a `urn:mif:` target that is not a concept identifier, a
  linked bundle that cannot be read or is not read, and a UUID that more
  than one linked bundle holds
- `scripts/test_linked_bundles.py` and the bundles under `test/linked_bundles/`
- `CHANGELOG.md`

Not in this repository: the same rule in `mif-rs` (`mif validate` and the
document-set check), which follows as a change of its own.

## Related Decisions

- [ADR-009: OKF Compliance as a Superset (Pinned OKF v0.1)](ADR-009-okf-compliance-superset.md): broken links are tolerated.
- [ADR-012: OKF Conformance Enforced as a Tested CI Invariant](ADR-012-okf-conformance-tested-invariant.md)

## Links

- `SPECIFICATION.md`, at the sections named above.

## More Information

- **Date:** 2026-12-24
- **Related ADRs:** ADR-009, ADR-012.

## Audit

### 2026-12-24

**Audited revision:** `87db2b0a0e6e6f82cc64a544a9dcdea3176a13b9`

**Status:** Compliant

**Findings:**

| Finding | Files | Reference | Assessment |
|---------|-------|-----------|------------|
| A `urn:mif:` target is reserved for a concept outside the bundle, with no resolution rule | `SPECIFICATION.md` | §5.3, the paragraph after the frontmatter example | confirmed |
| A concept's `@id` is `urn:mif:<uuid>`, and the reserved sub-namespaces never name a concept | `SPECIFICATION.md` | §6.1, "Identifiers" | confirmed |
| The validator skips a target that starts with `urn:` | `scripts/okf_validate.py` | `_resolve` | confirmed |
| The validator does not read a target outside the bundle tree | `scripts/okf_validate.py` | `_temporal_findings` | confirmed |
| The configuration file is open to other keys | `schema/relationship-types-config.schema.json` | the root `additionalProperties` | confirmed |

### 2026-12-27

The entry above describes the state before this decision was carried out. This one
describes the released state.

**Audited revision:** `5615baaab440f26a97447b0a76b57f7f8d0c1166` (v1.6.0)

**Status:** Compliant

**Findings:**

| Finding | Files | Reference | Assessment |
|---------|-------|-----------|------------|
| The specification has the resolution rule | `SPECIFICATION.md` | §5.3.1 | compliant |
| A configuration may list `linked_bundles`, with a name and a location | `schema/relationship-types-config.schema.json` | `$defs.LinkedBundle` | compliant |
| `--resolve-links` resolves a target, and reports one that does not resolve as a warning | `scripts/okf_validate.py` | `--resolve-links` | compliant |
| Tests cover the order, a missing bundle, and a refused location | `scripts/test_linked_bundles.py` | the listed checks | compliant |
