# Cases for ontologies and records in RDF

Each folder in `cases/` is one case for a tool that turns MIF ontologies and records into
RDF. The cases are data only, so that a tool in any language can use them. All content is
invented. A record is what the [specification](../../SPECIFICATION.md) calls a concept.

| Path in a case | Content |
| --- | --- |
| `ontologies/` | The ontologies, one file each |
| `records/` | The records |
| `expected.yaml` | What the RDF holds, and what the tool names as lost |

An empty folder holds only `.gitkeep`.

## What `expected.yaml` holds

| Key | Meaning |
| --- | --- |
| `description` | What the case shows |
| `graph` | Statements that the RDF of the ontologies and of the records, taken together, holds. It can hold more |
| `absent` | Statements that it does not hold |
| `lost` | All the keys that a tool names as lost, each with its `ontology` or `record`. Without it, a tool names none |

`graph` and `absent` go from an address to its properties, and from a property to its value.
A list under a property names several values, and each of them is there. A value is one of these:

| Form | Meaning |
| --- | --- |
| Text, a number, `true` or `false` | A literal. Numbers are equal by value |
| `{ id: … }` | An address |
| `{ list: […] }` | An RDF list with these literals, in this order |
| `{ json: … }` | A literal of the type `rdf:JSON` with this value |
| `{ has: … }` | A node with these properties. All of them belong to one node |

An address can start with one of these prefixes: `mif:` for `https://mif-spec.dev/ns/`,
`schema:` for `https://schema.org/`, `dc:` for `http://purl.org/dc/terms/`, and `skos:` for
`http://www.w3.org/2004/02/skos/core#`. The address of the records folder is
`https://example.org/`.

## In this repository

`scripts/test_ontology_rdf.py` checks the cases themselves, and runs `yaml2jsonld.py` and
`mif_convert.py` on them. The cases that do not pass yet are listed in `pending.yaml`. A
listed case that passes fails the test until it is taken off the list.
