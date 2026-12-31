# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- **A namespace names its base type without an underscore** (§10.2, ADR-038, which supersedes
  ADR-005): `semantic/decisions`, not `_semantic/decisions`. The names follow the folders of a
  bundle. Writers SHOULD use this form, in a concept and in an ontology. The form with the
  underscore is still read and means the same. Every concept and ontology that is valid
  today stays valid, and no check reports the older form, also in strict mode.
- **The visibility prefixes keep their underscore:** `_public`, `_shared`, `_local` and `_system`.
- **The reference check names a namespace without the underscore.** The place of a
  `namespace-conflict` reads `namespaces.semantic/harbors.type_hint`, also where the ontology
  writes `_semantic`. A program that reads such a place has to accept the new spelling.
- **The shared cases under `test/ontology-check/` write the form without the underscore.** The
  case `namespace-conflict` expects the new spelling of its place. Five cases keep the older
  form on purpose, to show that it is still read: `underscore-below-root`,
  `underscore-in-ontology`, `underscore-in-record`, `underscore-other-prefix` and
  `underscore-other-roots`. A tool that copied the cases takes them over again.
- **[Docs]**: the specification, the guides, the examples, the AI Memory profile and the
  `ontology-manager` skill show the form without the underscore.
- **[AI Memory profile]**: its ontology declares `semantic`, `episodic` and `procedural`, and
  suggests namespaces in that form. A concept that names it with `_semantic/...` stays valid.

## [1.9.0] - 2026-12-30

### Changed

- **[Docs]**: ADR-031, ADR-032, ADR-033, ADR-035 and ADR-036 are accepted. What they describe has
  been in MIF since 1.7.0, and does not change.
- **A declaration in `.mif/config.yaml` without a `namespace` can name a type of an ontology**
  (§8.1.1, ADR-023). `RealizedBy` names `realized-by`, and its `symmetric` comes before that of
  the ontology. Until now such a declaration only documented a core type. A check with
  `--ontologies` can therefore judge the ends of such a relationship in another way.
- **An ontology or a bundle cannot change `symmetric` for a core type** (§8.2). An ontology that
  states `symmetric: true` for `uses`, for example, gets a warning, and `uses` still runs one way.
- **An ontology that already has `inverse` or `weight` in a relationship, in another form, is no
  longer valid**, such as with a weight above 1. No published ontology has either key.
- **An ontology that already has `strategies` or `description` in `discovery`, in another form, is no
  longer valid.** Of the published ontologies, only `mif-docs` has them, and it stays valid.
- **The schema checks `validFrom` and `validUntil` in the `metadata` of a relationship** (§8.5). Each has to be a
  date-time with a zone, or null. A concept that has another form there, such as the bare date
  `2026-01-01`, is no longer valid: write `2026-01-01T00:00:00Z`. Until now `metadata` took any value.
- **The end of a concept's validity is not part of it** (§9.1). `validUntil` did not say so.
- **[AI Memory profile]**: a `valid_to` date of MemPalace becomes 00:00:00Z of the next day in
  `validUntil`, no longer 23:59:59Z, because the end is not part of the time.
- **`okf_validate.py` no longer reads an underscore in a relationship type as a hyphen.** The
  schema never allowed `part_of` in a concept, and the tool now reports it.

### Added

- **An ontology can name the inverse of a relationship and give it a weight**, with the new
  optional fields `inverse` and `weight` (§8.2, §10.8.8, ADR-023). `.mif/config.yaml` can state a
  `weight` too. §8.2 says which statement holds. Without any, each type has the weight 1. In RDF
  they are `mif:inverseType` and `mif:defaultWeight`.
- **A relationship can say when it holds**, with `validFrom` and `validUntil` in its `metadata` (§8.5,
  ADR-027). It holds until just before `validUntil`, and independently of its two concepts. The two
  keys are always allowed, also where an ontology lists the metadata of the relationship without
  them (ADR-032). `okf_validate.py` checks their form. It warns about a relationship that ends before it begins, and about
  a custom type that declares a property of either name.
- **An ontology can name routes through its relationships**, with `discovery.strategies`, and say what
  they are for, with `discovery.description` (§10.8.4, ADR-024). A route has a start type and the
  relationship types to follow, each with a direction. An ontology inherits the routes of those
  that it extends. The JSON-LD export carries both fields, which it dropped until now, so make the
  export of such an ontology again. The validators warn about a type that nothing defines and
  about a name or a type that is there twice (`unknown-in-strategy`, `repeated-in-strategy`).
- **New warnings about relationship types**, from `validate-ontologies.py` and `okf_validate.py`: a
  name that no concept can use, another `symmetric` or `inverse` for a core type, and another
  `inverse` for a symmetric type. `validate-ontologies.py` now also reports relationship fields in
  conflict, as an error, and phrases that are not used. The shared cases have the new codes
  `unusable-name`, `fixed-core-type` and `inverse-of-symmetric`, and the key `types` with the
  fields that hold.
- **Schema versions:** the `mif` schema is 1.4.0, `ontology` is 1.4.0, and `relationship-types-config` is
  1.1.0. The other schemas are as in 1.8.0. The 1.9.0 copy is `public/schema/1.9.0/`.

## [1.8.0] - 2026-12-30

### Added

- **An ontology can hold the ordinary words for a relationship**, in the new optional field
  `phrases` with the lists `forward` and `backward` (§10.8.8, ADR-037). A search tool can use
  them to see which relationship a question means, and in which direction. A child's block
  replaces the inherited one, and two unrelated ontologies that differ are in conflict, which
  is an error of the ontology that extends both. A phrase of small words only, such as "does",
  and `backward` of a symmetric relationship are reported and not used. No concept becomes
  valid or invalid. An ontology that already has `phrases` in a relationship, in another form,
  is no longer valid.
- **The shared cases cover phrases:** nine cases in `test/ontology-check/`, the new code
  `unusable-phrase`, and the folder `invalid/` with ontologies that a tool must refuse.
- **Schema versions:** the `ontology` schema is 1.3.0 (`phrases`). The other schemas are as in
  1.7.0. The 1.8.0 copy is `public/schema/1.8.0/`.

## [1.7.0] - 2026-12-30

### Changed

- **Breaking for RDF: each ontology's relationships have an address of their own** in its
  JSON-LD export, such as `https://mif-spec.dev/ns/ontology/harbor/relationship/tends` in place
  of `https://mif-spec.dev/ns/relationship/tends` (§10.8.9, ADR-034). An inherited
  relationship keeps the address of its parent, and the nine core ones keep theirs, such as
  `mif:RelatesTo`. An ontology can state another address in the new field `base_uri`. Make the
  exports again, and change queries that name the old addresses.
- **Breaking for RDF: the linked-data files name no XML Schema types.** The contexts and the
  vocabulary give each term its address only. MIF documents and the JSON Schemas do not
  change. In RDF, dates and durations are now plain text, and a tool that converts MIF to RDF
  gives numbers a type itself. Change queries that ask for a type such as `xsd:dateTime`. Every
  valid record stays valid, so §14.2 now allows this in a minor version.
- **What an ontology inherits is now fully stated** (§10.8.6, §10.8.7, ADR-030). Every
  published ontology stays valid. For authors:
  - **A trait defined again replaces the inherited one completely.** Inherited fields that it
    does not repeat are gone, also for inherited entity types. To keep them, define a trait
    with a new name that extends the inherited one. In the published ontologies, `research`
    defines `dated`, `versioned` and `documented` again and drops `decision_date`,
    `review_date`, `changelog` and `readme_path`. `agriculture` defines `dated` again and
    drops `decision_date` and `review_date`. In `regenerative-agriculture-research`, `dated` is
    the one of `engineering-base`, without `event_date` and `observed_date`. Types in 14 ontologies have fewer fields than
    when both definitions are combined: `agriculture`, `cardiology`, `clinical-health-base`,
    `cosmology`, `fitness`, `health`, `heliophysics`, `non-ionizing-radiation`,
    `physical-science-base`, `plasma-physics`, `regenerative-agriculture`,
    `regenerative-agriculture-research`, `research` and `scientific`.
  - **A relationship defined again changes only the fields that it states.** Two ontologies
    that do not extend each other and state a field differently are in conflict.
  - **A trait field overridden on one path** wins over the unchanged field on another.
  - **A trait takes over the `requires` of every trait that it extends.** A concept needs
    those MIF fields too. No published ontology has a trait that extends another one, so
    nothing changes for them.
  - **An empty `from` or `to` sets no limit**, as when it is absent. In a chain it also
    replaces an inherited list.
  - **Namespaces are inherited.** The `description` and `type_hint` of a path come from the
    nearest ontology that states them. Two unrelated ontologies that state a different
    `type_hint` are in conflict.
  - **Discovery patterns are inherited.** An ontology's own patterns add to them, and one
    with the same text replaces the inherited one. `enabled` and `confidence_threshold` are
    not inherited: those of the ontology that a tool uses hold for all its patterns.
  - **`semantic`, `episodic` and `procedural` as the root of a namespace** mean the same with
    and without the underscore (§10.2). An organization cannot use these names as its root.
