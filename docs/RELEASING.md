---
id: 5f3c1a86-2b74-4e0d-9c5a-8d1f42e6b790
type: procedural
created: 2026-06-27T00:00:00Z
diataxis_type: how-to
---

# Releasing MIF

This runbook covers cutting an attested MIF release from start to finish. Follow
the sections in order; each step has a verification checkpoint.

## Overview

> This runbook covers MIF-repo-specific mechanics. The governing org release process is documented in the [org release runbook](https://github.com/modeled-information-format/.github/blob/main/docs/runbooks/release-runbook.md).

**Pushing a `v*` tag is the release.** It starts the `release.yml` workflow, which
builds, attests, and verifies the artifacts, and then publishes a GitHub Release.
A published release here cannot be changed. Never push a `v*` tag to try something
out, and never create the release by hand (see 3b).

Every published release produces two attested artifacts:

- `mif-<version>.tar.gz` -- reproducible source tarball (`git archive` of the
  tag tree, timestamp-stripped with `gzip -n`)
- `mif-schemas-<version>.tar.gz` -- consumer-facing JSON Schema bundle; the
  immutable versioned mirror published at `https://mif-spec.dev/schema/<version>/`

Both artifacts carry SLSA build provenance, signed keyless via the run's OIDC
identity token. The source tarball additionally carries a CycloneDX SBOM. The signer identity bound to every attestation
is the release workflow:

```
modeled-information-format/MIF/.github/workflows/release.yml
```

Publication is fail-closed: the upload step runs only after each attestation is
re-verified in-run. If verification fails the job fails and nothing is uploaded.

---

## 1. Pre-release checklist (release-prep PR to `main`)

Cut a `chore/release-X.Y.Z` branch from a freshly fetched `main` and do the
steps below there; they land as one release-prep PR.

### 1a. Bump VERSION.json

Edit `VERSION.json` at the repo root. Set `specification` to the new release
version string (bare semver, no leading `v`). The `schemas` entries version each
schema on its own track: bump one only when that schema's content changes in
this release.

```json
{
  "specification": "X.Y.Z",
  "schemas": { "mif": "...", "citation": "...", "ontology": "...", "entity-reference": "..." }
}
```

`VERSION.json` is canonical, and these files restate it by hand. Bump them in
the same PR, using the release date from the CHANGELOG heading in 1b:

| File | Fields |
|---|---|
| `SPECIFICATION.md` | `**Version**` and `**Last Updated**` headers, and `mif_version` in §13.4 |
| `README.md` | Spec badge, "the complete vX.Y.Z specification", BibTeX `version` and `date` |
| `CITATION.cff` | `version` and `date-released`, at the top level and under `preferred-citation` |

The snapshot script in 1c writes one more copy, `specVersion` in
`public/schema/index.json`. Step 1d checks all of them. If the tag lands on a
later day than the CHANGELOG heading (see 1f), update the heading and these
dates in a PR before tagging.

Then regenerate the specification pages of the site, which are made from
`SPECIFICATION.md`. CI fails when they are out of date:

```bash
python3 scripts/build_spec_pages.py
```

### 1b. Roll CHANGELOG.md

Follow [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) format. Insert a
new dated header directly under `## [Unreleased]` -- do not overwrite the
Unreleased section, move its items into the new header:

```markdown
## [Unreleased]

## [X.Y.Z] - YYYY-MM-DD

### Added
...

### Changed
...
```

### 1c. Snapshot the schema mirror

**First, sync changed canonical files from `schema/` into `public/schema/`** —
the snapshot script copies *from* `public/schema/` (the served canonical
surface), which deliberately lags the `schema/` source between releases. Any
schema file added or changed under `schema/` since the last release must be
copied to the same relative path under `public/schema/` now. The script compares
the two folders and stops if a copy is missing or out of date. Then run the
snapshot script to create the immutable per-version schema mirror under
`public/schema/X.Y.Z/` and refresh the `latest/` and `vN/` aliases. Pass the
bare version string (no leading `v`):

```bash
python3 scripts/snapshot-schema-version.py X.Y.Z
```

The script copies the files listed in `MIRRORED_FILES` from `public/schema/` into
`public/schema/X.Y.Z/`, updates `public/schema/latest/`, updates
`public/schema/vN/` (where N is the major version), and writes the updated
`public/schema/index.json`. It refuses a version whose tag already exists, because
a released copy never changes. For the same reason it refuses a version older than
the newest one in the folder: prepare a fix of an older version on a `release/`
branch that was cut from that version. Its schemas do not reach `mif-spec.dev`, because
the site is built from `main`: publishing them there is not supported yet. The script
also stops when a schema in `schema/` is missing from `MIRRORED_FILES` or from `index.json`. Review the diff, then commit everything:

```bash
git add public/schema/ src/content/docs/specification/ VERSION.json CHANGELOG.md \
  CITATION.cff README.md SPECIFICATION.md
git commit -m "chore: release vX.Y.Z"
```

### 1d. Verify the mirror is current

After committing, confirm the snapshot check passes with no drift:

```bash
python3 scripts/snapshot-schema-version.py X.Y.Z --check --source
```

Expected output: `schema mirror for X.Y.Z: present and current`

If it reports drift, re-run the script without `--check` and recommit.

Then confirm every restated version matches `VERSION.json`. The
`okf-conformance` CI job runs the same check:

```bash
python3 scripts/check_version_sync.py
```

Expected final line: `All restated specification versions match VERSION.json.`

### 1e. Confirm CI gates are green

The following workflows must pass on your branch before tagging:

| Workflow | File | Runs on |
|---|---|---|
| Validate MIF Bundles and Schemas | `validate.yml` | push + PR to `main` and `release/**` |
| Schema Check | `schema-check.yml` | push + PR to `main` and `release/**` |
| CI (supply-chain, secrets, IaC) | `ci.yml` | push + PR to `main` and `release/**` |
| SAST (CodeQL + Semgrep) | `sast.yml` | push + PR to `main` and `release/**` |

Check branch status on GitHub or with:

```bash
gh pr checks <PR-number>
```

All four must be green before proceeding. Do not tag a failing tree.

### 1f. Coordinate the downstream tools

MIF releases are coordinated: each tool below pins one MIF release and checks
its vendored schemas against that release's immutable mirror,
`https://mif-spec.dev/schema/X.Y.Z/`. That mirror only exists once the
release-prep PR is merged and the org site's deploy (the "Deploy Pages site"
workflow of the `modeled-information-format.github.io` repository) has
published it. Merging also moves
mif-spec.dev's `latest`/`vN` aliases to X.Y.Z before the tag exists, so do it
only when the release is going ahead. The order is:

