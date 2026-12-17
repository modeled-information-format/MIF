---
title: "One Formula for Exponential Decay"
description: "Exponential decay is 0.5^(t/halfLife), so that strength is one half after one half-life, as ADR-008 already notes. The alias strength for currentStrength is deprecated."
type: adr
category: architecture
tags:
  - temporal
  - decay
  - specification
status: proposed
created: 2026-12-17
updated: 2026-12-17
author: MIF Maintainers
project: MIF
technologies:
  - json-schema
audience:
  - developers
  - architects
related:
  - ADR-008-decay-model-rationale.md
---

# ADR-026: One Formula for Exponential Decay

## Status

Proposed

## Context

### Background and Problem Statement

The specification gives exponential decay as `e^(-t/halfLife)` (§9.2). After
one half-life, that is 0.37, not one half. ADR-008 notes the conflict and calls
`0.5^(t/halfLife)` canonical, and `docs/GETTING-STARTED.md` tells authors that
strength halves every half-life. The normative text was not changed.

Tools follow the name of the field: the Obsidian plugin and `mnemonic` both
compute `0.5^(t/halfLife)`. A tool written from the specification alone gets
another number for the same concept, and calls it stale sooner.

The stored value has two names as well: `decay.currentStrength`, and
`decay.strength`, which the schema calls an alias. The second is also the name
of a relationship's strength, which is another thing.

### Current Limitations

1. **Two formulas**, one in the normative text and one in a decision, the guide,
   and the tools.
2. **A half-life that is not one.**
3. **Two names for one value**, with no rule for a concept that holds both.

## Decision Drivers

### Primary Decision Drivers

1. **The same concept, the same strength**, in every tool.
2. **The field means what its name says.**

### Secondary Decision Drivers

1. **No concept becomes invalid.**

## Considered Options

### Option 1: Keep `e^(-t/halfLife)`, and rename the field

**Description**: The formula stays, and `halfLife` becomes a time constant.

**Advantages**:

- The normative formula does not change.

**Disadvantages**:

- Every concept that has a `halfLife` must be edited.
- Every tool that computes a half-life must change.

**Risk Assessment**:

- **Technical Risk**: Medium.
- **Schedule Risk**: High.
- **Ecosystem Risk**: High.

### Option 2: Leave both, and say so

**Description**: State that tools may differ.

**Advantages**:

- No change.

**Disadvantages**:

- The same concept is fresh in one tool and stale in another.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: High.

### Option 3: `0.5^(t/halfLife)` (chosen)

**Description**: The normative text takes the formula that ADR-008 names and
tools use. The alias is deprecated and still read.

**Advantages**:

- Concepts and known tools stay as they are.

**Disadvantages**:

- A tool that implements today's text computes a higher strength after the
  change.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low.

## Decision

For the model `exponential`:

```text
strength = 0.5 ^ (t / halfLife)
```

`t` is the time since the latest of `decay.lastReinforced`, `lastAccessed`,
`recordedAt`, and `created`, and is never below 0. `halfLife` is an ISO 8601
duration
greater than 0, in which a year is 365 days and a month 30.

`decay.strength` is deprecated:

- A reader MUST accept it as `currentStrength`. Where both are there,
  `currentStrength` holds.
- A writer MUST write `currentStrength` and SHOULD NOT write `strength`.
- The alias is removed no earlier than the next major version.

`currentStrength` is a record of what some tool computed at some time. A
consumer that has `halfLife` SHOULD compute the strength.

### In Markdown

```yaml
temporal:
  recordedAt: 2026-01-01T00:00:00Z
  decay:
    model: exponential
    halfLife: P30D
    currentStrength: 0.5     # on 2026-01-31; was `strength`
```

### In JSON-LD

```json
"temporal": {
  "@type": "TemporalMetadata",
  "recordedAt": "2026-01-01T00:00:00Z",
  "decay": { "model": "exponential", "halfLife": "P30D", "currentStrength": 0.5 }
}
```

| Age | Today's text | This decision |
| --- | --- | --- |
| 1 half-life | 0.37 | 0.50 |
| 2 half-lives | 0.14 | 0.25 |
| 3 half-lives | 0.05 | 0.13 |

## Consequences

### Positive

1. One number for one concept.
2. Text, decision, guide, and tools agree.

### Negative

1. A tool that follows today's text must change. None is known in the
   organization.

### Neutral

1. The change is additive, so the specification's minor version rises, with a
   schema mirror of its own (ADR-016). Released mirrors are not edited.

## Decision Outcome

Not implemented. If accepted, the change touches:

- `SPECIFICATION.md` §9.2, §9.3, and the examples in §5.2 and §9.4
- `profiles/ai-memory/SPECIFICATION.md` §3.1
- `schema/mif.schema.json`: `deprecated: true` on `decay.strength`
- ADR-008: an amendment that points here

## Related Decisions

- [ADR-008: Decay Model Rationale (Configurable Temporal Freshness)](ADR-008-decay-model-rationale.md)

## Links

- `SPECIFICATION.md`, at the sections named above.

## More Information

- **Date:** 2026-12-17
- **Related ADRs:** ADR-008.

## Audit

### 2026-12-17

**Audited revision:** `106f55c37c25aaf5da41ca7cc5b2619a6c903b3b`

**Status:** Pending

**Findings:**

| Finding | Files | Reference | Assessment |
|---------|-------|-----------|------------|
| The normative formula is `e^(-t/halfLife)` | `SPECIFICATION.md` | §9.2, row `exponential`; §9.3 | confirmed |
| ADR-008 calls `0.5^(t/halfLife)` canonical | `adr/ADR-008-decay-model-rationale.md` | "Decay Calculation", the note | confirmed |
| Authors are told that strength halves | `docs/GETTING-STARTED.md` | "Decay Values" | confirmed |
| `strength` is an alias for `currentStrength` | `schema/mif.schema.json` | `$defs.TemporalMetadata.properties.decay.properties.strength.description` | confirmed |
| The profile repeats the formula | `profiles/ai-memory/SPECIFICATION.md` | §3.1 | confirmed |
| The plugin computes a true half-life | `obsidian-plugin` repository, `src/engine/temporal.ts` at `50a12c8` | `decayStrength` | confirmed |

**Summary:** The findings describe the state that the proposal would change.
None of the proposal is implemented.

**Action Required:** Accept or reject the proposal.
