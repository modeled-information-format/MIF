---
title: "Provenance: Lightweight Core + Optional W3C-PROV Layer"
description: "MIF provenance is a lightweight, always-available core (sourceType / confidence / trustLevel) plus an OPTIONAL, additive W3C-PROV-aligned layer (wasGeneratedBy / wasAttributedTo / wasDerivedFrom), so full PROV graphs are expressible but never required."
type: adr
category: schema
tags:
  - provenance
  - prov
  - trust
  - schema
  - json-ld
  - backward-compatibility
status: accepted
created: 2026-06-26
updated: 2026-12-27
author: MIF Maintainers
project: MIF
technologies:
  - json-schema
  - json-ld
  - w3c-prov
audience:
  - developers
  - architects
related:
  - ADR-009-okf-compliance-superset.md
  - ADR-011-markdown-canonical-derived-jsonld.md
  - ADR-002-dual-format-design.md
  - ADR-021-container-profile.md
  - ADR-025-conformance-level-of-every-field.md
---

# ADR-013: Provenance: Lightweight Core + Optional W3C-PROV Layer

## Status

Accepted (amended 2026-12: two more optional PROV fields, and what the statements are about; see Amendment section)

## Context

### Background and Problem Statement

The MIF schema's `$defs.Provenance` has always been lightweight: `sourceType`,
`confidence`, `trustLevel`, with `additionalProperties: true`. The specification,
the README badge, and the OKF-comparison tables nevertheless claimed "MIF uses
W3C PROV vocabulary for provenance tracking" and presented a "W3C PROV" feature
badge. That claim was not backed by the schema — no PROV entity/activity/agent
fields existed, and the `§12.3` example mixed undefined snake_case keys
(`source_ref`, `derived_from`, `attribution`) that only survived because the
object is open.

Two things were therefore true at once: the schema under-described what real
PROV-style lineage a unit could carry, and the prose over-claimed full PROV
conformance. This decision records the resolution: deepen the schema toward
W3C PROV in an additive, backward-compatible way, and make the documentation
honest about what is required versus optional.

### Current Limitations

- The schema offered no first-class place to express a PROV
  entity/activity/agent triple or the `wasGeneratedBy` / `wasAttributedTo` /
  `wasDerivedFrom` relations, so producers either dropped lineage or smuggled it
  through `additionalProperties`.
- The docs asserted blanket "W3C PROV" support, which is unverifiable and
  misleading for a profile where provenance is entirely OPTIONAL.
- The `§12.3` example did not validate against (or even align with) the actual
  field names, so it could not be used as a copy-paste template.

## Decision Drivers

### Primary Decision Drivers

1. **Honesty**: Documentation must describe what the schema actually enforces —
   a lightweight core plus an OPTIONAL PROV-aligned layer — not full PROV
   conformance.
2. **Backward compatibility**: Existing units (which carry only the lightweight
   core, or no provenance at all) must remain valid unchanged.
3. **Expressiveness**: A unit that needs real lineage must be able to carry a
   W3C-PROV entity/activity/agent graph that projects to the `prov:` vocabulary.

### Secondary Decision Drivers

1. **Converter neutrality**: The new fields must nest under `provenance` so the
   markdown ↔ JSON-LD converter (which passes `provenance` through verbatim)
   needs no change.
2. **Clean frontmatter**: PROV keys should be plain camelCase (no `prov:`
   prefix) so YAML frontmatter stays readable; the JSON-LD context carries the
   `prov:` mapping.

## Considered Options

### Option 1: Leave the schema lightweight; soften the docs only

**Description**: Keep `$defs.Provenance` as-is and only rewrite the prose/badge
to stop claiming W3C PROV.

**Advantages**:
- Smallest change.

**Disadvantages**:
- Producers still have no first-class PROV fields; lineage stays informal and
  un-schema'd. The under-description problem is unsolved.

**Risk Assessment**:
- **Technical Risk**: Low, but the goal of deepening provenance is not met.

### Option 2: Add OPTIONAL PROV-aligned fields nested under `provenance`, keep the core, soften the docs (chosen)

**Description**: Extend `$defs.Provenance` in place with OPTIONAL
`wasGeneratedBy` / `wasAttributedTo` / `wasDerivedFrom` and
`sourceRef` / `agent` / `agentVersion`; keep `additionalProperties: true`; add
JSON-LD context terms mapping the plain keys to `prov:`; and rewrite the
spec/README to describe a lightweight core plus an optional PROV layer. The
entity/activity/agent roles are carried by the `@type` values (`prov:Entity`,
`prov:Activity`, `prov:SoftwareAgent`) on the provenance object and its nested
nodes.