1. Merge the release-prep PR, run the dry-run (section 2) on `main`, and confirm the org site's deploy publishes `/schema/X.Y.Z/` (the
   `curl` checks in section 7 apply as soon as it deploys).
2. In each downstream repo, open (or rebase) a PR that moves its pin to
   `X.Y.Z`, re-vendoring files if the schemas changed, and adapts to any rule
   change in this release's CHANGELOG:

   | Repo | Pin | Drift check |
   |---|---|---|
   | `mif-rs` | `crates/mif-schema/src/schemas/VENDOR.json` + `mif_schema::MIF_SPEC_VERSION` | `schema-drift` job in `ci-checks.yml` (`just schema-drift`) |
   | `mif-docs-plugin` | `MIF_SPEC_VERSION` in `scripts/hydrate-schema.mjs` (`schema/VENDOR.lock` records it) | CI hydrates from the pinned mirror |
   | `structured-madr` | `.github/VENDOR.lock` `mifSpecVersion` + `.github/config.yml` `mifVersion` | `mif-vendor-check` job (`.github/bin/vendor-check.js`) |

   Each check fetches the files from the pinned mirror, so it fails until step
   1's mirror is live, which keeps a tool from shipping against a MIF release
   that is not published yet. (The pins and checks were introduced by the
   1.4.1 alignment: mif-rs#164, mif-docs-plugin#244, structured-madr#127.)
3. Merge the downstream PRs once green, then tag this release (section 3b) and
   any downstream releases.

---

## 2. Dry-run

Trigger `release.yml` via `workflow_dispatch` to verify the full build, attest,
and in-run verify pipeline without uploading anything.

```bash
gh workflow run release.yml --ref main
```

The workflow refuses to start from any other branch, because a dry-run signs its
files too. So run it after the release-prep PR is merged, and before you push the tag.

To test against an existing release tag (re-attestation smoke test):

```bash
gh workflow run release.yml --ref main \
  --field tag=v1.6.0
```

The `workflow_dispatch` path derives the version from the supplied `tag` input
when given (re-attesting that existing tag), or from `VERSION.json`'s
`specification` when no tag is given (a dry-run against the current in-development
version, whose schema mirror is already committed). It runs the full attest-verify
sequence and then skips the publish step (`if: github.event_name == 'push'`
guards it). A successful dry-run confirms the pipeline is intact before you cut
the real release.

Monitor the run:

```bash
gh run watch
```

Confirm the final step `Create draft release, upload attested artifacts, publish` was
skipped, and that `Verify attestations (fail-closed, before publish)` passed.

---

## 3. Cut the release

### 3a. History: the v1.0.0 cutover

The v1.0.0 release was prepared on a `develop/v1.0.0` branch and merged into `main`
before it was tagged. Later releases have no such step.

### 3b. Push the signed tag (the workflow publishes the release)

Pushing the tag is the release. `release.yml` triggers on `v*` tag pushes and
itself creates a **draft** release, uploads the attested artifacts to it, and
then publishes it. **Never run `gh release create` (or publish a release in the
UI) for the tag:** releases here are immutable, so a release published by hand
before the workflow reaches its publish step is frozen with no artifacts, and
the workflow refuses to touch it. (This happened to v1.4.1, which was withdrawn and
released as v1.4.2.)

```bash
git fetch origin
git tag -s vX.Y.Z -m "vX.Y.Z" origin/main   # signed, annotated, on the merged release-prep commit
git push origin vX.Y.Z
gh run watch "$(gh run list --workflow release.yml --limit 1 --json databaseId -q '.[0].databaseId')"
```

The tag push fires `release.yml`. The workflow:

1. Resolves the version from the tag name.
2. Checks out the repo at that tag, and stops unless the commit is on `main` or on a
   `release/` branch and every stated version is that of the tag.
3. Builds `mif-X.Y.Z.tar.gz` (reproducible `git archive`, timestamp-stripped).
4. Builds `mif-schemas-X.Y.Z.tar.gz` from `public/schema/X.Y.Z/` -- fails closed
   if the directory is absent.
5. Generates a CycloneDX SBOM (`mif-X.Y.Z.sbom.cdx.json`).
6. Attests SLSA build provenance for both tarballs.
7. Attests the SBOM against the source tarball.
8. Re-verifies every attestation in-run with `--signer-workflow` pinned to this
   workflow, and `--source-ref` to the tag.
9. Uploads all three artifacts to the release. It is marked "Latest" only if no
   published release has a higher version.

After the workflow completes, the release page will show:

- `mif-X.Y.Z.tar.gz`
- `mif-schemas-X.Y.Z.tar.gz`
- `mif-X.Y.Z.sbom.cdx.json`

---

## 4. What gets attested

| Artifact | Contents | Attestation types |
|---|---|---|
| `mif-X.Y.Z.tar.gz` | Reproducible source tarball of the tagged tree | SLSA build provenance + CycloneDX SBOM |
| `mif-schemas-X.Y.Z.tar.gz` | JSON Schema bundle from `public/schema/X.Y.Z/` | SLSA build provenance |

The SLSA provenance predicate type is `https://slsa.dev/provenance/v1`. The SBOM
predicate type is `https://cyclonedx.org/bom`. The signer identity (certificate
SAN) for all attestations is:

```
https://github.com/modeled-information-format/MIF/.github/workflows/release.yml@refs/tags/vX.Y.Z
```

---

## 5. Verifying a release

Any consumer can verify the attestations independently using the `gh` CLI. Run
these commands after downloading the artifacts:

```bash
gh release download vX.Y.Z \
  --repo modeled-information-format/MIF \
  --pattern 'mif-*.tar.gz'
```

Verify the source tarball:

```bash
gh attestation verify mif-X.Y.Z.tar.gz \
  --repo modeled-information-format/MIF \
  --signer-workflow modeled-information-format/MIF/.github/workflows/release.yml \
  --source-ref refs/tags/vX.Y.Z \
  --predicate-type https://slsa.dev/provenance/v1
```

Verify the schema bundle:

```bash
gh attestation verify mif-schemas-X.Y.Z.tar.gz \
  --repo modeled-information-format/MIF \
  --signer-workflow modeled-information-format/MIF/.github/workflows/release.yml \
  --source-ref refs/tags/vX.Y.Z \
  --predicate-type https://slsa.dev/provenance/v1
```

`--source-ref` accepts only files that were built from the release tag. Without it,
files from a dry-run on `main` pass too.

Both commands exit 0 on success and print the verified predicate. A non-zero exit
means verification failed; do not use the artifact.

To also inspect the SBOM attestation on the source tarball, add
`--predicate-type https://cyclonedx.org/bom` to the source tarball verify
command.

---

## 6. Security gates

### Gate workflows

| Workflow | Trigger | Purpose |
|---|---|---|
| `validate.yml` | push to `main`, `release/**`; PR to `main`, `release/**`, `develop/**` | OKF conformance, schema validation, Astro build, ontology checks |
| `schema-check.yml` | push + PR to `main`, `develop/**`, `release/**` | JSON Schema 2020-12 compilation, JSON-LD parse, mirror alias consistency |
| `ci.yml` | push + PR to `main`, `release/**`, `develop/v*` | actionlint, SHA pin-check, SCA (OSV), Trivy IaC, Checkov, secrets scan, ShellCheck |
| `sast.yml` | push + PR to `main`, `release/**`, `develop/v*`; weekly schedule | CodeQL (Python + TypeScript), Semgrep |
| `scorecard.yml` | push to `main`; branch-protection changes; weekly schedule | OpenSSF Scorecard posture assessment |
| `dast.yml` | `workflow_dispatch`; weekly schedule (Tuesdays 06:23 UTC) | OWASP ZAP full scan against `https://mif-spec.dev` (opt-in, not a PR gate) |

### Required status check context naming

When registering required status checks for branch protection, use the form:

```
<caller-job-id> / <called-job-name>
```

For the reusable-workflow gates in `ci.yml`, for example:

- `actionlint / actionlint`
- `pin-check / pin-check`
- `sca / osv-scanner`

The caller job id is the key under `jobs:` in the calling workflow file; the
called job name is the `name:` field in the reusable workflow. A mismatch between
these two identifiers -- or a path filter that prevents the check from running on
a given PR -- will block all merges to that branch indefinitely.

DAST is opt-in and is not a required PR gate. Trigger it manually before a major
release:

```bash
gh workflow run dast.yml
```

---

## 7. Post-release checks

Run these mirror checks as soon as the org site's deploy publishes the merged
release-prep PR (1f step 1), and again after `release.yml` completes:

```bash
# Exact version mirror (immutable)
curl -sf https://mif-spec.dev/schema/X.Y.Z/mif.schema.json | python3 -m json.tool > /dev/null

# Moving latest alias
curl -sf https://mif-spec.dev/schema/latest/mif.schema.json | python3 -m json.tool > /dev/null

# Machine-readable catalog
curl -sf https://mif-spec.dev/schema/index.json | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['specVersion'])"
```

The catalog should report `X.Y.Z` as `specVersion`.

Confirm the release page shows all three artifacts with no errors, then close any
release-tracking issue and back-merge any remaining changes from `main` into
active development branches as needed.
