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
updated: 2026-12-27
author: MIF Maintainers
project: MIF
technologies:
  - json-schema
audience:
  - developers
  - architects
related:
  - ADR-008-decay-model-rationale.md
  - ADR-012-okf-conformance-tested-invariant.md
  - ADR-025-conformance-level-of-every-field.md
---

# ADR-026: One Formula for Exponential Decay

## Status

Proposed, except the formula. The owner accepted `0.5^(t / halfLife)` on 2026-12-27, as
the correction of a contradiction with the accepted
[ADR-008](ADR-008-decay-model-rationale.md). SPECIFICATION.md §9.2 and §9.3 and the AI
Memory profile have it. Everything else in this record is still proposed. "Today's text"
below means the text before that day.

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
5. **"Reset or slow."** §9.3 and ADR-008 say that an access can reset decay or
   slow it, and no formula says how it would slow. Two tools that slow it in
   ways of their own compute two strengths.
6. **Two places for the time of a reinforcement**: `decay.lastReinforced`, and
   the `timestamp` of each entry of `reinforcementHistory`. Nothing says
   whether the second moves `t`.

## Decision Drivers

### Primary Decision Drivers

1. **The same concept, the same strength**, in every tool.
2. **The field means what its name says.**

### Secondary Decision Drivers

1. **No concept becomes invalid.**
2. **No new MUST in the 1.x line.** A rule beside the formula is a SHOULD, so
   that it does not make a tool that conforms today stop conforming
   (`CONTRIBUTING.md`, "Backward Compatibility"). The formula itself cannot
   be softened so; see Neutral 1.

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
- `mnemonic` has to change to give the same number: it multiplies by the
  stored strength.
- A reinforcement cannot leave a concept at less than full strength. A
  `strengthDelta` in `reinforcementHistory` stays a record that the formula
  does not use, and so does the `timestamp` beside it.
- An access that is recorded resets decay. It cannot slow it instead, as §9.3
  and ADR-008 allow in words today.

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

These four are the only times that move `t`. `reinforcementHistory` is a
record of what a tool did: the formula uses neither the `timestamp` nor the
`strengthDelta` of an entry. The schema describes the history as events that
"strengthened or weakened" the concept, so an entry is not always a return to
full strength, and its time cannot stand for one. A time that is kept outside
the concept, such as a record on one device of when the concept was last
opened there, does not move `t` either: the strength of a concept is what any
tool computes from the concept alone. A tool MAY show a figure that takes
such a time into account. It SHOULD say that the figure is its own, and SHOULD
NOT write it into the concept as `currentStrength`. A tool that reinforces a
concept writes `decay.lastReinforced`. It may add an entry to the history as
well. A concept that has an entry in the history and no `lastReinforced` is
counted from the other three times.

The formula has no starting strength. Strength is 1 at `t = 0`, as in §9.2
today, and an access or a reinforcement that is recorded in one of the four
times sets `t` back to 0 (ADR-008, "Reinforcement"). The `initialStrength` in
ADR-008's implementation note is 1.

**Reset, not slow.** §9.3 says that each access "can reset or slow" the
decay, and ADR-008 says the same in two places. Under this decision a recorded
access resets. Decay is slower only where the concept has a longer
`halfLife`, which the formula then uses; a tool that wants frequently used
knowledge to decay more slowly writes a longer `halfLife` into the concept. A
tool SHOULD NOT slow decay in any way that the concept does not hold, such as
a factor of its own, because no other tool can then compute the same strength.
The words "or slow" change in §9.3, in ADR-008, and in the profile, as the
Decision Outcome lists.

- A consumer SHOULD NOT multiply the factor by a stored `currentStrength`.

`decay.strength` is deprecated:

- A reader SHOULD accept it as `currentStrength`, as the schema's description
  of the alias has it today. Where both are there, `currentStrength` holds.
