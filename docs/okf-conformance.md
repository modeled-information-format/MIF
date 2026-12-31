<!-- diataxis_type: reference -->

# OKF Conformance (pinned)

**Conforms to OKF v0.1 as restated here in 2026-06.**

This document is **normative within MIF**. It restates the conformance criteria of
Google's Open Knowledge Format (OKF) v0.1 in MIF's words. MIF conforms to *this
pinned text*, not to whatever OKF publishes next. Updates to OKF are reviewed
deliberately and adopted only by an explicit MIF revision (see
[SPECIFICATION.md, Invariant 5](../SPECIFICATION.md#invariants) — "No floating
dependency on OKF").

> **Provenance note.** The criteria below are reconstructed from the OKF v0.1
> interoperability surface (a directory of markdown files with YAML frontmatter,
> a single required `type` field, a concept graph built from standard markdown
> links, and the reserved filenames `index.md` and `log.md`). They are stated in MIF's
> words and frozen here.
> A future MIF revision MAY replace this section verbatim with upstream text;
> until then, **this pinned text is authoritative for MIF conformance.**

> **Compared with the original on 2026-12-27.** OKF 0.1 has three conformance criteria
> ([`SPEC.md` of 2026-06-12, §9](https://github.com/GoogleCloudPlatform/knowledge-catalog/blob/ee67a5ca2704/okf/SPEC.md#9-conformance)).
> The text below covers the first two. It does not cover the third: where `index.md` and
> `log.md` are present, they follow the structure of OKF §6 and §7. For example, an
> `index.md` has no frontmatter, except `okf_version` at the root of the bundle, and the date
> headings of a `log.md` have the form `YYYY-MM-DD`. `okf_validate.py` does not check
> this, so a bundle that passes can still fail OKF's own criteria on that point.

---

## 1. Pinned OKF v0.1 criteria

A bundle conforms to OKF v0.1 when:

1. **Bundle shape.** The bundle is a directory tree of `.md` files. Each `.md`
   file (except reserved filenames) is a *concept*.
2. **Required frontmatter field.** Every concept file begins with YAML
   frontmatter containing at least a `type` field. All other fields are optional
   and pass through untouched. (This is about OKF files. The MIF JSON-LD projection
   carries MIF fields only, and a tool warns about any other top-level key:
   SPECIFICATION.md §15.)
3. **Reserved filenames.** `index.md` (progressive disclosure) and `log.md`
   (chronological bundle history) are reserved at every directory level and MUST
   NOT be used as concept documents.
4. **Concept identity.** A concept's OKF identity is its bundle-relative path
   minus the `.md` extension.
5. **Concept graph.** Relationships between concepts are expressed as standard
   bundle-relative markdown links, `[text](/path/to/target.md)`, so a generic
   OKF consumer sees every edge.
6. **Broken links are tolerated.** A link whose target does not resolve is a
   warning, never a conformance failure. Missing `index.md` is likewise allowed.

OKF **deliberately refuses to define a content model**: typed relationships,
contradiction/merge semantics, trust tiers, provenance, and stale-vs-live
handling are left as open design space. MIF fills that envelope (see
SPECIFICATION.md §4 to §12).

---

## 2. MIF → OKF mapping

| MIF construct | OKF construct |
| --- | --- |
| Concept file (`.md`) | OKF concept |
| Bundle-relative path minus `.md` | OKF concept ID |
| Frontmatter `type` (`semantic` / `episodic` / `procedural`) | OKF required `type` |
| `id` (UUID) | MIF-only stable identity; invisible to OKF |
| Frontmatter `relationships[]` (typed) | MIF overlay on OKF edges |
| Body `## Relationships` markdown links | OKF concept-graph edges |
| `index.md` / `log.md` | OKF reserved filenames (verbatim) |
| JSON-LD projection (`*.jsonld`, never `*.md`) | derived; outside the OKF `*.md` glob |

A MIF bundle is a **superset** of a conformant OKF bundle: every MIF concept is
a valid OKF concept, and every typed MIF relationship also appears as a plain
OKF-legible markdown link.

---

## 3. The conformance test

The validator `scripts/okf_validate.py` enforces, for every concept in every
bundle:

1. **Type present.** The concept has YAML frontmatter containing `type`.
2. **Reserved filenames are skipped.** A file named `index.md` or `log.md` is never read
   as a concept, and the validator reports nothing about it.
3. **Relationship synchronization.** Every frontmatter `relationships` entry has
   a corresponding body markdown link in a `## Relationships` section, and every
   such body link maps back to a frontmatter entry (SPECIFICATION.md §5.3).
4. **Broken links tolerated.** Unresolvable bundle-relative `.md` links are
   reported as warnings, not failures.
5. **Lossless projection.** The `markdown → json-ld → markdown` round trip is
   lossless for all conformance-level data (`scripts/mif_convert.py roundtrip`).
6. **Temporal consistency (warning by default).** A `derived-from` /
   `supersedes` / `cites` edge's target must not be `created` after the concept
   that derives from it; `--strict-temporal` promotes this to a hard error.
7. **Custom relationship type registry (opt-in).** Once a bundle has a
   `.mif/config.yaml` declaring `relationship_types` (SPECIFICATION.md §8.1/8.3),
   every namespaced (custom) relationship type used in that bundle must be
   declared there, as a type or as the `inverse` of one. Bundles without `.mif/config.yaml`, and bundles whose file
   has no `relationship_types` key, keep the fully-lenient
   behavior of (5)/(6) unchanged; bare/core types (no `namespace:` prefix) are
   never gated by this check.
8. **Declared property value constraints (opt-in).** A declared custom type's
   relationship metadata values are checked against that type's declared
   `properties[]` (`type`/`enum`/`range`), when present in the metadata — e.g.
   a property declared `range: [0.0, 1.0]` rejects a metadata value of `5.0`.
   An `enum` or `range` that does not fit the property's type gives a warning.
   No check looks for the matching edge of an `inverse` or `symmetric` type (they
   describe a cross-relationship graph shape, not a single relationship's own values).
   A declaration that states what does not hold gives a warning: another `symmetric` or
   `inverse` for a core type, or another `inverse` for a symmetric type (SPECIFICATION.md §8.2).
9. **Links to another bundle (warnings, with `--resolve-links`).** A bundle's
   `.mif/config.yaml` may declare `linked_bundles` (SPECIFICATION.md §5.3.1);
   a name declared twice there is an error. With `--resolve-links`, every
   `urn:mif:<uuid>` relationship target is resolved by concept `id` against
   the bundle, then against each linked bundle in the order declared. A target
   that resolves nowhere or is not a concept identifier, a linked bundle that
   cannot be read, and a UUID that more than one linked bundle holds are
   reported as warnings. Only declared locations that are folders on the
   machine are read, and never one that is the bundle itself or a folder that
   holds it. A location that cannot be examined or listed is reported in the
   same way.
10. **One `id`, one concept (warning).** Two concepts of a bundle with the same
    `id` are reported, because a link to that `id` leads to only one of them.
11. **The ontology of a concept (with `--ontologies <folder>`).** Every concept that names
    an ontology is checked against it: version, namespace, entity type, attributes, and
    relationships. The folder holds the `*.ontology.yaml` files of that ontology and of all
    that it extends. [Section 4](#4-the-check-against-an-ontology) has the details.
12. **The time in which a relationship holds.** `validFrom` and `validUntil` in its `metadata`
    are date-times with a zone, or null (SPECIFICATION.md §8.5). If `validUntil` is not later
    than `validFrom`, the relationship holds at no time, which gives a warning. A declared
    property with one of these names is reported too, because no tool reads the time from it.

Run it with:

```bash
python scripts/okf_validate.py            # examples/ + profiles/*/examples/
python scripts/okf_validate.py <bundle>   # a specific bundle
python scripts/okf_validate.py <bundle> --resolve-links   # also resolve urn:mif: targets
python scripts/okf_validate.py <bundle> --ontologies <folder>   # also check each concept against its ontology
python scripts/mif_convert.py roundtrip <bundle> [<bundle> ...]
```

Exit code `0` means every concept conforms.

## 4. The check against an ontology

With `--ontologies <folder>`, each problem of a concept, or of the definitions that it
uses, ends with a code in brackets, such as `[wrong-value]`. An error about an ontology
file has no code, and neither has a warning about something that was not checked. [`codes.yaml`](../test/ontology-check/codes.yaml) explains each code, and
SPECIFICATION.md §4.3 has the rules. A problem that another check in section 3 already
reports appears once, without a code: a broken path (4), an undeclared type with a
prefix (7), a `urn:mif:` target with `--resolve-links` (9), and a bundle without concepts.

**How serious a problem is:**

- Most problems are errors. So is an ontology file that cannot be used.
- An undeclared namespace or attribute is a warning, and an error with
  `--strict-ontologies`.
- A relationship target that cannot be found is always a warning. Targets are looked for
  in the bundle and its linked bundles, by `id` or by path, also without `--resolve-links`.
  A file outside of these folders counts as missing. An entity (`urn:mif:entity:…`) is looked
  for only in the bundle itself: in `.mif/entities/`, and in the concepts that describe it.
- An entity that several of these files claim is always a warning.
- A conflict between definitions, or a missing parent, is reported only for an ontology
  that a concept names, and for those that it extends.

**What gives a warning, because it is not checked:**

- a value that cannot be compared with its definition, for example because the definition
  has a pattern that only JavaScript has, or a `$ref` that leads nowhere. Nothing is
  fetched. A fault found before that point is still an error, so the result can depend on
  the order of the rules in the definition;
- a keyword in the `schema` of an entity type that limits it, other than `properties` and
  `required`;
- a trait that no ontology of the chain defines;
- an `ontology` without a usable `id`, and a bundle where no concept names an ontology;
- an `entity` that is not a mapping, or that has attributes and no `entity_type`;
- a `.yaml` or `.yml` file in `.mif/entities/` without an `id` and a `type` that are text.

The warnings about traits and keywords are for every ontology in the folder.

**What is not checked, without a warning:**

- a concept that names no ontology;
- whether something is defined or declared, while an ontology of the chain is missing. The
  missing ontology is an error;
- `from` and `to`, for an end of a relationship whose concept has no entity type, for an
  entity that several records or concepts claim, or where only a missing ontology can say what the entity type is a subtype of;
- a `format` that the installed Python packages do not know, so the result can differ
  between computers;
- the rules for `subtype_of` (SPECIFICATION.md §7.3.1), which
  `scripts/validate-ontologies.py` checks.
