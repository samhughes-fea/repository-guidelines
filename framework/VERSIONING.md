# Versioning

Each part of the repository releases on its own, with its own semver and its own
git tag. There is no single repository-wide version (rule 12); rule 12's check
fails on any other tag.

## Tags

| Tag | Versions | Package |
|---|---|---|
| `contracts-vX.Y.Z` | `framework/`: schemas, validators, loop shapes | `@devloop/contracts` |
| `graph-vX.Y.Z` | `machinery/graph/` | `@devloop/graph` (Phase 3) |
| `doc-vX.Y.Z` | `conventions/documentation/` and `machinery/documentation/` together | `@devloop/documentation` (Phase 5) |
| `generator-vX.Y.Z` | `generator/` and the `adopters/` templates it renders | `@devloop/generator` |
| `standard-vX.Y.Z` | The prose standard: `standards/`, `decisions/`, `sync/`, `shared/` and the shared `reusable-*.yml` workflows; versioned by the root `CHANGELOG.md` | none |
| `vX.Y.Z` | An iteration milestone only (`v0.1.0` closes iteration 1). It versions no package; consumers never pin it. | none |

A new domain adds its own prefix here and in `TAG_PATTERNS`
(`src/rules/index.js`) in the same change. Each part keeps its own changelog
beside it (`framework/`, `machinery/graph/`, `conventions/documentation/`,
`generator/`); the root `CHANGELOG.md` is the standard's.

The standard is not a package. Its version is the newest dated heading of the
root `CHANGELOG.md`, which synced files carry in their header. To release it,
merge a pull request titled `chore(release): prepare standard X.Y.Z` that dates
the `Unreleased` heading; `release.yml` then tags `standard-vX.Y.Z` on that
commit. Tool repositories still pin the shared workflows by commit SHA
([G-0013](../decisions/G-0013-pin-shared-workflows.md)); the tag names which
standard a commit belongs to.

## Two version numbers, kept apart

- **Package version** (`package.json`, the tag): semver for the code and files.
  Before 1.0, a minor may break; after 1.0, only a major may.
- **Schema version** (`x-schema-version` in each schema file, `schema_version` in
  each document): the contract. Its major is the file name (`v1.json`).

A package release may ship several schema majors (N and N−1, see
[COMPATIBILITY.md](COMPATIBILITY.md)). A schema major bump always forces at least a
package minor bump before 1.0 and a package major bump after it.

## Pinning

- Machinery pins the contracts **by major** (rule 3): `"@devloop/contracts": "^1"`.
  Before 1.0 a caret on the major alone floats across breaking minors, so the pin is
  `^0.<minor>` (for example `^0.1.0`). Anything else (`*`, `latest`, `>=`, `x`
  ranges, `||`, `file:` paths) fails the check.
- Consumers pin a **manifest release**, never a package (rule 4). See
  `manifest/` (Phase 2).

## Release gating

A tag is pushed only when, on the commit it names:

1. `ci` passes (all `framework/tests/`, and the tests of the part being released).
2. `self-check` passes: all fourteen rule checks hold.
3. For `contracts-v*`: `devloop-contracts check-compat --base <previous contracts tag>`
   reports no breaking change, or the breaking change ships as a new `v<N+1>.json`.
4. For any tag after Phase 2: `manifest-compat` passes for the manifest that will
   include it.

`.github/workflows/release.yml` does this on every push to `main`: for each
component whose `package.json` version has no tag yet, and each dated standard
version with no tag (`devloop-contracts
pending-tags`), it re-runs the gates above and creates the tag. To release, merge a
pull request that raises the version; nobody pushes tags by hand. The workflow only
creates tags: it never merges and never pushes a branch, and moving a manifest
release from `draft` to `released` stays a reviewed pull request.
