# Changelog: documentation convention

Released under the `doc-v*` tags. Until `machinery/documentation` has a package,
the newest version heading here is the domain's version, and the release workflow
tags `doc-vX.Y.Z` when a new one reaches main.

## 0.1.0

- The convention: [spec.md](spec.md) (doc types, coverage, triage, the `graphify`
  pre-step, `context_acquired`), [rationale.md](rationale.md),
  [taxonomy.md](taxonomy.md) (17 finding classes with their required evidence),
  [naming.md](naming.md) and [layout.md](layout.md).
- The [worked example](worked-example/): a Python ledger package with five
  findings, three fixes, before-and-after bundles with token counts, the triage
  log and its retrospective. `bundles/go-no-go.mjs` checks success criteria 5 and 6
  against the recorded bundles.
