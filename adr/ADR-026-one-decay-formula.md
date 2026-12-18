---
title: "One Formula for Exponential Decay"
description: "Exponential decay is 0.5^(t/halfLife), counted from a strength of 1 at the last reinforcement, so that strength is one half after one half-life, as ADR-008 already notes. The alias strength for currentStrength is deprecated."
type: adr
category: architecture
tags:
  - temporal
  - decay
  - specification
status: proposed
created: 2026-12-17
updated: 2026-12-18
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
use the factor `0.5^(t/halfLife)`. A tool written from the specification alone
gets another number for the same concept, and calls it stale sooner.

The two tools do not agree with each other either. ADR-008 writes the
calculation as `currentStrength = initialStrength * (0.5 ^ (elapsed /
halfLife))`, and no field holds an initial strength. The formula of §9.2 has
no such factor: strength is 1 at `t = 0`. `mnemonic` multiplies the factor by
the strength that the concept has stored, counts `t` from `last_accessed` or
`created`, and writes the product back without moving that time. A concept
with a stored strength of 0.6, one half-life after its last access, is 0.30 in
`mnemonic` and 0.50 by the formula without the factor, and `mnemonic` lowers
it again at its next run.

The stored value has two names as well: `decay.currentStrength`, and
`decay.strength`, which the schema calls an alias. The second is also the name
of a relationship's strength, which is another thing.

### Current Limitations

1. **Two formulas**, one in the normative text and one in a decision, the guide,
   and the tools.
2. **A half-life that is not one.**
3. **No stated starting strength.** ADR-008 has an `initialStrength` that no
   field holds, the specification has none, and one tool uses the stored
   strength.
4. **Two names for one value**, with no rule for a concept that holds both.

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

### Option 3: `0.5^(t/halfLife)`, from a strength of 1 (chosen)

**Description**: The normative text takes the factor that ADR-008 calls
canonical. As in §9.2 today, the formula has no starting strength: strength is
1 at the last reinforcement. The stored `currentStrength` is a record of a
result and no input. The alias is deprecated and still read.

**Advantages**:

- No concept changes.
- Strength depends on the times and the half-life in the concept alone, so two
  tools that read the same concept compute the same number, whenever each of
  them runs.
- The shape of the formula in §9.2 stays; only the base changes.

**Disadvantages**:

- A tool that implements today's text computes a higher strength after the
  change.
- `mnemonic` has to change: it multiplies by the stored strength.
- A reinforcement cannot leave a concept at less than full strength. A
  `strengthDelta` in `reinforcementHistory` stays a record that the formula
  does not use.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low to medium. Two kinds of tool change.

### Option 4: `initialStrength * 0.5^(t/halfLife)`, from the stored strength

**Description**: The formula of ADR-008's implementation note as it stands. The
stored `currentStrength` is the strength at a stated time, and strength now is
that value times the factor for the time since.

**Advantages**:

- A reinforcement can raise strength by a part, and `strengthDelta` has a use.
- It is close to what `mnemonic` does.

**Disadvantages**:

- The schema has no field for the time at which `currentStrength` was
  computed. Without it, a tool cannot tell how much decay the stored value
  already holds, and applies it twice, as `mnemonic` does today. The option
  needs a new field in every concept that decays.
- The result depends on which tool wrote the stored value last, and when.
- Today's §9.2 has no such factor, so this is a second change to the
  normative formula.

**Risk Assessment**:

- **Technical Risk**: Medium. A new field, and a rule for concepts without it.
- **Schedule Risk**: Medium.
- **Ecosystem Risk**: Medium.

Not chosen. It can be proposed later as an addition: with a field for the time
of the stored value, the formula of this decision is the case in which that
value is 1.

## Decision

For the model `exponential`:

```text
strength = 0.5 ^ (t / halfLife)
```

`t` is the time since the latest of `decay.lastReinforced`, `lastAccessed`,
`recordedAt`, and `created`, and is never below 0. `halfLife` is an ISO 8601
duration greater than 0, in which a year is 365 days and a month 30.

The formula has no starting strength. Strength is 1 at `t = 0`, as in §9.2
today, and an access or a reinforcement sets `t` back to 0 (ADR-008,
"Reinforcement"). The `initialStrength` in ADR-008's implementation note is 1.

- A consumer MUST NOT multiply the factor by a stored `currentStrength`.
- `reinforcementHistory[].strengthDelta` is a record of what a tool did. The
  formula does not use it.

`decay.strength` is deprecated:

- A reader MUST accept it as `currentStrength`. Where both are there,
  `currentStrength` holds.
- A writer MUST write `currentStrength` and SHOULD NOT write `strength`.
- The alias is removed no earlier than the next major version.

`currentStrength` is a record of what some tool computed at some time. A
consumer that has `halfLife` SHOULD compute the strength and SHOULD NOT take
the stored value for the strength now. A tool that stores `currentStrength`
SHOULD store the result of the formula.

This decision changes the model `exponential` only. `linear`, `step`, and
`none` stay as §9.2 has them.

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
2. Text, decision, and guide agree, and so do the tools that follow them.

### Negative

1. This is a change of behaviour and not an addition. A tool that follows
   today's text must change, and reports a higher strength afterwards: 0.50
   where it reported 0.37. None is known in the organization.
2. `mnemonic` must change in three ways: it multiplies the factor by the
   stored strength, it counts `t` from `last_accessed` or `created` and does
   not read `decay.lastReinforced`, `lastAccessed`, or `recordedAt`, and it
   writes `strength` where a concept has that key.
3. Whatever acts on a threshold of strength, such as the archival threshold
   of ADR-008 or the compression criterion of §5.6.2, acts later for a tool
   that moves from the old formula.

