---
title: "Base-Type Namespaces Are Written Without the Underscore"
description: "A namespace names its base type as `semantic`, `episodic` or `procedural`, as the folders of a bundle do. The form with an underscore, such as `_semantic/decisions`, is still read and means the same, and no check reports it. The visibility prefixes keep their underscore."
type: adr
category: architecture
tags:
  - namespace
  - convention
status: accepted
created: 2026-12-31
updated: 2026-12-31
author: MIF Maintainers
project: MIF
technologies:
  - markdown
  - yaml
audience:
  - developers
  - architects
related:
  - ADR-001-cognitive-triad-taxonomy.md
  - ADR-005-underscore-namespace-prefix.md
  - ADR-030-definitions-of-one-name-in-an-extends-chain.md
---

# ADR-038: Base-Type Namespaces Are Written Without the Underscore

## Status

Accepted. Supersedes [ADR-005](ADR-005-underscore-namespace-prefix.md).

## Context

### Background and Problem Statement

ADR-005 chose an underscore before the three base types in a namespace: `_semantic/decisions`.
The folders of a bundle never had one: `semantic/`, `episodic/` and `procedural/`
(SPECIFICATION.md §3.3). So a folder `semantic/` and a namespace `_semantic/` stood side by
side in one bundle.

ADR-030 then made both forms mean the same, because most published ontologies wrote the roots
without the underscore. It kept the form with the underscore as the one to write. A reader of
the specification therefore wrote a form that most ontologies did not use and that the folders
did not have.

### Current Limitations

1. **Two names for one thing.** The folder and the namespace of one concept differ by one character.
2. **The recommended form is the less common one.** Concepts follow the specification, and ontologies do not.
3. **The underscore has two meanings.** It marks a base type, and it marks a visibility prefix such as `_public`.

## Decision Drivers

### Primary Decision Drivers

1. **One spelling.** The namespace of a concept names its base type as its folder does.
2. **Every concept and ontology that is valid today stays valid.**

### Secondary Decision Drivers

1. **No new reports.** A document that somebody published in the older form gets no warning for it.

## Considered Options

### Option 1: Write the roots without the underscore, and go on reading both forms (chosen)

**Description**: The form to write is `semantic`, `episodic` and `procedural`. A tool reads
`_semantic` as `semantic`, and so on, and reports nothing about the form.

**Advantages**:

- The namespace and the folder have the same name.
- The underscore marks only the visibility prefixes and other reserved names.
- Nothing that exists becomes invalid.

**Disadvantages**:

- Both forms stay in use for as long as older documents exist.
- The three words stay reserved as the first segment, so no organization can have one of them as its name.

**Risk Assessment**:

- **Technical Risk**: Low. Tools compare both forms as equal since ADR-030.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Low: only the form that tools write changes.

### Option 2: Keep the underscore as the form to write

**Description**: ADR-005 and ADR-030 stay as they are.

**Advantages**:

- No document or example changes.

**Disadvantages**:

- The limitations above stay.

**Disqualifying Factor**: The owner decided on 2026-12-30 that a namespace never begins its base type with an underscore.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Medium: concepts and ontologies go on using different forms.

### Option 3: Write the roots without the underscore, and warn of the older form

**Description**: As option 1, and a check reports each namespace with the underscore as a warning.

**Advantages**:

- Authors learn that the form changed.

**Disadvantages**:

- Every published concept and every released ontology in the older form gets a warning.
- A released ontology cannot be changed, so its warning could never be removed.

**Disqualifying Factor**: The owner decided on 2026-12-31 that the older form is only read.

**Risk Assessment**:

- **Technical Risk**: Low.
- **Schedule Risk**: Low.
- **Ecosystem Risk**: Medium: warnings that nobody can act on.

### Option 4: Take the underscore from the visibility prefixes too

**Description**: `_public`, `_shared`, `_local` and `_system` become `public`, `shared`, `local` and `system`.

**Advantages**:

- No name begins with an underscore.