- A tool that computes a strength and stores it SHOULD write it as
  `currentStrength`, and SHOULD NOT write `strength`. Where the concept holds
  `strength`, the tool replaces it with `currentStrength` in the same write,
  so that the concept does not keep two values.
- A tool that carries a concept through without computing a new value, such as
  a converter or a round-trip, keeps the key that it found, unchanged. In the
  JSON-LD projection the key is carried through as well, and the context
  stays as it is. It has one term `strength` (`mif:strength`), shared by a
  relationship's strength and by `decay.strength`, and another term
  `currentStrength` (`mif:currentStrength`). So a `decay.strength` that is
  carried through expands to `mif:strength` under `decay`, and not to
  `mif:currentStrength`. This is a known limit of the alias, and this
  decision does not remove it: a reader of the expanded form that looks for a
  stored decay strength reads both identifiers under `decay`, and it ends as
  tools write `currentStrength`. A term for `strength` under `decay` alone is
  not proposed. With the identifier of `currentStrength`, two keys would
  expand to one identifier, a concept that holds both could not be told
  apart, and compaction would write the deprecated name. And a gating test,
  `check_strength_shared_by_relationship_and_decay`, holds the term to be one
  shared top-level term, because an earlier scoped term dropped
  `decay.strength` from the expansion without an error.
  Renaming it there would break the lossless round-trip that ADR-012 makes a
  gating check, and what ADR-025 calls support of a field: to keep it
  unchanged through a conversion.
- The alias is removed no earlier than the next major version.

These rules are SHOULD in the 1.x line. A tool that writes `decay.strength`,
as the examples of the specification do today, conforms today and goes on
conforming. They are proposed as MUST for the next major version, and this
decision adds no MUST.

`currentStrength` is a record of what some tool computed at some time. A
consumer that has `halfLife` SHOULD compute the strength and SHOULD NOT take
the stored value for the strength now. A tool that stores `currentStrength`
SHOULD store the result of the formula.

The formulas of `linear`, `step`, and `none` stay as §9.2 has them. §9.2
uses `t` in `linear` and `step` as well, with a `ttl`, and does not say where
`t` starts. This decision says it:

- For `linear` and `step`, `t` is the time since `recordedAt`, or since
  `created` where the concept has no `recordedAt`. An access or a
  reinforcement does not move it. A time-to-live is a limit, and reading a
  concept does not extend it.
- `ttl` is an ISO 8601 duration in which, as in `halfLife`, a year is 365
  days and a month 30. `ttl: P3M` is 90 days for every tool.
- A `step` concept with `ttl: P90D` that was recorded 100 days ago and
  accessed yesterday has the strength 0. A `linear` concept with the same
  `ttl`, recorded 60 days ago and accessed yesterday, has about 0.33.
- A concept of any model that has a `ttl` is expired once the `ttl` has
  passed since `recordedAt`, or since `created` where it has no
  `recordedAt`. Its strength is then 0, whatever the formula of its model
  gives, and an access does not change that. The examples of the
  specification pair `ttl: P90D` with `model: exponential` (§5.2, §9.4): such
  a concept with `halfLife: P7D`, recorded 100 days ago and accessed
  yesterday, has the strength 0, and not the 0.91 of the formula.

So an access resets the strength under `exponential` until the `ttl` has
passed, and does nothing under `linear` and `step`. The Obsidian plugin calls
a concept of any model expired once `ttl` has passed since `recordedAt`, with
a strength of 0, which is this rule. Before that time it counts `t` for
`linear` from the latest access, which is not this rule. Whether a
`validUntil` that has passed also puts the strength at 0, as the plugin has
it, is a matter of validity (§9.1) and is not decided here.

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

### Open questions

Added on 2026-12-27, to be answered before the rest is accepted:

1. **Does `modified` count?** `t` starts at the latest of four times, and `modified` is not
   among them. So a concept that was revised yesterday and recorded a year ago is as stale
   as one that nobody touched.
2. **Does a concept with the model `none` expire?** The rule for `ttl` covers "any model".
   §9.2 calls `none` "Permanent concepts".
