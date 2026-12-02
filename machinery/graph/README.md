# graph

The code graph and the `graphify` retrieval API (`@devloop/graph`, tag
`graph-vX.Y.Z`). One language at iteration 1: Python, read with Python's own
`ast` module (`extractors/python_ast.py`, standard library only).

| Part | Does |
|---|---|
| `extractors/` | Symbols (modules, classes, functions, methods; stable ids `<module>.<qualname>`; public or private), typed dependency edges (`import`, `call`, `reference`), directories as nodes with `contains` edges, recent changes from `git log`, and which symbols each doc file names. |
| `graphify/` | `graphify(graph, scope, {depth, max_tokens, include, raw})` returns a `context-bundle/v1.json` bundle. Child directories are summarised, never expanded; `depth` sets how many levels. With `max_tokens` it returns summaries and sheds detail to fit; `raw` returns everything. Each node has a `summary_source` (`summary.js`). |
| `queries/` | `cycles`, `orphans`, `blast_radius`, `cohesion` (co-change), `hierarchy_conformance` (tree distance, boundary leaks), `fan_in`, `fan_out`, `unmapped`. All deterministic. |
| `actions/graphify/` | Composite action: writes a bundle for a scope in a workflow. |

```bash
node bin/cli.js graphify <root> src/ledger --depth 2 --max-tokens 4000
node bin/cli.js query hierarchy_conformance <root>
```

## summary_source

| Class | When |
|---|---|
| `name_only` | The name is descriptive (not a bucket such as `utils`, not a vague word such as `proc`) and, for a function, every parameter and the return are annotated. A directory also needs its modules to depend on one another (one connected component). |
| `docstring` | Otherwise, a docstring (or a package's `__init__` docstring) says it. |
| `derived` | Otherwise, the neighbourhood says it: a module's members, a function's callees and callers, a directory's children. |
| `inferred` | Nothing deterministic does. Marked `authoritative: false`; graphify writes no summary for it. |

Token cost is estimated as one token per four characters of the bundle's JSON.
