---
title: "An Ontology Holds the Ordinary Words for a Relationship"
description: "A relationship in an ontology can have `phrases`: the words that people use for it, in each direction and in one language. A search tool can then see which relationship a question means. In a chain, the block counts as one field."
type: adr
category: architecture
tags:
  - ontology
  - relationships
  - search
status: accepted
created: 2026-12-30
updated: 2026-12-30
author: MIF Maintainers
project: MIF
related:
  - ADR-030-definitions-of-one-name-in-an-extends-chain.md
  - ADR-032-declared-metadata-of-a-relationship.md
---

# ADR-037: An Ontology Holds the Ordinary Words for a Relationship

## Status

Accepted

## Context

### Background and Problem Statement

A person asks "What is looked after by Ada?". The ontology calls that relationship `tends`. A search
tool that compares the question with the name finds no match. It cannot tell which relationship the
question means, or in which direction. So it also cannot say that there is no answer.

## Decision Drivers

### Primary Decision Drivers

1. WHEN a question states a relationship in ordinary words, a tool SHALL be able to find the relationship and its direction from the ontology.
2. **Every ontology and concept that is valid today stays valid.**

### Secondary Decision Drivers

1. **One rule for a chain.** ADR-030 already says how each field of a relationship is inherited.

## Considered Options

### Option 1: One field with two lists (chosen)

**Description**: `phrases` has the lists `forward` and `backward`. In a chain it is one field.

**Advantages**:

- The words stand beside the relationship that they describe.
- The direction is stated.
- It follows the rule for `metadata`.

**Disadvantages**:

- A child that adds a phrase has to repeat the inherited ones.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low: the field is optional.

### Option 2: Combine the phrases of a chain

**Description**: A child adds its phrases to the inherited ones, and two unrelated ontologies that differ are combined.

**Advantages**:

- A tool knows more words.

**Disadvantages**:

- A child cannot remove a phrase.
- It is an exception to the rule for the other fields.

**Disqualifying Factor**: ADR-030 resolves each field of a relationship as a whole.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low.

### Option 3: A list for each language

**Description**: `phrases` has one block for each language.

**Advantages**:

- One ontology serves questions in several languages.

**Disadvantages**:

- Every ontology has to name a language, also with only one.

**Disqualifying Factor**: No ontology needs a second language today.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low.

### Option 4: Keep the words in each search tool

**Description**: The ontology does not change, and each tool has its own list.

**Advantages**:

- No change of the schema.

**Disadvantages**:

- Each tool needs a list for each ontology.
- The author of the ontology knows the words, and has no place for them.

**Disqualifying Factor**: Two tools would understand the same question differently.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Medium: the lists drift apart.

## Decision

A relationship in an ontology can have `phrases`, with `forward`, `backward`, or both.

- `forward` reads from the concept with the relationship to its target, and `backward` the other way.
- Each list has at least one phrase, and a phrase has at least one word. All are in one language.
- In a chain the block is one field (ADR-030): the nearest ontology that states it holds, as a whole.
  Two unrelated ontologies that state different phrases are in conflict, and neither is used. The
  order in a list has no meaning, and neither has upper or lower case or the number
  of spaces. As for every other field, the conflict is an error of the ontology that extends both. The concepts stay valid.
- A symmetric relationship has only `forward`. A tool reports `backward` and does not use it. The
  schema does not refuse it, because a chain can make a relationship symmetric later.
- A phrase of small words only, such as "does", is reported and not used. SPECIFICATION.md §10.8.8
  lists these words, so that all tools give the same result.
- Both reports have the code `unusable-phrase`. It is a warning, also in strict mode, because the
  field changes nothing about which concepts are valid.
- Two relationships can share a phrase, and one relationship can have a phrase in both directions.
- The JSON-LD of the ontology carries the block as one JSON value, `mif:phrases`.

## Consequences

### Positive

1. A tool can find the relationship and the direction that a question states.
2. A tool can say that a question has no answer, because it knows what was asked.

### Negative

1. A child that adds a phrase repeats the inherited ones.
2. Words that nobody listed are still not understood.
3. The list of small words is English. An ontology in another language gets no report about its own.
4. A second language needs another form of the field later.
5. An ontology that already has `phrases` in a relationship, in another form, becomes invalid. No published ontology has it.

### Neutral

1. A tool that does not know the field ignores it.

## Decision Outcome

Met when the cases `phrases-*` and the files in `invalid/` of `test/ontology-check/` pass.

## Related Decisions

- [ADR-030: Which Definition Holds When a Chain Defines a Name Again](ADR-030-definitions-of-one-name-in-an-extends-chain.md): the rule for a field of a relationship in a chain.
- [ADR-032: An Ontology Declares the Metadata That a Relationship Takes](ADR-032-declared-metadata-of-a-relationship.md): the field that this one follows.

## Links

- [SPECIFICATION.md §10.8.8](../../SPECIFICATION.md#1088-relationships)

## More Information

- **Date:** 2026-12-30
- **Source:** The owner approved the design on 2026-12-30.

## Audit

### 2026-12-30

The finding describes the state before this decision.

**Audited revision:** `2d9d07a10dca38b19b4e4881137554ee06813dfc`

**Status:** Pending

**Findings:**

| Finding | Files | Reference | Assessment |
|---------|-------|-----------|------------|
| A relationship in an ontology has no place for ordinary words | `schema/ontology/ontology.schema.json` | `$defs.relationship.properties` | confirmed |

**Summary:** The decision is implemented on the branch that adds this record.

**Action Required:** None.