3. **What is the strength when a duration is missing?** `linear` and `step` need a `ttl`,
   and `exponential` needs a `halfLife`. Both are optional. §9.2 now says that a tool then
   computes no decay.

§9.2 also says that this version does not state where `t` starts. This record would.

### Decided by the owner on 2026-12-18

Review of this record raised these questions. The owner of the specification
answered each on 2026-12-18. The record is still proposed: these answers
settle its content, and accepting it is a separate step.

1. `ttl` and access: a time-to-live runs from `recordedAt`, and an access does not extend it. A concept past its `ttl` is expired, with the strength 0, although it was read yesterday. This holds for every model, `exponential` included. In a `ttl`, as in a `halfLife`, a year is 365 days and a month 30.
2. `decay.strength` in the JSON-LD projection: the context stays as it is, and the limit is recorded. The owner first chose a term for it under `decay`, and withdrew that on the same day when review showed that it makes two keys one identifier and goes against a gating test. The projection renames nothing.
3. Starting strength: 1 at the last reinforcement. The stored value is a record. `mnemonic` changes.
4. What an access does under `exponential`: it resets. Slower decay is a longer `halfLife` in the concept.
5. An access that a tool records outside the concept: it does not move the strength of the concept. A tool shows such a figure as its own and does not write it into the concept. The Obsidian plugin changes.
6. `reinforcementHistory`: a record only. It does not move `t`.
7. Version: the next minor version, with the change named under "Changed" in the changelog. Not held for a major version. Version 1.6.0 was released without it, so this now means a minor version after the record is accepted.

## Consequences

### Positive

1. One number for one concept.
2. Text, decision, and guide agree, and so do the tools that follow them.

### Negative

1. This is a change of behaviour and not an addition. A tool that follows
   today's text must change, and reports a higher strength afterwards: 0.50
   where it reported 0.37. None is known in the organization.
2. `mnemonic` departs from this decision in three ways: it multiplies the
   factor by the stored strength, it counts `t` from `last_accessed` or
   `created` and does not read `decay.lastReinforced`, `lastAccessed`, or
   `recordedAt`, and it writes `strength` where a concept has that key. The
   second gives another number than the formula. The first and the third are
   against a SHOULD.
3. The Obsidian plugin departs in two ways. For `linear`, it counts `t` from
   the latest access until the `ttl` has passed, where this decision counts
   from `recordedAt`. And for every model it
   also counts `t` from the time a concept was last opened on the device,
   which it keeps outside the note.
   For a concept opened yesterday and recorded 60 days ago with a half-life
   of 30 days, it shows about 0.98 where the formula gives 0.25. Under this
   decision that figure is the plugin's own and is to be shown as such.
4. Whatever acts on a threshold of strength, such as the archival threshold
   of ADR-008 or the compression criterion of §5.6.2, acts later for a tool
   that moves from the old formula.
5. A tool that slows decay on access in a way of its own, which the words of
   §9.3 allow today, departs from a SHOULD. The one way that stays is a longer
   `halfLife`.
6. A tool that keeps only `reinforcementHistory` and no `lastReinforced` gets
   no reset from its entries.
7. `decay.strength` stays in concepts that tools only carry through, so both
   keys are met until the alias is removed.

### Neutral

1. No concept becomes invalid, and the schema change is one annotation. The
   rules beside the formula are SHOULD, and the decision adds no MUST. The
   computed value changes, so the release notes cannot call the change
   additive: a tool that follows the formula of today's text conforms today,
   and computes another number than the specification after the change. It is
   proposed for a minor version as the correction of a contradiction between
   the formula and the name `halfLife`, which the accepted ADR-008 already
   resolves this way, with an entry under "Changed" in `CHANGELOG.md` that
   gives both formulas and the table above. `CONTRIBUTING.md`
   ("Backward Compatibility") asks a major version for a breaking change, and
   a changed normative formula is one, as is the end of "slow" as a reading
   of §9.3. The owner of the specification decided on 2026-12-18 that it goes into a
   minor version, after the record is accepted, named under "Changed" in the changelog.