- **The specification lists the problems that a check of a concept against its ontology
  reports**, and how serious each is (§4.3). A further conflict on a
  field is not reported while the field is in conflict in an ontology named in `extends`.
- **The check of a relationship's ends covers links to entities** (`urn:mif:entity:…`, §7.4,
  §10.8.8). The entity type in the entity's record is judged like that of a concept, and an
  entity that is not found is a warning. §7.4 says how a tool finds an entity. A short
  `entity_id` beside an `entity_type` names the same entity as the full identifier. An entity
  that several files of a bundle claim is a warning, and links to it are not judged.
- **`validate-ontologies.py` and `yaml2jsonld.py` refuse an ontology that has a key twice**, and
  `validate-namespaces.py` leaves it out with a warning. YAML does not allow it, and one of the two values was lost without a
  message. The names of namespaces, such as `2024` and `no`, now stay as they are written.

### Added

- **`okf_validate.py --ontologies <folder>`** checks each concept against the ontology that it
  names: version, namespace, entity type, attributes, and relationships (§4.3).
  `--strict-ontologies` makes an undeclared namespace or attribute an error. Without the
  option, nothing changes
  ([#424](https://github.com/modeled-information-format/MIF/issues/424)).
- **Shared cases for checking records against their ontologies**, in `test/ontology-check/`:
  small bundles, each with the problems that a tool must report. They are data only, so
  that a tool in any language can use them. `okf_validate.py` passes them all
  ([#424](https://github.com/modeled-information-format/MIF/issues/424)).
- **Schema versions:** the `mif` schema is 1.3.0 (`provenance.statements`), and the `ontology`
  schema is 1.2.0 (`metadata`, `mappings` and `base_uri`). The `citation` and
  `relationship-types-config` schemas are 1.0.1: only descriptions changed. The 1.7.0 copy is
  `public/schema/1.7.0/`.
- **A concept can say how certain one statement is**, with `provenance.statements` (§12.4,
  ADR-036, proposed). Each entry names one attribute, or one relationship by type and target.
  `okf_validate.py` reports an entry that names something the concept does not have. A concept
  that already has a key `statements` under `provenance`, in another form, is no longer valid.
- **The attributes and relationships of an ontology reach RDF** (§14.3, ADR-035, proposed).
  `yaml2jsonld.py --context` makes a JSON-LD context from an ontology and all that it extends.
  With `--ontologies <folder>`, `mif_convert.py` lets each concept name the context of its
  ontology, and names each attribute and relationship that the ontology does not define. Without the option,
  nothing changes.
- **An ontology can name matches to outside vocabularies** with `mappings`, on an entity type,
  a relationship, and an attribute (§10.8.9, ADR-033, proposed). In RDF they are SKOS
  statements. `source_vocab` and `source_class`, which are free text, are not converted.
- **The JSON-LD export of an ontology lists its attributes**, each with an address. An
  inherited attribute keeps the address of its parent, so `yaml2jsonld.py` looks for the
  parents beside the file or in `--ontologies <folder>`, and warns when one is missing.
- **An ontology can declare the `metadata` that a relationship takes**, with the type of each
  key (§10.8.8, ADR-032, proposed). The check of a concept against its ontology reports a
  value of another type as an error, and an unknown key as a warning, or an error in strict
  mode. A relationship without the block takes any metadata, as before. The shared cases have
  the new code `undeclared-metadata`.
- **`yaml2jsonld.py` names each key that it does not carry** into JSON-LD, such as
  `source_vocab`, in a warning. With `--strict` it writes no such file and exits 1 (§10.8.1,
  ADR-031, proposed).
- **Cases for ontologies and records in RDF**, in `test/ontology-rdf/`: small ontologies and
  records, each with the RDF that they lead to. They are data only, so that a tool in any
  language can use them
  ([#425](https://github.com/modeled-information-format/MIF/issues/425)).
- **[Docs]**: the AI Memory profile maps MemPalace to MIF (§6.6; needs a Level 3
  implementation), with three examples in `profiles/ai-memory/examples/`.

### Removed

- **The migration from MIF 0.1.0-draft**: `scripts/migrate_0_1_to_1_0.py`, `MIGRATION.md`, and
  their test file. They only concern the draft before the first release. Version 1.6.0 is the
  last one that has them.

### Fixed

- **The public OpenSSF score is updated again.** The service had refused the results since
  2026-12-12, and the job stayed green. A refusal now fails the job.
- **The specification describes what the tools already do**: the time zone of a DateTime
  (§4.1), paths without `/` at the start (§5.3), the declaration of relationship types
  (§8.3), a null `validFrom` (§9.1), and what each check refuses (§13.5).
- **The checks behind the site and the releases are stricter.** The provenance and the SBOM of
  an ontology release must come from its release workflow. Every address in the schema
  catalog is checked. A release stops if GitHub cannot say whether it exists.
- **The converter and the validator agree with the specification where they meet.**
  `okf_validate.py` accepts the `inverse` of a declared relationship type, such as
  `subcog:reinforced-by`. It warns about two concepts with one `id`, and about an `enum` or
  `range` that does not fit its property. A very long link is a broken link and no longer
  stops the check. **Some files that passed now fail:** a frontmatter key that is there twice,
  and a `date` property that is not `YYYY-MM-DD`.
- **`to-markdown` names all the data that it drops**: extra classes in `@type`, extra entries
  in `@context`, and a `description` or `timestamp` that differs from the field it mirrors.
  With `--strict` it fails. This includes the prefixes that `emit-jsonld` writes for a bundle.
  `to-jsonld` and `emit-jsonld` name a key that is not text, stop if a namespace is not text,
  and report a file that cannot be written. `to-jsonld --bundle` stops if the folder is missing.
- **The scripts read and write UTF-8 on every computer.** They used the encoding of the
  computer, so on many Windows computers a file with an accent was refused.
- **The specification says more about the checks.** §13.5 names what the two checks do not
  notice and the Python packages they need, and §8.3 describes `enum` and `range`. Two
  page descriptions on the site no longer promise content that is not there.
- **The ontology skill's scripts are safe to use on someone else's file.** Checking an ontology
  could run code that was hidden in a discovery pattern, and converting it could run a script
  from its folder. If you checked or converted an ontology from a source that you do not trust,
  look at what it contains. The conversion no longer destroys a file that is both input and
  output, and `json2yaml` writes YAML. The validator also reports a missing schema file, a
  missing entity name, wrong patterns for file names, a section that it cannot read, and
  traits that extend an undefined one. It names the traits that a parent must define. The
  summary counts and lists all namespaces, and lists unified patterns. JSON to YAML puts text
  in quotes, because `no` and `on` became true or false. An empty JSON file is refused. If a
  YAML merge key (`<<`) and a key beside it set the same value, the key wins, as in YAML.
- **The validators check every file, and never pass when they checked nothing.** Some bundles
  that passed now fail. `okf_validate.py` refuses a bundle without concepts and
  `relationships` that is not a list or has an entry without fields, and one bad file no
  longer hides the others. It ignores examples in code blocks, and accepts brackets in a
  link's text and parentheses or `%20` in its address. The Relationships section also ends at
  a first-level heading.
  `validate-ontologies.py` reads subfolders, and refuses an id or an entity name that is used
  twice. Of the version folders, it reads only the newest copy of an ontology that is nowhere
  else. `validate_container.py` names a file that it cannot read. `validate-namespaces.py`
  lists the namespaces that no ontology declares.
- **The converters lose nothing without a message.** `emit-jsonld` stops if two bundles would
  write the same file. `emit-jsonld` and `roundtrip` fail for a missing folder and for a
  bundle without concepts. A file that cannot be opened, or that has invalid YAML, `.nan`,
  `.inf`, or a binary value, is named, and the other files are still checked. A date as a key,
  an empty `modified`, and a byte order mark no longer cause a fault. `to-markdown` names a
  file that is not JSON, or whose `@id` or `content` is not text. `emit-jsonld` with the
  folder `.` or `..` writes to a folder with the bundle's name, inside the output folder.
- **The JSON-LD export of an ontology** writes dates as text, keeps the old file if it fails,
  and `--all` reports failures. A discovery pattern has the ontology's id in its identifier:
  `mif:pattern/<ontology>/0`. It was the same in every ontology. An empty section or
  pattern list counts as absent, and a trait or relationship can be a name only. The export
  refuses `traits`, `from`, or `to` as text, which it split into letters.
- **A field of an ontology keeps its meaning inside a container.** The terms of the container
  stayed active in each record, so a field named `kind` became the kind of the record in RDF.
  The `type` of a provenance node on a container also reaches RDF now.
  This context is published with the next release.
- **Linked data keeps `event`, `strengthDelta`, and `context` of a reinforcement.** The
  context had no terms for them, so only the time was left. §9.1 lists the fields. This
  context is published with the next release.
- **The `ajv` command in the ontology schema's README called every file valid.** `ajv` took
  the piped input for an empty object. The command now writes a `.json` file first. If you
  used it to check an ontology, check that ontology again.
- **The ontology skill's validator no longer reports a wrong file as valid.** It printed the
  errors in entity names and base types, and then ended with "VALID". Files that were wrongly
  accepted now fail.
- **The ontology skill's scaffold writes `relates-to` and `derived-from`.** It wrote
  underscores, which no concept can use. Existing ontologies keep their names. The packaged
  skill is rebuilt from the current files.
- **`properties` reaches linked data.** `context.jsonld` had no term for it, so a JSON-LD
  processor dropped the block. It is now one JSON value. The container context also has
  the core provenance terms. These contexts are published with the next release.
- **The JSON-LD export of an ontology keeps `extends`**, for ontologies and for traits,
  and `content_patterns` and `file_patterns`. The `schema` of an entity type and the
  `fields` of a trait are JSON values now. An entity field named `id` made the whole file
  fail, and fields with one name in two traits merged.
- **`validate-ontologies.py` reports a cycle in `extends`** as an error and an unknown
  parent as a warning, and finds parents that do not fit together.
- **The vocabulary defines every term that the contexts and the ontology export use.**
  78 terms are new. The terms moved from a named graph to the default graph, and CI checks
  that none is missing.
- **The exponential decay formula is a half-life:** `0.5^(t/halfLife)` (§9.2, §9.3, and
  the AI Memory profile). The printed `e^(-t/halfLife)` left 37% after one half-life.
  ADR-008 already named the new formula canonical. A tool that copied the old one computes
  other strengths; no document changes.
- **`mif_convert.py` keeps the indentation of a body that starts with a code block**, and
  writes `type` for a document that has only the deprecated `memoryType`.
- The complete examples in the specification are valid, and CI checks them.
- **`docs/RELEASING.md` said that pushing a tag does nothing.** Pushing a `v*` tag
  publishes a release that cannot be changed. The guide now says so, and three commands
  and step names in it are corrected.
- **A release can no longer ship outdated schemas.** `snapshot-schema-version.py` stops
  when `public/schema/` lags `schema/`, and refuses a version that is already tagged. The
  release workflow compares the folders too, and CI compares every released mirror with
  its tag.
- **The verify commands check the release tag** (`--source-ref`). Without it, files from a
  dry-run on a branch passed too.
- The CI requirements install on macOS, Linux aarch64, and Windows as well.
- `VERSION.json` no longer calls itself a JSON Schema, and lists three more schemas.
- The served ontology README no longer tells maintainers to put a version in `$id`.

### Documentation

- **AI Memory profile.** The provider mappings are now valid documents, and there is an
  example of a session. The profile says that `temporal`, `provenance`, and `embedding` hold
  the values that its traits name, and that JSON-LD is a projection, not a way to store
  memories.
- **Example documents.** The eight domain examples have valid ids of their own, two of which
  were the same. Two links, two sums, and an impossible date are corrected.
- The Copilot and ontology agent instructions describe the repository as it is.
- **The guides give valid documents.** GETTING-STARTED used ids that are not UUIDs, and
  every script in MIGRATION-GUIDE wrote documents that the schema refuses: the ids were not
  UUIDs, and the Python times had two time zones. A test now runs the examples.
- **The checks are named for what they check.** The tutorial and the README
  say that `okf_validate.py` covers the OKF rules only, and add the schema check.
- The Python validation example in API-REFERENCE finds referenced schemas without a network
  and checks dates. SCHEMA-REFERENCE has the missing schemas and fields.
- The site's introduction no longer calls MIF a format for AI memory (Invariant 6).
- **Decision records:** dated amendments to ADR-004, 005, 007, 009, 010, 012, 013, 015 to
  019, 021, and 029. The proposed ADR-023 refers to ADR-030. ADR-005: the underscore belongs to the `namespace` value, not to folders.
  ADR-019: the `ontologies` repository serves its files, with the same check of the
  attestation. ADR-026: the formula is accepted, the rest stays proposed.
- **`docs/okf-conformance.md` was compared with OKF 0.1.** It leaves out one criterion, the
  structure of `index.md` and `log.md`, and now says so.
- **A container does not carry file paths or bundle settings.** CONTAINER-PROFILE.md said
  that a bundle can be rebuilt from one. It now says what is missing, where a producer can
  put it, and which provenance relations the schema checks.
- `urn:mif:bundle:` is reserved (§6.1), and `okf_validate.py --resolve-links` no longer
  reports such a target as malformed. The `mif://` form is reserved and not defined for use (§10.6). §19 says
  that MIF has registered nothing with IANA. §18.2 says that only the provider that wrote
  a hash under `extensions` can verify it.
- §12.3 says that PROV statements belong to the provenance node in RDF, and §14.2 which
  values depend on the address of a document.
- §10.8 describes three fields of an entity type and `confidence_threshold`. §10.8.6 says
  that `validate-ontologies.py` does not check traits.
- **Compression no longer invites a tool to destroy the original text** (§5.6.3). The
  original SHOULD be kept, and the `## Relationships` section MUST be kept.
- **Unknown top-level keys:** §15 says what the converter does. It does not carry them,
  and it warns. §15 also says what "lossless" means.
- **A tool MAY use a stored copy of the JSON-LD context** (§14.2). The text required a
  network request, against the local-first principle.
- §9 has a floor for strength, a table of the `decay` fields, and says that low strength
  alone is no reason to delete a concept.
- The citation error table (§5.4.7) is for imports. The result must meet the constraints.
- **The specification describes `entity`, `properties`, and `documents`** (new §4.5 and
  §7.6). The schema and the converter already had them. §4.4 no longer says that a
  concept cannot name its ontology type: `entity.entity_type` does.
- **The specification says how a concept writes a relationship that its ontology
  defines** (§8.1.1, new §10.8.8): the ontology's hyphenated name, without a prefix.
- **`Created` was described backwards.** It means that the concept created the target,
  as its name and its inverse, `CreatedBy`, say.
- The conformance levels grade implementations, and §13 says what support means. New
  §13.5 names the two checks that a valid bundle passes.
- Examples that the schema refuses are corrected: custom entity types in a concept are
  lowercase with hyphens, and shared namespaces have no `+`.
- `type` is authoritative where it and the namespace prefix disagree (§10.2).
- `public/schema/VERSIONING.md` explains how to pin a version, and names the four
  versions whose copy differs from its tag, or that lack a copy or a tag: 0.1.0, 1.1.0,
  1.3.0, and 1.4.1.
- `CONTRIBUTING.md` names the steps that CI requires, and says when a minor version may
  refuse a value.
- **The release workflow refuses a wrong tag.** The commit must be on `main` or on a
  `release/` branch, and every stated version must be that of the tag. A dry-run starts
  only from `main` or a release tag. A fix of an older version is not marked "Latest".
- `snapshot-schema-version.py` refuses to overwrite a released version or to add one
  older than the newest. It reports a schema that is not listed and a file that does not
  belong in a version folder, and removes the "reserved" note of a version that exists.
  With the new `--aliases`, CI checks every alias, `v2` included.
- Once a release holds `relationship-types-config.schema.json`, its public copy may lag
  behind `schema/` between releases, like the others. Until then, CI compares the two.
- The preferred citation in `CITATION.cff` describes MIF as the rest of the file does. The
  menu of the site links to `mif-spec.dev`.
- `vendor-ontologies.py` takes the highest published release, ignores pre-releases, and
  fills `latest/` and `vN/` from the versions that `index.json` names.
- The vocabulary defines `negativeExample`, which the ontology context already used for
  `negative_examples`. The check of the vocabulary now also sees full addresses.
- Checks that could pass without checking now fail or work: the vocabulary check, the
  citation check, and the build of the specification pages, which stops at a repeated
  section number. The citation check reads only the Audit tables. Validation runs after every merge, and the security scans run for
  `release/` branches.
- Correction to the 1.6.0 entry: this repository no longer publishes the site. The
  statement that publishing from it "is unchanged" was left over from before the deploy
  workflow was removed.
- Correction to the 1.3.0 entry: `context.jsonld` also changed. It dropped the top-level
  terms for the core relationship types and the source and trust values, the lowercase
  relationship names map to the `mif:` terms, and `extensions` became a JSON value.

## [1.6.0] - 2026-12-24

### Added

- **The specification says what an ontology inherits through `extends`**
  (ADR-029, new §10.8.7): the entity types, traits and relationships of every
  ontology in its chain. The chain is read parents first, and an entity type
  read later replaces one of the same name read earlier, whole. The ontology
  schema described `extends` as inheriting traits and relationships only,
  while `validate-ontologies.py` and `mif-rs` already inherited entity types;
  the schema's description follows with the 1.6.0 schema release.
- **A chain of `extends` may be any depth.** ADR-004 fixed it at three levels
  and is amended. No tool enforced the limit.
- **Appendix E, "Modeling Guidance"**, which is not normative and adds no
  rule. It says where to record more about a relationship (its `metadata`, or
  a concept of its own), where to record a time that belongs to the subject
  matter (a field of the entity type or `properties`, not `temporal`), and how
  to say that one thing is part of another (a typed relationship, not a
  namespace or a folder).
- **Two optional provenance fields** (§12.3, ADR-013 amended):
  `provenance.wasRevisionOf`, the earlier version or versions that a concept
  revises, and `provenance.invalidatedAtTime`, when a concept was withdrawn as
  a record. They map to `prov:wasRevisionOf` and `prov:invalidatedAtTime` in
  `schema/context.jsonld`, and `schema/mif.schema.json` describes them.
  `provenance` was already open to other keys, so a concept that has either
  key validated before; the context now expands them, and the schema now
  checks their form. `invalidatedAtTime` is about the record, and
  `temporal.validUntil` stays the end of the fact's validity. The Container
  Profile's context (`container-context.jsonld`) carries the same two terms
  for corpus-level `provenance`.
- **Schema versions:** the `mif` schema is 1.2.0 (the two provenance fields)
  and the `ontology` schema is 1.1.1 (the description of `ontology.extends`
  now says that entity types are inherited, ADR-029; no rule in the schema
  changed). The 1.6.0 schema mirror is `public/schema/1.6.0/`.

- **Links to another bundle resolve** (ADR-028). A bundle MAY declare the
  bundles it links to, as `linked_bundles` in `.mif/config.yaml`, each with a
  `name` and a `location`. A `urn:mif:<uuid>` relationship target resolves by
  concept `id` against the bundle itself, then against each declared bundle in
  the order declared, and no further. A target that does not resolve is kept,
  and never makes a concept invalid. The specification allowed such a target
  before and gave no rule for finding it (new §5.3.1, §18.4; §3.3 defines the
  root of a bundle). Resolving is optional for a tool.
- **`okf_validate.py --resolve-links`** resolves those targets and reports, as
  warnings, a target that resolves nowhere or is not a concept identifier, a
  linked bundle it cannot read, and a UUID that more than one linked bundle
  holds. It reads only declared locations that are folders on the machine,
  and never one that is the bundle itself or a folder that holds it. Without the flag the validator
  behaves as before, except for the check named under "Changed".
- `schema/relationship-types-config.schema.json` describes `linked_bundles`.

- **[Site]**: the Introduction is also served at `/introduction/`, as a page
  with the sidebar, and the sidebar's "Introduction" entry links there. The
  home page at `/` is unchanged to a reader: it imports the same text from
  `src/content/docs/introduction.mdx`. The home page is left out of the search
  index and `llms-small.txt`, so the text is found once there; `llms-full.txt`
  and the sitemap carry both pages.
- **[CI]**: a new workflow, `notify-org-site.yml`, runs on every push to
  `main` and sends a `mif-spec-updated` `repository_dispatch` event to
  `modeled-information-format/modeled-information-format.github.io`, which
  composes the specification into the organization site. Each merge to `main`,
  Dependabot merges included, therefore rebuilds and publishes that whole
  site, including landing page and docs changes merged elsewhere and not yet
  published (owner's decision, 2026-12-24). A scheduled or manual run of
  `deploy.yml`, or one started by an ontology release, does not notify it. The
  token comes from the org `pages` app, scoped to that one repository and
  narrowed to `contents: write`. Publishing of `mif-spec.dev` from this
  repository is unchanged.

### Changed

- **`validate-ontologies.py` checks the `subtype_of` rules over the whole
  chain.** An ontology that replaces an inherited entity type so that another
  type of its chain no longer requires what its parent requires, or so that
  the chain has a `subtype_of` cycle, is now refused. Before, only the
  ontology's own types were checked. The 30 ontologies of the `ontologies`
  repository pass.

- **`.mif/config.yaml` is now checked for `linked_bundles`.** The file was open
  to any other key, so a bundle that already has a `linked_bundles` key in
  another form (an entry without `name` or `location`, a name that is not
  kebab-case, a name used twice) now fails `okf_validate.py`. No bundle in
  this repository has the key.

- **This repository no longer deploys a Pages site of its own.** `mif-spec.dev`
  is now the organization site, which builds the specification from this
  repository's `main` branch on every merge. The deploy workflow and the `CNAME`
  file are removed. Every specification, schema and ontology address is
  unchanged. The copy of the site at `mif-spec.dev/MIF/` goes away.

- **[Docs]**: the decision records moved from `adr/` to `docs/adr/`, the
  folder the org style guide names. Every record keeps its number and file
  name. Links, the `validate.yml` path filter and
  `scripts/check_adr_audit_citations.py` follow the move. A link from another
  repository to `adr/ADR-NNN-*.md` must change to `docs/adr/ADR-NNN-*.md`.
  Audit entries dated before the move still cite `adr/` paths, since that is
  where the files were at each entry's audited revision; `docs/adr/README.md`
  says so.
- **[Site]**: the site loads the org's canonical `mif-brand.css`, recorded in
  `src/styles/mif-brand.css.lock`; the home page art takes its colors from the
  brand variables and follows the light theme; Astro 7.5.3 and Starlight
  0.43.4 are pinned exactly.
- **[CI]**: the org `style-gate` check runs on pull requests.

### Fixed

- **`okf_validate.py`: three faults in the links between bundles added by
  ADR-028**, found in review after the change merged:
  - `--resolve-links` stopped with a traceback when a declared `location`
    could not be examined: a parent folder without permission, or a name too
    long for the file system. It now reports that bundle by name and goes on.
    A linked bundle with a file or folder that cannot be read is reported
    too; it was passed over in silence.
  - A `.mif/config.yaml` that declares only `linked_bundles` turned on the
    check of namespaced relationship types, so a bundle that passed with no
    file failed once it declared a linked bundle. The check now needs the
    file to declare `relationship_types`, as `docs/okf-conformance.md` said.
    A top-level key that looks like a misspelling of one the validator reads
    (`relationship-types`, `linkedBundles`) is reported as a warning, so the
    check is not turned off by a typing mistake unseen.
  - The guard that keeps a location from being the bundle or a folder that
    holds it compared path text only. It now also compares the file
    system's identifiers for the folders, so another spelling of one (other
    letter case on a file system that ignores case) is refused as well.

- **`mif_convert` no longer drops an unknown top-level key silently** (#391).
  `to-jsonld`, `to-markdown` and `emit-jsonld` print a warning on standard
  error that names each top-level key that is not a MIF field and tells the
  author to put it under `extensions`. A new `--strict` flag on the three
  commands makes them exit 1 and write nothing instead. `roundtrip` names the
  keys in its failure message. The converted output is unchanged.

- **[CI]**: `deploy.yml` no longer pastes the ontology release ref from the
  `ontology-corpus-released` dispatch payload into its shell script. The ref
  is passed through the environment, and a value that is not empty and not
  `vX.Y.Z` fails the run before anything is fetched.
- **[CI]**: the version comment on the `actions/create-github-app-token` pin
  in `deploy.yml` said v3.2.0; the pinned commit is v3.5.0.

## [1.5.0] - 2026-12-12

### Added

- **[Schema]**: an ontology reference's `version` may be the literal `latest`
  (ADR-022, SPECIFICATION.md §4.3). It means the version of the ontology
  definition the consumer has loaded for that `id`. A consumer must not report
  a version mismatch for it, and one that produces a durable artifact should
  record the exact version it resolved. `schema/mif.schema.json` accepts
  `^(latest|\d+\.\d+\.\d+.*)$`; an ontology definition's own `version` is
  unchanged and is always a semantic version. Mirrored at
  `public/schema/1.5.0/`.
- **[CI]**: `scripts/check_version_sync.py` fails the `okf-conformance` job when
  the `SPECIFICATION.md` header, README badge, specification link or citation
  block, `CITATION.cff`, or `public/schema/index.json` disagrees with
  `VERSION.json`, or a citation date disagrees with the version's CHANGELOG
  heading.

### Fixed

- **[Docs]**: `CITATION.cff` and the README citation block and specification
  link still named 1.0.0, with a release date of 2026-06-18 that matched no
  release. They now name 1.4.2, released 2026-10-08. `docs/RELEASING.md` lists
  every file a release bumps.

## [1.4.2] - 2026-10-08

The coordinated release of the 1.4.1 content below, with its attested release
artifacts. 1.4.1 was withdrawn: its GitHub release was published by hand
before `release.yml` could attach the source tarball, schema tarball and SBOM,
so the release and its `v1.4.1` tag were deleted. No specification or schema
changes: the 1.4.2 schema mirror is byte-identical to 1.4.1's.

### Fixed

- **[Docs]**: `docs/RELEASING.md` §3b says the signed tag push is what releases;
  `release.yml` creates, fills and publishes the release itself, and a release
  must never be created by hand for the tag.

## [1.4.1] - 2026-10-08 [YANKED]

Yanked: never published with artifacts, and its release and tag were deleted. Its content ships in 1.4.2.

Coordinated release with the downstream MIF tools (mif-rs, mif-docs-plugin,
structured-madr), which pin 1.4.1. No schema changes: the 1.4.1 schema mirror
is byte-identical to 1.4.0's. 1.4.0 was tagged ahead of this coordination.

### Added

- **[Docs]**: `docs/RELEASING.md` §1f orders a coordinated release: dry-run,
  publish the schema mirror, move each downstream tool's pin, then tag.

### Changed

- **[Docs]**: `docs/GETTING-STARTED.md`, `docs/SCHEMA-REFERENCE.md` and
  `docs/MIGRATION-GUIDE.md` say *Knowledge Types* / base knowledge types, not
  *Memory Types*, matching the 1.4.0 spec terminology (§4.2).

### Fixed

- **[Docs]**: `docs/SCHEMA-REFERENCE.md` gives the concept `@id` pattern as the
  schema's UUID regex (was `^urn:mif:`).
- **[Docs]**: `docs/RELEASING.md` describes the current flow (a release-prep PR
  to `main`, not a `develop/v*` branch); §1a bumps a `VERSION.json` schema entry
  only when that schema changes; `public/schema/VERSIONING.md` lists versions via
  `index.json` and snapshots before tagging.
- **[Docs]**: the README spec-version badge reads 1.4.1 (was 1.0.0).
- **[Spec]**: §3.3 no longer shows a `README.md` at the bundle root; it is not
  an OKF reserved filename, so a bundle laid out that way failed
  `okf_validate.py` and `roundtrip`. Bundle documentation goes in `index.md`. (#311)
- **[Spec]**: §2.1 requires Markdown support and makes JSON-LD optional,
  matching §13.1 Level 1 (it still said either format was enough). (#311)
- **[Spec]**: Appendix A's `documents` entry matches
  `$defs/DocumentReference`: `@type` plus `url` or `id`, everything else
  optional. (#311)
- **[Spec]**: The §6.2 and §8.4 JSON-LD relationship examples, and
  `docs/SCHEMA-REFERENCE.md`, use bundle-relative path targets, as the §5.3
  SHOULD recommends for same-bundle concepts. (#311)

### Security

- **[Build]**: `package.json` `overrides` forces katex to `^0.18.2` (resolves
  0.18.10), past mermaid's `^0.16` range, fixing GHSA-238p-pmpm-9mq7. Its
  `osv-scanner.toml` waiver is removed; the braces GHSA-vfj7-8cjw-p6xm waiver
  stays because no fixed braces release exists.

## [1.4.0] - 2026-10-08

### Added

- **[Site]**: The mif-spec.dev specification pages are generated from
  `SPECIFICATION.md` by `scripts/build_spec_pages.py`, so the spec is their
  single source; `--check` fails the `okf-conformance` CI job when committed
  pages drift. §16 Examples gets its own `specification/examples` page. (#305)
- **[Schema]**: `context.jsonld` registers `timestamp`, `description`
  (`dc:description`), `summary`, and `compressedAt`; without terms, a JSON-LD
  processor dropped them on expand. The three new `mif:` properties are
  published in `vocabulary.jsonld`. (#305)
- **[Spec]**: §7.3.1 Entity Subtyping (`subtype_of`), previously documented
  only on the site. (#307)
- **[Spec]**: Appendix A lists `entities`, `relationships`, `properties`,
  `documents`, `citations`, `summary`, and `compressedAt`. (#307)

### Changed

- **[Spec]**: §3.2/§3.3 describe the OKF bundle layout used by `examples/`
  (`/<type>/<slug>.md`, no `memories/` root); JSON-LD is emitted output
  (`mif_convert.py emit-jsonld --out-dir`), not a file committed beside its
  source. `docs/GETTING-STARTED.md` updated to match, and the
  `memories/*.json` validation globs in `docs/MIGRATION-GUIDE.md` and
  `docs/SCHEMA-REFERENCE.md` now validate emitted JSON-LD instead.
- **[Spec]**: §6.1 defines a concept URN as `urn:mif:<uuid>` and reserves the
  `urn:mif:entity:`, `agent:`, `activity:`, `conversation:` and `vector:`
  sub-namespaces.
- **[Spec]**: §4.1 and §13.1 state that `content` is the Markdown body, a
  named property only in the JSON-LD projection.
- **[Spec]**: New §8.1.1 defines how a configured relationship `name` becomes
  its stored token (kebab-case, `ns:` prefix for a `namespace`, inverses
  likewise).
- **[Spec]**: §3.3 states the key casing convention: snake_case in `.mif/`
  configuration, camelCase in concept frontmatter.
- **[Spec]**: §5.3 and §8.4 RECOMMEND bundle-relative path targets for
  same-bundle concepts, reserving `urn:mif:` targets for out-of-bundle ones.
- **[Spec]**: The core spec calls its atomic element a **concept**, matching
  the schema (`@type: Concept`, `conceptType`), Invariant 6 and ADR-010:
  §4.1 *Concept* (was *Memory Unit*), §4.2 *Knowledge Types* (was *Memory
  Types*), §4.4 *Categorizing Concepts*, §7.5 *Entity References in
  Concepts*. §1 records *memory*/*Memory Unit* as synonyms. No schema or
  wire-format change; the deprecated `memoryType`/`Memory` terms remain.
- **[Spec]**: §13.1 Level 1 conformance requires a valid OKF bundle shape (a
  directory of `.md` concept files), replacing "valid Markdown or JSON-LD
  structure". A JSON-LD-only artifact is no longer Level 1 conformant;
  JSON-LD is derived output (Invariant 2, ADR-011/012). (#307)
- **[Spec]**: §10.8.5 ontology resolution uses vendor-neutral paths
  (`.mif/ontologies/`) instead of `${MNEMONIC_ROOT}`/`.claude/mnemonic`. (#307)
- **[Spec]**: §4.2 type descriptions match the schema's `conceptType`
  description, and point to the AI Memory profile for the triad's
  cognitive-memory origin. (#307)
- **[Schema]**: A concept `@id` MUST be `urn:mif:<uuid>`; the
  `mif.schema.json` pattern now enforces the UUID instead of accepting any
  `urn:mif:` suffix (§6.1). Projections with slug ids, such as
  `urn:mif:my-note`, no longer validate. The AI Memory profile's migration
  mappings now show UUIDv5 ids, matching `scripts/migrate_0_1_to_1_0.py`.
- **[Schema]**: `context.jsonld` no longer defines `Vector`, `vector`,
  `encoding`, or `data`. They described an inline vector that no schema
  property allows (§11 uses `vectorUri`). `vocabulary.jsonld` keeps the
  IRIs, marked `owl:deprecated`.
- **[CI]**: `ci.yml` pins `reusable-sca-osv.yml` to the `.github` commit that
  runs osv-scanner from its `v2.6.0` release tag.
- **[Deps]**: `package-lock.json` security updates (astro 7.3.7 and others)
  clear the osv-scanner findings; `osv-scanner.toml` documents two remaining
  exceptions (katex, braces) with no fix in range. (#305)

### Fixed

- **[Spec]**: §4.1 and §5.6 name the compression timestamp `compressedAt`,
  matching `schema/mif.schema.json` (was `compressed_at`).
- **[Spec]**: Concept relationship targets in §6.2 and §8.4 use
  `urn:mif:<uuid>` (was `urn:mif:memory:<slug>`, a form no concept `@id`
  can take); `docs/SCHEMA-REFERENCE.md` and ADR-002's JSON-LD snapshot
  updated to match.
- **[Spec]**: The §15.3 conversion example uses a full UUID (was the
  truncated `urn:mif:550e8400`).
- **[Spec]**: §8.3's custom-type example declares `BreedsWith`, matching
  its JSON-LD `farm:breeds-with`; the old comment named the schema-invalid
  token `farm:Contradicts`.
- **[Spec]**: Appendix B and `docs/SCHEMA-REFERENCE.md` list the core type
  `created` (the term `schema/context.jsonld` registers), not its inverse
  `created-by`.
- **[Schema]**: `$defs.Relationship.description` cites spec §5.3/§8 (was
  §4.4, *Categorizing Memories*). Description-only; no `$id` or validation
  change.
- **[Spec]**: The §6.2 JSON-LD example validates against
  `schema/mif.schema.json` (`created`/`modified`/`timestamp`, not
  `dc:created`/`dc:modified`). (#307)
- **[Spec]**: §5.1 and §5.3 examples carry the frontmatter `relationships`
  their body links mirror, and §5.3 states the MUST that every frontmatter
  relationship has a body link. (#307)
- **[Spec]**: §11 embedding examples drop `quantization` and the inline
  `vector` block, neither of which `EmbeddingReference` allows. (#307)
- **[Spec]**: §15.4's converted citation keeps the author's `entityType` and
  `name` (citations pass through verbatim); §16.2 uses a UUID `id`. (#307)
- **[Spec]**: The §15.3 conversion input includes the `timestamp` mirror
  the converter emits, and the output notes that it is dropped on the way
  back to Markdown.
- **[Schema]**: A document carrying only the deprecated `memoryType` now
  satisfies the required type check. (#275)

## [1.3.0] - 2026-07-11

### Added

- **Container Profile (ADR-021)** — an OPTIONAL, single-file `*.corpus.json`
  transport envelope that serializes a Bundle (or a subset of one) for wire
  transport: `schema/container.schema.json`, `schema/container-context.jsonld`,
  `schema/document-reference.schema.json`, `scripts/validate_container.py`,
  a `container-validation` CI job, a worked example under
  `examples/container/`, and `docs/CONTAINER-PROFILE.md`. Vendor-specific
  corpus metadata (compression manifests, version DAGs) routes through a
  generalized `extensions` mechanism rather than becoming native MIF
  vocabulary. Accepted and implemented in the same change (reframes
  issue #77).
- **[Tooling]**: `scripts/check_relationship_type_vocab_coverage.py` — cross-checks
  `schema/context.jsonld`'s `relationships.type.@context` term mapping against
  `public/ns/vocabulary.jsonld`'s registered `rdfs:Class` terms, guarding against
  the #230 defect class (a relationship-type term declared in one file but never
  wired to the other) recurring. Wired into the `okf-conformance` CI job. (#233)
- **[Tooling]**: `scripts/test_temporal_and_properties.py` (temporal-consistency
  and `properties`-construct regression suite) is now run in the `okf-conformance`
  CI job via `pytest`; previously it only ran if a contributor had `pytest`
  installed locally and remembered to invoke it by hand. (#235)

## [1.2.2] - 2026-07-04

### Fixed

- **Release workflow: draft-first publication** — the workflow now triggers
  on the version tag push, creates the release itself as a draft after all
  attestations verify fail-closed, uploads the attested artifacts to the
  draft, and publishes last via the release App identity. Under the repo's
  immutable-releases setting the previous publish-then-upload flow could
  never attach assets (HTTP 422 at upload); the v1.2.0 and v1.2.1 release
  slots remain published but assetless for this reason. v1.2.2 is the first
  release carrying its attested artifacts.

## [1.2.1] - 2026-07-04

### Fixed

- **JSON-LD context: `accessed` typed `xsd:date`** — the context declared
  `xsd:dateTime` while both `citation.schema.json` and `mif.schema.json`
  constrain `accessed` to `format: date` (YYYY-MM-DD, not a valid
  `xsd:dateTime` lexical form); the context now agrees with the schemas,
  matching the sibling `date` term.
- **Release workflow: SBOM release attach removed** (#210) — the SBOM
  generation action attempted to attach the raw SBOM file to the release
  under the job's read-only `GITHUB_TOKEN` and failed every
  release-published run; the verified App-token upload step already
  publishes the SBOM alongside the attested artifacts. No attestation or
  verification step changed.
- The v1.2.0 GitHub release object was deleted during failure recovery
  and cannot be recreated (immutable releases); the `v1.2.0` tag and its
  content remain. v1.2.1 is the attested release for the 1.2 line.

## [1.2.0] - 2026-07-04

### Added

- **Entity-type classification fields** (ADR-020) — the ontology schema's
  `entity_type` definition gains three optional, additive string-array
  fields supporting confidence-tiered embedding-based classification:
  `aliases` (synonyms/label variations, `skos:altLabel`), `exemplars`
  (curated canonical examples, `skos:example`), and `negative_examples`
  (curated near-misses from confusable type pairs,
  `https://mif-spec.dev/ns/ontology#negativeExample`). Ontology schema version
  1.0.0 -> 1.1.0; `yaml2jsonld.py` projects the new fields; existing
  ontologies carrying only `description` remain valid.

## [1.1.0] - 2026-06-30

### Breaking Changes

- **[Format]**: Removed all Obsidian-specific conventions for vendor neutrality
  (ADR-017, superseding ADR-003) — wiki-link relationships (`[[...]]`),
  `@[[Name|Type]]` entity references, block references, and embeds, plus the
  Obsidian-compatibility positioning. Relationships use markdown links; entity
  references use frontmatter `EntityReference` objects. The `blocks` field is
  removed from the schema and converter; existing data still carrying a `blocks`
  object continues to validate (the concept object permits additional
  properties).

### Added

- **Serve the canonical ontology corpus at `mif-spec.dev/ontologies/`** (#186) —
  the org's domain ontologies are published and resolvable at the custom domain.
- **Serve the object vendoring index and the layered v0.2.0 corpus** (#193,
  ADR-0002) — the registry `index.json` is reconciled to object entries each
  carrying a `sha256` field, so downstream consumers fail-closed vendor pinned
  ontology packs.

### Changed

- Reconcile base-type namespace prefixes with §10.2 of the specification (#182).
- Mark v1.0.0 Released and bring `SPECIFICATION.md` to lint-clean (#173).

### Fixed

- **Serve the JSON-LD namespace IRI at `mif-spec.dev/ns/`** (#166) — the
  namespace IRI used by the published context now resolves at the custom domain.

## [1.0.0] - 2026-06-28

### Breaking Changes

- **[Format]**: Concept files use the `.md` extension only — the `.memory.md`
  infix is **removed** (an OKF concept ID is the path minus `.md`). The
  `.memory.json` sidecar is replaced by a derived `*.jsonld` projection.
- **[Format]**: Markdown is now the **canonical** representation; JSON-LD is a
  derived, regenerable projection (`scripts/mif_convert.py`). Lossless
  `markdown → json-ld → markdown` round-trip is a tested invariant.
- **[Relationships]**: Typed relationships are authoritative in the frontmatter
  `relationships` array **and** mirrored as OKF-legible body markdown links in a
  `## Relationships` section (`- <type> [Text](/path/target.md)`). Obsidian
  wiki-links are no longer the canonical edge representation.
- **[Identity]**: `id` MUST be a UUID (OKF concept ID is the path; the UUID is
  MIF's stable, location-independent identity). Legacy slug ids migrate to a
  deterministic UUIDv5 with the slug preserved as an `alias`.
- **[Schema]**: `schema/mif.schema.json` v1.0 — `@type: Concept`, `conceptType`
  replaces required `memoryType` (kept as a deprecated alias), and the
  `Relationship` shape is `{ type, target }`.
- **[Schema]**: Memory types now use three base types — replaced ad-hoc types
  (`memory`, `decision`, `preference`, `fact`, `episode`, `pattern`, `learning`,
  `context`) with `semantic` (facts/knowledge), `episodic` (events/experiences),
  and `procedural` (processes/how-to). Specific categorization is expressed
  through the namespace hierarchy (e.g. `_semantic/decisions`,
  `_episodic/incidents`); ontologies can extend types via `entity_types` with a
  `base` field. **Existing memories using old type values need migration.**
- **[Temporal]**: The bi-temporal/decay model is reframed as **validity windows
  & freshness** (answering OKF's open live-vs-stale question). The math is
  unchanged; the forgetting-curve/Ebbinghaus rationale moves to the AI Memory
  profile.
- **[Profile]**: All memory-specific normative material (decay tuning, episodic
  *session* framing, retrieval embeddings, and the Mem0/Zep/Letta/Subcog/
  Basic-Memory migration guides) moves out of the core into
  `profiles/ai-memory/`.

### Added

- **[Release]**: Attested release orchestration (ADR-015). `release.yml` builds
  and attests the source tarball and the schema bundle with SLSA build
  provenance (the source tarball additionally carries a CycloneDX SBOM),
  fail-closed verified before publish. The full security-gate suite (CodeQL,
  Semgrep, OSV, Trivy, Checkov, secrets, ShellCheck, Scorecard, and on-demand
  ZAP DAST) is wired by SHA pin to the org's central reusable workflows.
  Artifact verification is documented in `SECURITY.md`.
- **[Schema]**: Per-version schema mirror publication (ADR-016) with
  `scripts/snapshot-schema-version.py`, producing immutable `/schema/X.Y.Z/`,
  `latest/`, and `vMAJOR/` mirrors for each release while canonical `$id` values
  stay unversioned (ADR-007).
- **[OKF]**: `docs/okf-conformance.md` — pinned OKF v0.1 conformance criteria
  (version-stamped) and the MIF → OKF mapping. MIF takes no normative dependency
  on OKF's live draft (Invariant 5).
- **[OKF]**: Reserved filenames `index.md` / `log.md` adopted verbatim.
- **[Positioning]**: "MIF answers OKF's open questions" table in both
  `README.md` and `SPECIFICATION.md`.
- **[Tooling]**: `scripts/okf_validate.py` (conformance + relationship sync +
  round-trip), `scripts/mif_convert.py` (markdown↔json-ld), and
  `scripts/migrate_0_1_to_1_0.py` (0.1→1.0 transform).
- **[Tooling]**: `scripts/okf_validate.py` temporal-consistency check — a
  `derived-from` / `supersedes` / `cites` target must not be `created` after the
  concept that derives from it. Warns by default; `--strict-temporal` promotes it
  to a failing check once a corpus is known clean. (#79)
- **[Schema]**: first-class scalar `properties` field (string / number / boolean /
  null) for literal-object knowledge-graph triples that have no concept `target`.
  Additive and backward compatible. (#79)
- **[Schema]**: Entity-type subsumption — optional `subtype_of` field on entity types.
  - A type may declare `subtype_of: [parent, ...]`; a subtype is substitutable for any
    of its supertypes wherever the supertype is admissible (e.g. a relationship endpoint
    domain). Optional and additive — existing ontologies are unaffected.
  - Projected to JSON-LD as `mif:subtypeOf` (`scripts/yaml2jsonld.py`,
    `ontology.context.jsonld`).
  - `scripts/validate-ontologies.py` enforces integrity across the whole ontology
    corpus: every parent resolves to a declared type (in the ontology or one it
    `extends`, resolved over the full chain), a subtype's `required` set includes each
    parent's (substitutability), no self-reference, acyclic graph. Covered by
    `scripts/test_subtype_of.py` (+ `test/subtype_of/` fixtures, run in CI). Demonstrated
    by `software-engineering` `security-incident` `subtype_of: [incident-report]`.
  - `scripts/validate-ontologies.py` now validates schema conformance with **ajv**
    (draft2020, matching the JSON-LD validation job) instead of Python `jsonschema`.
- **[Schema]**: EntityData field for ontology-typed memories.
  - New `entity` property with `name` (required), `entity_type`, and `entity_id` fields.
  - Supports additional properties defined by ontology entity_type schemas.
  - Links structured data to ontology definitions.
- **[Schema]**: Block references field.
  - New `blocks` object for named block references (`^block-id`).
  - Maps block identifiers to their text content for granular linking.
- **[Schema]**: Shared EntityReference definition.
  - Extracted to `schema/definitions/entity-reference.schema.json`.
  - Reused by both MIF schema and Citation schema; prevents definition divergence.
- **[Schema]**: Ontology `extends` field for inheritance.
  - Ontologies can declare parent ontologies to inherit from.
  - Enables the trait inheritance model: `mif-base → shared-traits → domain`.
  - Added to `ontology.schema.json` and all domain ontologies.
- **[Schema]**: OntologyReference field in MIF schema.
  - New `ontology` property declaring which ontology a memory applies.
  - Fields: `id` (required), `version` (optional), `uri` (optional).
  - Enables validation that memories conform to their declared ontology.
- **[Schema]**: Ontology validation schema.
  - `schema/ontology/ontology.schema.json` for YAML validation.
  - Supports hierarchical namespace children; entity-type and relationship validation.
- **[Schema]**: JSON Schema for automated validation.
  - `schema/mif.schema.json` — complete MIF document validation.
  - `schema/citation.schema.json` — standalone citation object validation.
  - Draft 2020-12 compliant schemas with comprehensive type definitions.
- **[Schema]**: additive versioned schema mirrors under `public/schema/` —
  `1.0.0/` (immutable), `latest/`, major alias `v1/`, plus `index.json` (catalog)
  and `VERSIONING.md`. Canonical `$id` values are unchanged (ADR-007). (#72)
- **[Schema]**: immutable `0.1.0/` schema mirror and `v0/` alias snapshotted from
  the v0.1.0 tag; `index.json` extended (`v0` → 0.1.0, `v1` → 1.0.0). (#73)
- **[Project]**: `VERSION.json` for centralized version constants (specification,
  schema, and ontology versions) — single source of truth for all version numbers.
- **[Profile]**: `profiles/ai-memory/` — profile spec, ontology, and examples.
- **[Ontology]**: Industry-specific ontology examples.
  - `regenerative-agriculture.ontology.yaml` — farm operations, carbon credits, certifications.
  - `k12-educational-publishing.ontology.yaml` — K-12 curriculum, state adoptions.
  - `biology-research-lab.ontology.yaml` — academic research, grants, compliance.
  - `backstage.ontology.yaml` — developer portal entity catalog.
  - `shared-traits.ontology.yaml` — reusable trait mixins.
- **[Ontology]**: Three-type namespace hierarchy.
  - Base ontology with semantic/episodic/procedural top-level namespaces.
  - Nine sub-namespaces: decisions, knowledge, entities, incidents, sessions, blockers, runbooks, patterns, migrations.
  - Entity type definitions with traits and schemas; relationship types with cardinality constraints; discovery patterns for content- and file-based detection.
- **[Ontology]**: JSON-LD semantic web support.
  - `ontology.context.jsonld` for semantic vocabulary mapping; `yaml2jsonld.py` converter.
  - Alignment with Schema.org and SKOS vocabularies.
- **[Backstage]**: Backstage.io catalog integration examples.
  - Example `catalog-info.yaml` files for each industry ontology.
  - MIF-to-Backstage entity mapping via annotations.
- **[Specification]**: Initial MIF specification.
  - JSON-LD based format for AI memory interoperability.
  - Bi-temporal model with valid time and transaction time.
  - W3C PROV-compliant provenance tracking; conformance levels (Core, Extended, Full).
  - Human-readable Markdown export support.
- **[Specification]**: Citations structure (Level 3 optional feature).
  - Structured citation references with type/role taxonomy.
  - Required fields: type, title, url, role. Optional: author, date, accessed, relevance, note.
  - Entity references in the author field using wiki-link syntax.
  - Citation types: article, book, paper, website, documentation, repository, video, podcast, specification, dataset, tool.
  - Citation roles: supports, refutes, background, methodology, contradicts, extends, derived, source, example, review.
  - Frontmatter YAML schema and body-section Markdown syntax; JSON-LD vocabulary with Schema.org alignment.
  - Validation rules (Section 5.5.7) with field constraints and error handling; Appendix D quick reference.
- **[Specification]**: Compression fields (Level 3 optional feature).
  - `summary` — concise 2-3 sentence summary (max 500 characters).
  - `compressed_at` — timestamp when compression was applied.
  - Compression criteria: Age > 30 days AND lines > 100, OR Strength < 0.3 AND lines > 100.
- **[Examples]**: Reference MIF document examples.
  - Basic memory interchange examples; entity and relationship examples; temporal metadata examples.
  - Level 3 citations example (`level-3-citations.memory.md/.json`).
- **[Docs]**: `MIGRATION.md` upgrade guide (`0.1.0-draft → 1.0.0`).
- **[CI]**: `validate.yml` runs the OKF conformance + lossless round-trip tests
  and validates the JSON-LD projection against the schema.
- **[CI]**: `schema-check.yml` — meta-validates every schema set as JSON Schema
  2020-12, parses all JSON-LD contexts, and verifies mirror alias consistency
  (`latest` == canonical, `v1` == 1.0.0, `v0` == 0.1.0) as a required gate. (#75)
- **[Brand]**: `mif-brand` applied to the spec site — chevron-M logos, two-accent
  brand CSS, favicon. (#72)

### Changed

- **[Ontology]**: Base ontology re-motivated as a general knowledge taxonomy
  (declarative / time-bound / how-to); memory-only framing removed.
- **[Schema]**: Standardized schema identifiers to the
  `https://mif-spec.dev/schema/` namespace — updated `ontology.schema.json` `$id`
  and all domain ontology `schema_url` fields (identifiers, not resolvable URLs).
- **[Schema]**: Discovery patterns structure updated — split a single `patterns[]`
  into `content_patterns[]` and `file_patterns[]`, each with specialized fields;
  aligns the schema with actual mif-base ontology usage.
- **[Examples]**: Core `examples/` regenerated as a generalized (non-memory)
  bundle; memory examples relocated to `profiles/ai-memory/examples/`.
- **[Examples]**: Updated JSON-LD context property names — `dc:created` → `created`,
  `dc:modified` → `modified`, consistent with unprefixed field names.
- **[Examples]**: Clarified Level 1 conformance — `namespace` is recommended but
  optional; Level 1 requires only `id`, `type`, `created`, and a content body.
- **[Docs]**: ecosystem docs rehomed from the spec site to `doc-site`; the
  Starlight spec site is trimmed to spec-only content (sidebar and index). (#72)
- **[CI]**: `validate.yml` actions are SHA-pinned (org policy) and the workflow
  runs on all pull requests (PR path filter removed) so it can serve as a required
  gate. (#74)
- **[README]**: Updated to reflect new features — Citations and JSON Schema in the
  Key Features table, a Validation section with schema usage, Level 3 conformance
  updated for citations and compression.
- **[CONTRIBUTING]**: Added JSON Schema validation guidance.

### Removed

- **[Tooling]**: `scripts/validate-memories.py` and `scripts/test-conversion.py`
  superseded by `okf_validate.py` + `mif_convert.py`.

### Fixed

- **[Tooling]**: `scripts/mif_convert.py` restores `compressedAt` and `memoryType`
  to the round-trip passthrough; both were silently dropped on
  `markdown → json-ld → markdown`, breaking the lossless invariant. A regression
  test now enumerates every top-level schema field so a dropped field fails CI. (#79)
- **[Tooling]**: the temporal check skips targets that resolve outside the bundle
  (no out-of-bundle reads) and no longer crashes on a malformed-YAML target. (#79)
- **[Examples]**: Fixed ontology reference format in example memories — changed from
  incorrect `ontology.entity_type` to proper `ontology.id` + `entity` block across
  6 example memory files (agriculture, publishing, biology-lab).

### Documentation

- **[Documentation]**: Added trait inheritance documentation to
  `ontologies/README.md` — documents the three-tier trait system and how domain
  ontologies inherit from shared-traits.
- **[Documentation]**: Added decay model rationale (Section 9.3) — explains
  P7D/P14D/P30D half-life defaults, the Ebbinghaus forgetting-curve background
  (Murre & Dros 2015, Squire & Bayley 2007, Wickelgren 1972), and per-type tuning.
- **[Research]**: Comprehensive market research report — competitive landscape
  (Mem0, Zep, Letta, LangMem, Cognee, Graphlit), standards alignment (JSON-LD,
  RDF/OWL, ONNX, PROV), enterprise requirements (EU AI Act, GDPR, NIST AI RMF),
  adoption strategy.
- **[Research]**: Executive brief — market opportunity ($2.1B SAM), competitive
  positioning, prioritized action items.
- **[Research]**: Trend models and forecasting — growth projections (2024-2030),
  technology adoption S-curve, scenario analysis, regulatory impact timeline.

### Migration

See [MIGRATION.md](MIGRATION.md) and run
`python scripts/migrate_0_1_to_1_0.py <old> <new>`.

## [0.1.0] - 2026-01-23

### Added

- Initial project setup
- MIF specification draft v0.1
- Market research framework

[Unreleased]: https://github.com/modeled-information-format/MIF/compare/v1.8.0...HEAD
[1.8.0]: https://github.com/modeled-information-format/MIF/compare/v1.7.0...v1.8.0
[1.7.0]: https://github.com/modeled-information-format/MIF/compare/v1.6.0...v1.7.0
[1.6.0]: https://github.com/modeled-information-format/MIF/compare/v1.5.0...v1.6.0
[1.5.0]: https://github.com/modeled-information-format/MIF/compare/v1.4.2...v1.5.0
[1.4.2]: https://github.com/modeled-information-format/MIF/compare/v1.4.0...v1.4.2
[1.4.0]: https://github.com/modeled-information-format/MIF/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/modeled-information-format/MIF/compare/v1.2.2...v1.3.0
[1.2.2]: https://github.com/modeled-information-format/MIF/compare/v1.2.1...v1.2.2
[1.2.1]: https://github.com/modeled-information-format/MIF/compare/v1.2.0...v1.2.1
[1.2.0]: https://github.com/modeled-information-format/MIF/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/modeled-information-format/MIF/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/modeled-information-format/MIF/compare/v0.1.0...v1.0.0
[0.1.0]: https://github.com/modeled-information-format/MIF/releases/tag/v0.1.0
