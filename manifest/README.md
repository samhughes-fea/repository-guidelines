# Manifest

**Adopt a manifest, not individual repositories.** A consumer's `.docs-policy.yml`
names one release (`manifest: 2026-q1`) and nothing else about versions. The release
names the contracts, graph and domain versions that were tested together; the
consumer gets all of them, or none.

Why: the parts move on their own tags (`contracts-v*`, `graph-v*`, `doc-v*`), and not
every combination works. A machinery release pins the contracts by major; a domain
needs a graph that extracts what its detectors query. The manifest is the one place
where a combination is checked, so consumers never have to do that arithmetic.

## A release

`releases/<year>-q<n>.json`:

```json
{
  "release": "2026-q1",
  "status": "released",
  "components": { "contracts": "v0.1.0" },
  "notes": "what this release is for"
}
```

| Field | Meaning |
|---|---|
| `release` | The release's name; equal to the file name. |
| `status` | `draft` while it is being assembled (its versions are checked against the working tree), `released` once every version it names is tagged (they are checked against the tags). Only the newest release may be a draft. |
| `components` | Component to version: `contracts` (always), `graph`, `doc`. Each version is a tag that exists, `<component>-vX.Y.Z`. |
| `notes` | One line for humans. |

A release is never edited after it is `released`, except to fix `notes`. A fix ships
as the next release.

## Checks

`devloop-contracts check-manifest` (also part of rule 4 in `check-repo`, and run by
the `manifest-compat` workflow) checks every release:

- the name, the file name and `release` agree;
- every component is known and every version is `vX.Y.Z`;
- a released manifest's versions are tagged, and the tagged `package.json` carries
  the same version; a draft's versions match the working tree;
- every component that depends on `@devloop/contracts` accepts the contracts
  version the release pins;
- at most one draft, and only the newest.

## Upgrading

You are on `2026-q1`, which pins `contracts v0.1.0` and nothing else: you can
validate findings, policies and bundles, but there is no graph and no
documentation machinery yet.

Suppose `2026-q2` pins `contracts v0.2.0`, `graph v0.1.0` and `doc v0.2.0`. To
move:

1. Read the `2026-q2` notes and each component's CHANGELOG between the two
   versions. A contracts minor before 1.0 may break; its CHANGELOG lists each
   breaking change and the migration (see `framework/COMPATIBILITY.md`).
2. Change one line in `.docs-policy.yml`: `manifest: 2026-q2`. Run the generator's
   `sync-manifest` (Phase 6); it updates the `uses:` stubs to the new tags in one
   pull request.
3. Re-validate your findings store. Documents written against the previous schema
   major still validate as N−1 for the deprecation window.
4. Merge when the consumer's CI passes. If it does not, stay on `2026-q1`: it keeps
   working, because nothing in a released manifest changes.