2. The schema gets a mirror of its own for the release (ADR-016). Released
   mirrors are not edited.

## Decision Outcome

The formula is in place (see Status). The rest is not implemented. If accepted, the change
touches:

- `SPECIFICATION.md` §9.2 (the formula of `exponential`, and what `t` counts
  from in each of `linear`, `exponential`, and `step`, how long a year and a
  month are in a `ttl`, and that a concept past its `ttl` has the strength 0
  under every model), §9.3 (the
  formula, and the two sentences on access: that frequently accessed knowledge
  "can reinforce slower decay", and that each access "can reset or slow" the
  decay), and the examples that write `decay.strength` in §5.2, §9.4, and
  Appendix A
- `profiles/ai-memory/SPECIFICATION.md`: the sentence in §3 that the formulas
  are identical, the formula in §3.1 and its relation to the curve
  `R = e^(-t / S)` beside it, the item "Access reinforces" in §3.2, which says
  that a recall "MAY reset or slow decay", and the example in §3.3, which
  writes `decay.strength`
- `docs/GETTING-STARTED.md`: the decay example, which writes
  `decay.strength`
- `docs/SCHEMA-REFERENCE.md`: the row for `decay.currentStrength`, which
  offers `strength` as an alias, and the rows for `reinforcementHistory`,
  which do not say that the formula leaves the history aside
- `profiles/ai-memory/examples/level-3-citations.md`: `decay.strength`
- `schema/mif.schema.json`: `deprecated: true` on `decay.strength`
- `CHANGELOG.md`: an entry under "Changed"
- The specification pages that are generated from `SPECIFICATION.md`
- ADR-008: an Amendment section, as `docs/adr/README.md` describes for an amended
  decision. It has one for the formula since 2026-12-27; the rest is open. It amends the text of the decision itself and does not only point
  here: the curve `e^(-t/halfLife)` under "Technical Characteristics" and in
  "Decision Outcome", the `initialStrength` in "Decay Calculation", and the
  words "reset or slow" in its second secondary driver and "slow or reset" in
  its "Decision Outcome". The
  row of its audit that records `e^(-t/halfLife)` in the specification is a
  dated record and stays; the amendment gets an audit entry of its own
- The `obsidian-plugin` repository: `src/engine/temporal.ts`, which shows the
  figure that counts an access on the device as its own, apart from the
  strength of the concept
- The `mnemonic` repository: `skills/custodian/lib/decay.py`, as the Negative
  consequences list

## Related Decisions

- [ADR-008: Decay Model Rationale (Configurable Temporal Freshness)](ADR-008-decay-model-rationale.md)
- [ADR-012: OKF Conformance Enforced as a Tested CI Invariant](ADR-012-okf-conformance-tested-invariant.md): the lossless round-trip, which a carried `decay.strength` must pass unchanged.
- [ADR-025: A Conformance Level for Every Concept Field](ADR-025-conformance-level-of-every-field.md): to support a field is to keep it unchanged through a conversion.

## Links

- `SPECIFICATION.md`, at the sections named above.

## More Information