### Neutral

1. No concept becomes invalid, and the schema change is one annotation. The
   computed value changes, so the release notes cannot call the change
   additive. It is proposed for a minor version as the correction of a
   contradiction between the formula and the name `halfLife`, which the
   accepted ADR-008 already resolves this way, with an entry under "Changed" in
   `CHANGELOG.md` that gives both formulas and the table above. Whether a
   changed normative formula needs a major version instead (`CONTRIBUTING.md`,
   "Backward Compatibility") is for the owner of the specification to decide on
   acceptance.
2. The schema gets a mirror of its own for the release (ADR-016). Released
   mirrors are not edited.

## Decision Outcome

Not implemented. If accepted, the change touches:

- `SPECIFICATION.md` §9.2 and §9.3 (the formula), and the examples that write
  `decay.strength` in §5.2, §9.4, and Appendix A
- `profiles/ai-memory/SPECIFICATION.md`: the sentence in §3 that the formulas
  are identical, the formula in §3.1 and its relation to the curve
  `R = e^(-t / S)` beside it, and the example in §3.3, which writes
  `decay.strength`
- `docs/GETTING-STARTED.md`: the decay example, which writes
  `decay.strength`
- `docs/SCHEMA-REFERENCE.md`: the row for `decay.currentStrength`, which
  offers `strength` as an alias
- `profiles/ai-memory/examples/level-3-citations.md`: `decay.strength`
- `schema/mif.schema.json`: `deprecated: true` on `decay.strength`
- `CHANGELOG.md`: an entry under "Changed"
- The specification pages that are generated from `SPECIFICATION.md`
- ADR-008: an Amendment section, as `adr/README.md` describes for an amended
  decision. It amends the text of the decision itself and does not only point
  here: the curve `e^(-t/halfLife)` under "Technical Characteristics" and in
  "Decision Outcome", and the `initialStrength` in "Decay Calculation". The
  row of its audit that records `e^(-t/halfLife)` in the specification is a
  dated record and stays; the amendment gets an audit entry of its own
- The `mnemonic` repository: `skills/custodian/lib/decay.py`, as the Negative
  consequences list

## Related Decisions

- [ADR-008: Decay Model Rationale (Configurable Temporal Freshness)](ADR-008-decay-model-rationale.md)

## Links

- `SPECIFICATION.md`, at the sections named above.

## More Information

- **Date:** 2026-12-17
- **Related ADRs:** ADR-008.

## Audit

### 2026-12-18

**Audited revision:** `106f55c37c25aaf5da41ca7cc5b2619a6c903b3b`

**Status:** Pending

**Findings:**

| Finding | Files | Reference | Assessment |
|---------|-------|-----------|------------|
| The normative formula is `e^(-t/halfLife)` | `SPECIFICATION.md` | §9.2, row `exponential`; §9.3 | confirmed |
| ADR-008 calls `0.5^(t/halfLife)` canonical | `adr/ADR-008-decay-model-rationale.md` | "Decay Calculation", the note | confirmed |
| Authors are told that strength halves | `docs/GETTING-STARTED.md` | "Decay Values" | confirmed |
| `strength` is an alias for `currentStrength` | `schema/mif.schema.json` | `$defs.TemporalMetadata.properties.decay.properties.strength.description` | confirmed |
| ADR-008 writes the calculation with an `initialStrength` factor | `adr/ADR-008-decay-model-rationale.md` | "Decay Calculation", the formula | confirmed |
| ADR-008 gives `e^(-t/halfLife)` as the curve of its decision | `adr/ADR-008-decay-model-rationale.md` | "Technical Characteristics" of Option 3; "Decision Outcome" | confirmed |
| ADR-008 says that an access or a reinforcement resets decay | `adr/ADR-008-decay-model-rationale.md` | "Reinforcement" | confirmed |
| No field holds an initial strength or the time of the stored strength | `schema/mif.schema.json` | `$defs.TemporalMetadata.properties.decay.properties` | confirmed |
| The profile repeats the formula, and says that its formulas and the core's are identical | `profiles/ai-memory/SPECIFICATION.md` | §3, the first paragraph; §3.1 | confirmed |
| The alias is written in the specification's examples | `SPECIFICATION.md` | §5.2; §9.4; Appendix A | confirmed |
| The alias is written in the guide, the profile, and a profile example | `docs/GETTING-STARTED.md`; `profiles/ai-memory/SPECIFICATION.md`; `profiles/ai-memory/examples/level-3-citations.md` | the decay example; §3.3; `temporal.decay` | confirmed |
| The schema reference offers `strength` as an alias | `docs/SCHEMA-REFERENCE.md` | the row `decay.currentStrength` | confirmed |
| The plugin computes a true half-life | `obsidian-plugin` repository, `src/engine/temporal.ts` at `50a12c8` | `decayStrength` | confirmed on 2026-12-17, and read again on 2026-12-18: the file is unchanged since that commit |
| `mnemonic` multiplies the factor `0.5^(days / half_life)` by the stored strength | `mnemonic` repository, `skills/custodian/lib/decay.py` at `6bc558d` | `calculate_strength` | confirmed |
| `mnemonic` counts from `temporal.last_accessed`, else `created`; reads `currentStrength`, else `strength`; and writes back under whichever key the concept has | `mnemonic` repository, `skills/custodian/lib/decay.py` at `6bc558d` | `update_decay` | confirmed |
| A breaking change needs a major version | `CONTRIBUTING.md` | "Backward Compatibility" | confirmed |

**Summary:** The findings describe the state that the proposal would change.
None of the proposal is implemented.

**Action Required:** Accept or reject the proposal.
