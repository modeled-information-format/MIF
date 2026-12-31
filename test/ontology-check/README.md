# Shared cases for the ontology check

Each folder in `cases/` is one case for a tool that checks MIF records against their
ontologies. The cases are data only, so that a tool in any language can use them.
All content is invented.

The cases write a namespace without an underscore before its base type, such as
`semantic/harbors`. Five cases keep the older form on purpose, to show that a tool still reads
it: `underscore-below-root`, `underscore-in-ontology`, `underscore-in-record`,
`underscore-other-prefix` and `underscore-other-roots`.

A record is what the [specification](../../SPECIFICATION.md) calls a concept. The rules are
in its §4.3, §7.4, §8.2, §10.2, §10.8.4, and §10.8.6 to §10.8.8. The files of entities are not called records
here.

| Path in a case | Content |
| --- | --- |
| `ontologies/` | The ontologies, one file each |
| `records/` | The bundle to check. It can have a `.mif/config.yaml`, and entities in `.mif/entities/<type>/<id>.yaml` |
| `linked/` | In some cases, a bundle that `records/` links to. It is not checked itself |
| `expected.yaml` | The problems that a tool must report, and no others |

The folder `invalid/` holds single ontologies that break the
[schema of ontologies](../../schema/ontology/ontology.schema.json). A tool that reads ontologies
must refuse each of them. The first line of a file says why.

## What `expected.yaml` holds

| Key | Meaning |
| --- | --- |
| `description` | What the case shows |
| `problems` | The expected problems, in any order. An empty list means that there are none |
| `phrases` | In some cases, the phrases of a relationship (§10.8.8) that a tool uses, by ontology, relationship and direction. Their order has no meaning, and upper and lower case are the same, as are one space and several. `{}` means none |
| `types` | In some cases, the `symmetric`, `inverse` and `weight` that hold for a relationship type (§8.2) where a record names the ontology, by ontology and type. `inverse: null` means that it has none |
| `strategies` | In some cases, all the discovery strategies (§10.8.4) that a tool uses, by ontology and name, each with its `start` and with the direction of each type that it follows |
| `clean_case` | For a case with problems: a similar case that has none |
| `empty` | `records` or `ontologies`, where that folder is empty on purpose. It holds only `.gitkeep` |

Each problem has these keys:

| Key | Meaning |
| --- | --- |
| `code` | A code from [`codes.yaml`](codes.yaml), the one list of codes |
| `record` or `ontology` | The `id` of the record or the ontology with the problem. An empty folder, a `repeated-entity` and a problem of `.mif/config.yaml` have neither |
| `place` | Where it is |
| `severity` | `error` or `warning` |
| `strict` | The severity in strict mode, where it differs |

A place is a path of keys, such as `entity.depth` or `relationships[0]`. In an ontology, an
entity type is named by its name: `entity_types.ferry.side`. A namespace is named by its whole
path, without the underscore before a base type, also where the ontology writes one:
`namespaces.semantic/harbors.type_hint`. A missing MIF field that a trait
requires is named by itself, such as `citations`. The place of an empty folder is
the folder's name. The place of a `repeated-entity` is the full identifier, such as
`urn:mif:entity:berth:north-quay`. In `.mif/config.yaml`, a place starts with the number of the
declaration, such as `relationship_types[0].inverse`. The text of a message is each tool's own, so no case states it.

Some rules hold for all cases:

- A record can have several problems, and a tool reports each of them.
- A conflict is reported once, for the ontology where it arises. An ontology that extends
  that one does not get it again, and gets no further conflict on a field that is in
  conflict in an ontology that it names in `extends`.
- A phrase that a tool does not use is reported once, for the ontology that states it. If a
  child makes the relationship symmetric, the child gets the problem of the inherited `backward`.
- What `.mif/config.yaml` states against the ontology is a problem of that file, if the ontology
  alone is right.
- If a strategy has a type in two entries, or an ontology a name for two strategies, the last
  one holds.
- An end of a relationship whose record has no entity type is not judged. A value of a field
  in conflict is not judged either.
- If a symmetric relationship fits in neither direction, its ends are judged as if it were
  not symmetric.
- An entity that is claimed several times is reported once, also if no relationship leads to
  it. A link to it is neither missing nor judged.
- A record that names no ontology has none of these problems. It can still claim an entity.
- If there is no ontology or no record at all, that is the only problem.

The cases leave two things out. A cycle in `extends` makes the ontologies themselves
unusable, as a file that is not valid does; a tool must still not run without end on one.
And no value depends on a `format`, such as `date`, because JSON Schema leaves it to each
tool whether to check it.

## Use the cases in another tool

1. Copy this folder, and note the commit that you copied.
2. Run your tool on every case, once by default and once in strict mode.
3. Compare the code, the record or ontology, the place, and the severity. A problem that is
   missing, or one too many, is a failure.

## In this repository

`scripts/test_ontology_check_cases.py` checks the cases themselves and runs
`okf_validate.py` on them. The cases that it does not pass yet are listed in
`pending-okf-validate.yaml`. A listed case that passes fails the test until it is taken off
the list.

To add a case, add its folder. If it has problems, name a `clean_case`. A new kind of
problem also needs a code in `codes.yaml`.