**Advantages**:
- Real, schema-described PROV lineage is now expressible.
- Fully backward compatible — every new field is OPTIONAL and the object stays
  open.
- No converter change (fields nest under the passed-through `provenance` key).
- Documentation matches the schema.

**Disadvantages**:
- Slightly larger `$defs.Provenance` surface to maintain.

**Risk Assessment**:
- **Technical Risk**: Low. Additive, OPTIONAL fields; gated by the existing
  round-trip + ajv schema-validation CI.

### Option 3: Make PROV a separate top-level schema property

**Description**: Add a sibling top-level `prov` (or `lineage`) property.

**Advantages**:
- Clean separation of concerns.

**Disadvantages**:
- Requires a converter passthrough/order change and a new top-level field,
  expanding the public surface and breaking the "no converter change"
  constraint.

**Risk Assessment**:
- **Technical Risk**: Medium. Unnecessary surface and churn for no functional
  gain over nesting.

## Decision

MIF provenance is defined as two additive layers within the OPTIONAL
`provenance` object:

1. **Lightweight core** (unchanged): `sourceType`, `confidence`, `trustLevel`,
   plus OPTIONAL `sourceRef`, `agent`, `agentVersion`.
2. **Optional W3C-PROV-aligned layer**: OPTIONAL `wasGeneratedBy`,
   `wasAttributedTo`, `wasDerivedFrom`. `wasDerivedFrom` accepts a single node
   or an array of nodes. Each node is a permissive `ProvNode` — either a plain
   identifier string or an open object such as
   `{"@id": "...", "@type": "prov:Activity"}`. The entity/activity/agent roles
   are carried by the `@type` values (`prov:Entity`, `prov:Activity`,
   `prov:SoftwareAgent`) on the provenance object and its nested nodes, not by
   separate flat fields.

All new fields are OPTIONAL, `$defs.Provenance` keeps
`additionalProperties: true`, and the fields nest under `provenance` so the
converter is untouched. PROV keys are plain camelCase; the JSON-LD context
(`schema/context.jsonld`) maps `wasGeneratedBy` / `wasAttributedTo` /
`wasDerivedFrom` / `wasAssociatedWith` to the `prov:` vocabulary, while `@type`
values use the `prov:` prefix (`prov:Entity`, `prov:Activity`,
`prov:SoftwareAgent`). The `ProvNode` sub-schemas are deliberately permissive
(`additionalProperties: true`) because PROV graphs are open-ended.

Documentation is corrected to match: the spec `§12` describes the two layers,
the `§12.3` example is reconciled to the real field names, the README badge and
feature row read "PROV-aligned" / "lightweight core + optional W3C-PROV layer",
and `§13.3` lists "optional W3C-PROV-aligned provenance".

## Consequences

### Positive

1. **Expressible lineage**: Units can carry a real PROV entity/activity/agent
   graph that projects to `prov:`.
2. **Backward compatible**: All new fields OPTIONAL; existing units validate
   unchanged.
3. **Honest docs**: No more blanket "W3C PROV" claim; required vs. optional is
   explicit.
4. **No converter change**: Fields nest under the passed-through `provenance`
   key.

### Negative

1. **Larger schema surface**: `$defs.Provenance` and a new `$defs.ProvNode` to
   maintain.

### Neutral

1. **Full PROV graphs remain optional**: MIF does not require or fully validate
   a complete W3C PROV graph; it provides PROV-aligned fields and a context
   projection, leaving graph completeness to producers that need it.

## Decision Outcome

Provenance is now a lightweight core plus an additive, OPTIONAL
W3C-PROV-aligned layer. The schema describes the PROV fields, the JSON-LD
context projects them to `prov:`, and the documentation no longer over-claims
full PROV conformance. The `profiles/ai-memory/examples/level-3-full.md`
example exercises the new fields and is covered by the round-trip and
schema-validation CI gates.

## Related Decisions

- [ADR-009: OKF Compliance as a Superset](ADR-009-okf-compliance-superset.md) — provenance remains an OPTIONAL superset field over a conformant OKF bundle.
- [ADR-011: Markdown-Canonical with Derived JSON-LD](ADR-011-markdown-canonical-derived-jsonld.md) — the PROV fields ride the same lossless markdown ↔ JSON-LD projection.
- [ADR-002: Dual Format Design](ADR-002-dual-format-design.md) — the `prov:` context mapping is what makes the JSON-LD projection real linked data.

