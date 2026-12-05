# Changelog: graph

`@devloop/graph`, released under `graph-v*` tags
([framework/VERSIONING.md](../../framework/VERSIONING.md)). Each line ends with
its pull request.

## 0.1.2

- The Python extractor reads a source file that starts with a byte-order mark,
  as Python does, instead of stopping the whole extraction on it.

## 0.1.1

- Depends on `@devloop/contracts` ^0.2.0 (provenance v2); no behaviour change (#22).

## 0.1.0

- Python extractors (symbols, typed dependency edges, directories, git history,
  doc index), `graphify` with depth, token budgets and `summary_source`, the
  deterministic queries, the `graphify` composite action, and its tests. The
  worked example's Python module (`conventions/documentation/worked-example/src/`)
  it is tested against. A root `package.json` makes the packages npm workspaces
  (#8).
