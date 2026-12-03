# Machinery

The code that checks conventions. One package per folder, each released on its own
tag (rule 12) and split-able on its own (rule 11): a package depends on another only
by its npm name, never by a path into this repository.

| Package | Tag | Depends on | Does |
|---|---|---|---|
| [graph/](graph/README.md) | `graph-vX.Y.Z` | `@devloop/contracts` | The code graph, `graphify` (context bundles with token budgets and `summary_source`), and the deterministic queries. Shared by every domain. |
| [documentation/](documentation/README.md) | `doc-vX.Y.Z` | `@devloop/contracts`, `@devloop/graph` | The documentation domain: four detectors, two judges, the judge harness and `emit-finding`. Checks [conventions/documentation](../conventions/documentation/spec.md). |

Every domain follows the same order (rule 5): its detectors run first and file most of
its findings from graph queries; a judge is called only for what no query can decide,
reads only what `graphify` surfaced (rule 13), and files nothing on its own word
(rule 7). Each domain's `registry.json` says which mechanism files each class, and the
rule-5 check holds it to at least 70% deterministic.

Deferred to iteration 2 or later: `solid`, `compute`, `commits`, `testing`. See
[ROADMAP.md](../ROADMAP.md).
