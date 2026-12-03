# Changelog: documentation convention

Released under the `doc-v*` tags, together with `machinery/documentation`. From
0.2.0 the domain's version is that package's; before it, it was the newest heading
here. Keep the two in step.

## Unreleased

- Page types sit in a folder per type by default; a repository that groups its
  pages into manuals nests the type folders in them (G-0018).
- A repository's own tighter depth limit is a policy value (`layout.depth_max`).
- `spec.md` and `INDEX.md` point to this changelog instead of naming a version.

## 0.5.1

Machinery only; the convention's text is unchanged.

- Depends on `@devloop/contracts` ^0.2.0 (provenance v2); no behaviour change (#22).

## 0.5.0

Machinery only; the convention's text is unchanged.

- The reusable `doc-audit` workflow files findings on one branch,
  `devloop/doc-audit`. While a pull request from it is open, a run reports its
  new findings and changes nothing, so a push to `main` no longer opens a second
  pull request with the same findings or overwrites triage in progress.
- It opens the pull request with an optional `token` secret instead of
  `GITHUB_TOKEN`, which cannot open one under `standards/github-settings.md`.
  Without the secret it pushes the branch and links it in the run summary.
- It files findings from the default branch only; on any other ref it reports.

## 0.4.0

Machinery only; the convention's text is unchanged.

- `detect` reads its sources and docs from the policy's `scope.modules` and
  `scope.docs_root` when `--src` and `--docs` are not given.
- A store's finding key adds the rule that fired (the evidence query), so one
  detector filing one class on one module for two reasons files two findings. A
  store written by 0.3.0 may see such a second finding filed once.

## 0.3.0

Machinery only; the convention's text is unchanged.

- `detect --store` files only findings the store does not hold yet (same class,
  module and detector, whatever their status), numbered after its highest ID, so
  a dismissed finding stays dismissed.
- The reusable `doc-audit` workflow (`.github/workflows/doc-audit.yml`) that
  consumers call at a `doc-v*` tag.

## 0.2.0

- The machinery exists (`machinery/documentation`), and the convention now says
  which detector files each class (`registry.json`).
- Two classes added to [taxonomy.md](taxonomy.md): `test_mirror_missing` (naming
  rule 6 had no class) and `circular_dependency` (with its required
  `proposed_break_point`). 19 classes, 17 filed by detectors.
- `name_content_mismatch` is filed by the naming detector (import-vs-path), not a
  judge. The doc-auditor files only `structural_ambiguity`, `doc_stale` (wrong
  content), `code_bug` and `context_bloat`.
- Every finding carries `context_acquired`, not only judge findings; `emit-finding`
  refuses one without it.
- When a name is a bucket the class is `generic_bucket`, not `opaque_name`; a bucket
  directory with unrelated contents is both `generic_bucket` and `flat_namespace`.
  Under this rule the worked example's doc-0001 (`utils.py`, filed by hand as
  `opaque_name` in 0.1.0) is a `generic_bucket`, which is what the detector files.

## 0.1.0

- The convention: [spec.md](spec.md) (doc types, coverage, triage, the `graphify`
  pre-step, `context_acquired`), [rationale.md](rationale.md),
  [taxonomy.md](taxonomy.md) (17 finding classes with their required evidence),
  [naming.md](naming.md) and [layout.md](layout.md).
- The [worked example](worked-example/): a Python ledger package with five
  findings, three fixes, before-and-after bundles with token counts, the triage
  log and its retrospective. `bundles/go-no-go.mjs` checks success criteria 5 and 6
  against the recorded bundles.
