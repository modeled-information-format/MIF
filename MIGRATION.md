<!-- diataxis_type: how-to -->

# Migration Guide: MIF 0.1.0-draft → 1.0.0

MIF v1.0.0 repositions MIF as an **OKF-compliant opinionated knowledge content
model**. AI memory is now the first *profile* of MIF, not its identity. This
guide is the how-to for upgrading an existing `0.1.0-draft` bundle.
`scripts/migrate_0_1_to_1_0.py` does a part of the steps. The rest is under
[Manual follow-up](#manual-follow-up).

## TL;DR

```bash
python scripts/migrate_0_1_to_1_0.py <old-bundle> <new-bundle>
python scripts/okf_validate.py <new-bundle>     # should print PASS
```

The scripts need `pip install pyyaml jsonschema`. The second one checks the OKF rules only.
A bundle can pass it and still have old field names. Do the manual follow-up, and end with
the schema check there.

## What changed (and why)

| 0.1.0-draft | 1.0.0 | Why |
| --- | --- | --- |
| `*.memory.md` files | `*.md` files | OKF concept ID is the path minus `.md`; a `.memory` infix would leak into the ID. |
| Relationships as body wiki-links `[[slug]]` only | Authoritative frontmatter `relationships[]` **plus** body `## Relationships` markdown links `[Text](/path/target.md)` | OKF consumers must see every edge as a standard markdown link ([Invariant 3](SPECIFICATION.md#invariants)). |
| `id` could be a slug | `id` MUST be a UUID | Stable, location-independent identity (§4.1). Slugs are preserved as `aliases`. |
| Memory-specific framing in the core spec | Moved to `profiles/ai-memory/` | The core is now a general knowledge model; memory is a profile ([Invariant 6](SPECIFICATION.md#invariants)). |
| `*.memory.json` committed beside source | JSON-LD is a **derived** projection (regenerate with `mif_convert.py`) | Markdown is canonical ([Invariant 2](SPECIFICATION.md#invariants)). |
| Temporal model framed as a "forgetting curve" | Same math, reframed as **validity windows & freshness** | Answers OKF's open "live vs stale" question; the forgetting-curve rationale lives in the AI Memory profile. |

Linked data that was expanded with the 0.1.0 context before June 2026 can hold the old
vocabulary address, `https://raw.githubusercontent.com/zircote/MIF/main/ns/`. Expand the
document again, or replace that address with `https://mif-spec.dev/ns/`.

## Steps the migration script performs

For every `*.memory.md` in the source bundle it:

1. Renames `*.memory.md` → `*.md`.
2. Ensures `id` is a UUID — a non-UUID slug is rehashed to a deterministic
   UUIDv5 and the original slug is kept as an `alias`.
3. Converts each `## Relationships` wiki-link (`- supersedes [[target-slug]]`)
   into an OKF-legible markdown link (`- supersedes [Target Slug](/target-slug.md)`)
   and synthesizes the authoritative frontmatter `relationships[]` array to
   match.
4. Normalizes timestamps to ISO 8601 (`...Z`).

It does **not** migrate `*.memory.json` files — regenerate the JSON-LD
projection from the canonical markdown instead:

```bash
python scripts/mif_convert.py emit-jsonld <new-bundle> --out-dir jsonld
```

## Manual follow-up

- **Rename old fields.** The script keeps these as they are, and the schema refuses most
  of them:

  | In 0.1.0-draft | In 1.0.0 |
  | --- | --- |
  | `temporal`: `valid_from`, `valid_until`, `recorded_at`, `access_count`, `last_accessed` | `validFrom`, `validUntil`, `recordedAt`, `accessCount`, `lastAccessed` |
  | `temporal.decay`: `half_life`, `last_reinforced` | `halfLife`, `lastReinforced` |
  | `provenance`: `source_type`, `source_ref`, `agent_version`, `trust_level` | `sourceType`, `sourceRef`, `agentVersion`, `trustLevel` |
  | `embedding`: `model_version`, `source_text`, `vector_uri` | `modelVersion`, `sourceText`, `vectorUri` |
  | `citations[]`: `type`, `role` | `citationType`, `citationRole`, and `"@type": Citation` |

- **Move entities to the frontmatter.** A body line such as `@[[React|Technology]]` stays
  text. Add an entry to `entities[]` (SPECIFICATION.md §7.5).
- **Copy the other files.** The script copies only `*.memory.md`. Files such as `index.md`
  stay behind.
- **Relink targets.** Migrated relationship links point at `/target-slug.md`.
  Where the target concept exists in your bundle, adjust the link to its real
  bundle-relative path. Broken links are tolerated (warnings), so this can be
  done incrementally.
- **Relocate memory framing.** If your bundle's prose leaned on memory metaphors
  (forgetting curves, recall, sessions), move that narrative under your own
  profile and keep the core concepts general. See `profiles/ai-memory/` for the
  reference profile.
- **Check against the schema, as the last step.** This finds old names inside the blocks
  above. Run it in a checkout of the MIF repository:

  ```bash
  npm ci   # once: installs ajv
  python scripts/mif_convert.py emit-jsonld <new-bundle> --out-dir jsonld
  find jsonld -name '*.jsonld' -exec sh -c 'cp "$1" "${1%.jsonld}.json"' _ {} \;
  npx ajv validate -s schema/mif.schema.json -r "schema/definitions/*.schema.json" \
    -d "jsonld/**/*.json" --spec=draft2020 -c ajv-formats
  ```

  The converter warns about each top-level key that is not a MIF field.

## Coming from another memory system?

The AI Memory profile maps the fields of Mem0, Zep, Letta, Subcog, Basic-Memory, and
MemPalace: see
[`profiles/ai-memory/SPECIFICATION.md`](profiles/ai-memory/SPECIFICATION.md). Conversion
scripts for Mem0, Zep, Letta, Subcog, and LangMem are in
[`docs/MIGRATION-GUIDE.md`](docs/MIGRATION-GUIDE.md).
