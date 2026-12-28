---
id: 6537ea97-b840-4b30-be91-79a3066a4998
type: semantic
created: '2026-04-10T09:00:00Z'
modified: '2026-04-10T09:00:00Z'
namespace: _semantic/livestock
title: Ram 001 Breeding Record
tags:
- livestock
- breeding
- ram
relationships:
- type: farm:breeds-with
  target: /agriculture/ewe-002-breeding-record.md
  metadata:
    farm:breeding_date: '2026-04-10'
    farm:success: true
ontology:
  id: regenerative-agriculture
  version: 0.3.1
entity:
  entity_type: animal
  entity_id: ram-001
  name: Ram 001
  tag_id: R-001
  species: sheep
  sex: male
  herd_id: herd-sheep-main
---

# Ram 001 Breeding Record

Breeding pairing record for Ram 001, demonstrating a custom
`farm:breeds-with` relationship type declared in this bundle's
`.mif/config.yaml` (SPECIFICATION.md 8.1/8.3).

## Relationships

- farm:breeds-with [Ewe 002 Breeding Record](/agriculture/ewe-002-breeding-record.md)