## Links

- [W3C PROV-DM: The PROV Data Model](https://www.w3.org/TR/prov-dm/) — the vocabulary the optional layer aligns to.
- [JSON-LD 1.1](https://www.w3.org/TR/json-ld11/) — the context mechanism mapping plain keys to `prov:`.

## More Information

- **Date:** 2026-06-26
- **Source:** `schema/mif.schema.json` (`$defs.Provenance`, `$defs.ProvNode`); `schema/context.jsonld`; `SPECIFICATION.md §12`; `profiles/ai-memory/examples/level-3-full.md`.
- **Related ADRs:** ADR-009, ADR-011, ADR-002

## Amendment

### 2026-12: `wasRevisionOf` and `invalidatedAtTime`

The optional PROV layer gains two fields, on the same terms as the three it
had: plain keys in frontmatter, mapped to the PROV vocabulary by the JSON-LD
context, optional inside an optional block.

- `wasRevisionOf` maps to `prov:wasRevisionOf`. Its value is a node or a list
  of nodes, as for `wasDerivedFrom`. It names the earlier version or versions
  that the concept revises.
- `invalidatedAtTime` maps to `prov:invalidatedAtTime`. Its value is a
  date-time with a zone. It says when the concept was withdrawn as a record.

**Rationale for amendment:** a concept could say what it was derived from and
not that it is a later version of another record, and it could say when its
fact stopped being true (`temporal.validUntil`) and not that the record itself
was withdrawn. Both are questions about the record, which is what this layer
is for. `supersedes` (§8.2) stays the relationship a tool follows in a bundle;
`wasRevisionOf` is the lineage beside it.

`provenance` is open to other keys, so a concept that already has either key
validated before. The schema now checks their form: a concept that holds
`invalidatedAtTime` in another form, such as a bare date, or `wasRevisionOf`
as something other than a node or a list of nodes, no longer validates. No
example in this repository had either key. Bundles outside it were not
checked.

The Container Profile's corpus-level `provenance` follows this shape
(ADR-021), so `schema/container-context.jsonld` carries the same two terms.
Its schema leaves `provenance` open and does not check their form.

Audited at `d407763ff41ddc046918320bc10a4c6df007ef24`: `schema/mif.schema.json`, `$defs.Provenance.properties`;
`schema/context.jsonld`, the terms `wasRevisionOf` and `invalidatedAtTime`;
`SPECIFICATION.md` §12.3.

### 2026-12-27: what the PROV statements are about

In the JSON-LD projection, the PROV fields are keys of the `provenance` object. That
object is a node of its own, without a name. So in RDF the statement is "this provenance
node was derived from X", and a PROV query for the concept's own identifier finds nothing.
The options above did not consider this.

SPECIFICATION.md §12.3 now says so, and that a consumer reads the statements as being
about the concept. To move them to the concept would change the linked data of every
document that has them. That is a question for a major version.

## Audit

Findings cite durable anchors (`$defs` name / property name / heading text /
list entry), not raw line numbers — line numbers in the files this ADR
touches (`schema/mif.schema.json`, `schema/context.jsonld`,
`SPECIFICATION.md`, `README.md`) shift every time an unrelated `$defs` entry
or section is added elsewhere in the file, which is exactly what happened
between the two entries below: `schema/mif.schema.json` gained the
`DocumentReference` `$defs` entry (#84, landed the day after this ADR's own #85)
and other unrelated additions, shifting `$defs.Provenance` from L375-L440 to
L466-L541 with zero change to its actual content. `grep -n` for the quoted
anchor text to find its current line.

### 2026-06-26

**Audited revision:** `6016444432fe180a7d413bd3509f5bff85aec5b5`

**Status:** Compliant

**Findings:**

| Finding | Files | Reference | Assessment |
|---------|-------|-----------|------------|
| Lightweight core (`sourceType` enum, `confidence` 0-1, `trustLevel` enum) preserved unchanged | `schema/mif.schema.json` | `$defs.Provenance` properties `sourceType`, `confidence`, `trustLevel` | compliant |
| OPTIONAL core extensions `sourceRef` / `agent` / `agentVersion` (all `type: string`, no `required`) | `schema/mif.schema.json` | `$defs.Provenance` properties `sourceRef`, `agent`, `agentVersion` | compliant |
| OPTIONAL PROV fields `wasGeneratedBy` / `wasAttributedTo` (`$ref` ProvNode) and `wasDerivedFrom` (oneOf ProvNode \| array of ProvNode) | `schema/mif.schema.json` | `$defs.Provenance` properties `wasGeneratedBy`, `wasAttributedTo`, `wasDerivedFrom` | compliant |
| `$defs.Provenance` keeps `additionalProperties: true`; `$defs.ProvNode` is permissive (string \| open object) | `schema/mif.schema.json` | `$defs.Provenance`'s `additionalProperties` field; the `$defs.ProvNode` definition | compliant |
| JSON-LD context maps `wasGeneratedBy` / `wasAttributedTo` / `wasDerivedFrom` / `wasAssociatedWith` to the `prov:` vocabulary (`prov` prefix defined `http://www.w3.org/ns/prov#`) | `schema/context.jsonld` | `@context`'s `"prov"` prefix entry; term entries `wasGeneratedBy`, `wasAttributedTo`, `wasDerivedFrom`, `wasAssociatedWith` | compliant |
| Spec §12 describes the two-layer model and removes the blanket "MIF uses W3C PROV vocabulary" claim; §12.3 example reconciled to the real camelCase fields | `SPECIFICATION.md` | headings "## 12. Provenance" and "### 12.3 Provenance Schema" | compliant |
| README badge reads "PROV-aligned"; OKF table + feature row read "lightweight core + optional W3C-PROV-aligned layer" | `README.md` | badge alt text "PROV-aligned"; OKF-comparison-table row "No provenance"; feature-table row "Provenance & Trust" | compliant |
| `level-3-full` example exercises the new PROV fields; emitted JSON-LD projection carries them and passes strict schema validation; round-trip is byte-identical | `profiles/ai-memory/examples/level-3-full.md` | the `provenance:` frontmatter block | compliant |
| Converter unchanged — PROV fields nest under the passed-through `provenance` key (`git diff` of `scripts/mif_convert.py` is empty) | `scripts/mif_convert.py` | — | compliant |
| Pre-existing snake_case provenance/temporal prose in the §18.3 quick-reference example and Appendix A (`source_type`, `trust_level`, `valid_from`, …) is a repo-wide doc convention gap predating this decision; not provenance-specific and out of this ADR's scope | `SPECIFICATION.md` | heading "### 5.2 Frontmatter Schema" (`provenance:` example block: `source_type`/`source_ref`/`trust_level`); heading "### 18.3 Provenance Trust" (`provenance.trust_level`); heading "## Appendix A: YAML Frontmatter Quick Reference" (`temporal:`/`embedding:` blocks: `valid_from`/`access_count`/`last_accessed`/`model_version`/`source_text`) | partial |

**Summary:** The lightweight core is preserved, the OPTIONAL PROV-aligned fields
and `ProvNode` are well-formed and additive, the JSON-LD context projects the
plain keys to `prov:`, and the documentation no longer over-claims full PROV
conformance. The round-trip, OKF-conformance, ajv compile, and strict
projection-validation gates pass over all 13 bundles, with `level-3-full`
exercising every new field. The one `partial` finding is pre-existing
snake_case example prose that spans temporal as well as provenance and predates
this ADR.

**Action Required:** None for this decision. A separate cleanup could reconcile
the remaining snake_case example prose (§18.3, Appendix A) to the schema's
canonical camelCase.

### 2026-07-11

**Audited revision:** `4876ac6fe675f797509e7fedf6736253b8d95dea`

**Status:** Compliant — improvement since the 2026-06-26 entry (see note on the last row)

**Findings:**

| Finding | Files | Reference | Assessment |
|---------|-------|-----------|------------|
| Lightweight core (`sourceType` enum, `confidence` 0-1, `trustLevel` enum) preserved unchanged | `schema/mif.schema.json` | `$defs.Provenance` properties `sourceType`, `confidence`, `trustLevel` | compliant |
| OPTIONAL core extensions `sourceRef` / `agent` / `agentVersion` (all `type: string`, no `required`) | `schema/mif.schema.json` | `$defs.Provenance` properties `sourceRef`, `agent`, `agentVersion` | compliant |
| OPTIONAL PROV fields `wasGeneratedBy` / `wasAttributedTo` (`$ref` ProvNode) and `wasDerivedFrom` (oneOf ProvNode \| array of ProvNode) | `schema/mif.schema.json` | `$defs.Provenance` properties `wasGeneratedBy`, `wasAttributedTo`, `wasDerivedFrom` | compliant |
| `$defs.Provenance` keeps `additionalProperties: true`; `$defs.ProvNode` is permissive (string \| open object) | `schema/mif.schema.json` | `$defs.Provenance`'s `additionalProperties` field; the `$defs.ProvNode` definition | compliant |
| JSON-LD context maps `wasGeneratedBy` / `wasAttributedTo` / `wasDerivedFrom` / `wasAssociatedWith` to the `prov:` vocabulary (`prov` prefix defined `http://www.w3.org/ns/prov#`) | `schema/context.jsonld` | `@context`'s `"prov"` prefix entry; term entries `wasGeneratedBy`, `wasAttributedTo`, `wasDerivedFrom`, `wasAssociatedWith` | compliant |
| Spec §12 describes the two-layer model and removes the blanket "MIF uses W3C PROV vocabulary" claim; §12.3 example reconciled to the real camelCase fields | `SPECIFICATION.md` | headings "## 12. Provenance" and "### 12.3 Provenance Schema" | compliant |
| README badge reads "PROV-aligned"; OKF table + feature row read "lightweight core + optional W3C-PROV-aligned layer" | `README.md` | badge alt text "PROV-aligned"; OKF-comparison-table row "No provenance"; feature-table row "Provenance & Trust" | compliant |
| `level-3-full` example exercises the new PROV fields; emitted JSON-LD projection carries them; markdown→JSON-LD→markdown round-trip is lossless | `profiles/ai-memory/examples/level-3-full.md` | the `provenance:` frontmatter block | compliant |
| Converter unchanged — PROV fields nest under the passed-through `provenance` key (`FRONTMATTER_ORDER` still lists `provenance` as a plain passthrough entry, no special-case logic added since) | `scripts/mif_convert.py` | `FRONTMATTER_ORDER` list, `"provenance"` entry | compliant |
| Pre-existing snake_case provenance/temporal prose in §5.2, §18.3, and Appendix A | `SPECIFICATION.md` | heading "### 5.2 Frontmatter Schema"; heading "### 18.3 Provenance Trust"; heading "## Appendix A: YAML Frontmatter Quick Reference" | **compliant — resolved** (see note) |

**Note on the resolved row:** The 2026-06-26 `partial` finding is no longer
accurate. All three locations now use camelCase throughout — `### 5.2
Frontmatter Schema`'s `provenance:` block reads `sourceType`/`sourceRef`/
`trustLevel`; `### 18.3 Provenance Trust` reads `provenance.trustLevel`; and
`## Appendix A`'s `temporal:`/`embedding:` blocks read `validFrom`/
`accessCount`/`lastAccessed`/`modelVersion`/`sourceText`. A repo-wide search
for `source_type|trust_level|valid_from|source_ref|derived_from` across
`SPECIFICATION.md` returns zero matches. This was fixed by PR #153
("docs(spec): align reference docs + profile spec with the canonical
schema," epic #103) — a separate, later documentation-alignment effort, not
part of this ADR's own scope or PR. Re-graded from `partial` to `compliant`
here because it is genuinely true today, not because this ADR did the work.

**On the W3C-PROV layer's provenance:** commit `6016444` (PR #85, "feat:
optional W3C-PROV provenance layer + honest framing") is this ADR's own
implementing commit — it both wrote `$defs.Provenance`'s PROV fields and
added this ADR's Audit section in the same squash-merge. It is not a later,
independent addition. `DocumentReference` (#84) and the temporal-consistency
work (#79) are separate, unrelated `$defs` additions — verified via `git
diff` across every schema-touching commit since #85: none touched
`$defs.Provenance`/`$defs.ProvNode`. The PROV layer is byte-identical from
#85 through the current pinned revision; only unrelated `$defs` added around
it shifted line numbers.

**Summary:** Every finding from the 2026-06-26 audit still holds at the
current revision. `schema/mif.schema.json` grew substantially in the
interim (`DocumentReference` #84, the day after this ADR's own #85;
temporal-consistency/scalar-property work #79, before this ADR) but none of
it touched `$defs.Provenance`/`$defs.ProvNode` — confirmed via `git diff`
across every intervening commit, not inferred. The one functional change
since the last audit is positive: the pre-existing snake_case example prose
this ADR explicitly scoped itself out of fixing has since been fixed
anyway, by an unrelated PR (#153). Related ADRs (ADR-009, ADR-011, ADR-002)
checked: all still `Accepted`, none superseded or amended.

**Action Required:** None.