**Disadvantages**:

- These words are common names of organizations and projects, and all of them would be reserved.
- The scope rules of tools match on these prefixes, so a rule could apply to other documents than before.

**Disqualifying Factor**: The owner decided on 2026-12-31 that the visibility prefixes keep their underscore.

**Risk Assessment**:

- **Technical Risk**: Medium.
- **Schedule Risk**: Medium.
- **Ecosystem Risk**: High: a wrong match can show a document to more people than was meant.

## Decision

A namespace names its base type without an underscore.

- **The form to write** is `semantic`, `episodic` or `procedural` as the first segment:
  `semantic/decisions`, `episodic/sessions`, `procedural/runbooks`. Writers SHOULD use it, in a
  concept and in an ontology.
- **The older form is still read.** `_semantic`, `_episodic` and `_procedural` as the first
  segment mean the same as the form without the underscore. A tool that compares two namespaces
  MUST treat the two forms as equal, as ADR-030 decided.
- **No check reports the older form.** It is neither an error nor a warning, also in strict mode.
- **A tool names a namespace in the form without the underscore**, for example in the place of a
  problem: `namespaces.semantic/harbors.type_hint`. This also holds where the ontology writes
  the underscore.
- **The visibility prefixes keep their underscore:** `_public`, `_shared`, `_local` and
  `_system`. They are reserved names and no base types. `_public` and `public` are two names.
- **Nothing changes below the root.** `land` and `_land` are two names.
- **The three words stay reserved** as the first segment. An organization cannot have one of
  them as its name.

## Consequences

### Positive

1. The folder and the namespace of a concept name the base type in the same way.
2. Concepts and ontologies are written in one form.
3. The underscore has one meaning as the first character of a namespace: a reserved name that is no base type.

### Negative

1. Both forms exist for as long as older documents do, and every tool has to go on reading both.
2. A tool that shows the namespace of a problem shows another spelling than before. A program that reads such a place has to accept the new one.
3. The examples of the older decision records show the older form.

### Neutral

1. No schema changes. `namespace` took both forms before.
2. A released ontology keeps the form that it was released with.

## Decision Outcome

Met when the specification recommends the form without the underscore, and when no example
uses the other one, apart from those that show that it is still read. The cases `underscore-*`
of `test/ontology-check/` show both forms, in a concept and in an ontology.

## Related Decisions

- [ADR-001: Cognitive Triad Taxonomy](ADR-001-cognitive-triad-taxonomy.md): the three base types.
- [ADR-005: Underscore Namespace Prefix Convention](ADR-005-underscore-namespace-prefix.md): superseded by this record.
- [ADR-030: Which Definition Holds When a Chain Defines a Name Again](ADR-030-definitions-of-one-name-in-an-extends-chain.md): made both forms equal. Amended by this record, for the form to write.

## Links

- [SPECIFICATION.md §10.2](../../SPECIFICATION.md#102-reserved-namespace-prefixes)
- [Issue 444](https://github.com/modeled-information-format/MIF/issues/444)

## More Information

- **Date:** 2026-12-31
- **Source:** The owner decided on 2026-12-30 that a namespace never begins its base type with
  an underscore. On 2026-12-31 the owner decided that the older form is only read, and that
  the visibility prefixes keep their underscore.

## Audit

### 2026-12-31

The findings describe the state before this decision.

**Audited revision:** `428a1ac21087eb5055cc382df447466389c59271`

**Status:** Pending

**Findings:**

| Finding | Files | Reference | Assessment |
|---------|-------|-----------|------------|
| The specification recommends the form with the underscore | `SPECIFICATION.md` | §10.2, "Writers SHOULD use the form with the underscore" | confirmed; changed by this record |
| The folders of a bundle have no underscore | `SPECIFICATION.md` | §3.3, `semantic/rate-limit-policy.md` | confirmed |
| The check names a namespace with the underscore | `scripts/_ontology_check.py` | `with_underscore` | confirmed; changed by this record |