- **Date:** 2026-12-17
- **Related ADRs:** ADR-008, ADR-012, ADR-025.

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
| ADR-008 also says that reinforcement can "reset or slow" decay, and "slow or reset" it | `adr/ADR-008-decay-model-rationale.md` | "Secondary Decision Drivers", item 2; "Decision Outcome", the second mitigation | confirmed |
| The specification says that frequent access "can reinforce slower decay" and that each access "can reset or slow" the decay | `SPECIFICATION.md` | §9.3, the list after "Why These Specific Values?" and the sentence after it | confirmed |
| The profile says that each recall "MAY reset or slow decay" | `profiles/ai-memory/SPECIFICATION.md` | §3.2, "Access reinforces" | confirmed |
| Each entry of `reinforcementHistory` requires a `timestamp`; `strengthDelta` is optional; the history is described as events that "strengthened or weakened" the concept; `decay.lastReinforced` is optional | `schema/mif.schema.json` | `$defs.TemporalMetadata.properties.reinforcementHistory`; `$defs.TemporalMetadata.properties.decay.properties.lastReinforced` | confirmed |
| The lossless round-trip from Markdown to JSON-LD and back is a gating check | `adr/ADR-012-okf-conformance-tested-invariant.md` | "Decision", item 1, `okf-conformance` | confirmed |
| No field holds an initial strength or the time of the stored strength | `schema/mif.schema.json` | `$defs.TemporalMetadata.properties.decay.properties` | confirmed |
| The profile repeats the formula, and says that its formulas and the core's are identical | `profiles/ai-memory/SPECIFICATION.md` | §3, the first paragraph; §3.1 | confirmed |
| The alias is written in the specification's examples | `SPECIFICATION.md` | §5.2; §9.4; Appendix A | confirmed |
| The alias is written in the guide, the profile, and a profile example | `docs/GETTING-STARTED.md`; `profiles/ai-memory/SPECIFICATION.md`; `profiles/ai-memory/examples/level-3-citations.md` | the decay example; §3.3; `temporal.decay` | confirmed |
| The schema reference offers `strength` as an alias | `docs/SCHEMA-REFERENCE.md` | the row `decay.currentStrength` | confirmed |
| The table of models uses `t` in `linear`, `exponential`, and `step`, and does not say where `t` starts | `SPECIFICATION.md` | §9.2 | confirmed |
| The plugin counts `t` from the same times for `linear`, `exponential`, and `step` | `obsidian-plugin` repository, `src/engine/temporal.ts` at `50a12c8` | `decayStrength`, called from `freshness` | confirmed |
| The plugin calls a concept expired once `ttl` has passed since `recordedAt`, whatever its strength | `obsidian-plugin` repository, `src/engine/temporal.ts` at `50a12c8` | `freshness`, `ttlExpiry` | confirmed |
| A gating test holds `strength` to be one shared top-level term: for a concept that has `currentStrength` and `strength` under `decay`, it asserts that `mif:strength` is in the expansion of `decay`. Its note says that an earlier scoped term dropped `decay.strength` from the expansion without an error | `scripts/test_jsonld_context_fidelity.py` | `check_strength_shared_by_relationship_and_decay` | confirmed |
| The examples of the specification pair `ttl: P90D` with `model: exponential` | `SPECIFICATION.md` | §5.2 | confirmed |
| The context has a term `strength` for `mif:strength` and another, `currentStrength`, for `mif:currentStrength`, and no term for `strength` under `decay` | `schema/context.jsonld` | the terms `strength` and `currentStrength` | confirmed |
| The plugin computes a true half-life | `obsidian-plugin` repository, `src/engine/temporal.ts` at `50a12c8` | `decayStrength` | confirmed on 2026-12-17, and read again on 2026-12-18: the file is unchanged since that commit |
| The plugin also counts `t` from an access that it records on the device, outside the note | `obsidian-plugin` repository, `src/engine/temporal.ts` at `50a12c8` | `freshness`, the entry `LOCAL_ACCESS_FIELD` among the times | confirmed |
| `mnemonic` multiplies the factor `0.5^(days / half_life)` by the stored strength | `mnemonic` repository, `skills/custodian/lib/decay.py` at `6bc558d` | `calculate_strength` | confirmed |
| `mnemonic` counts from `temporal.last_accessed`, else `created`; reads `currentStrength`, else `strength`; and writes back under whichever key the concept has | `mnemonic` repository, `skills/custodian/lib/decay.py` at `6bc558d` | `update_decay` | confirmed |
| A breaking change needs a major version | `CONTRIBUTING.md` | "Backward Compatibility" | confirmed |

**Summary:** The findings describe the state that the proposal would change.
None of the proposal is implemented.

**Action Required:** Accept or reject the proposal.
