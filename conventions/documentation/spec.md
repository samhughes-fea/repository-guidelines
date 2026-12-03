# Documentation convention

Versioned with the `doc-v*` tags ([CHANGELOG.md](CHANGELOG.md)). Why each rule exists is in [rationale.md](rationale.md); the finding
classes are in [taxonomy.md](taxonomy.md); the naming and layout sub-conventions are in
[naming.md](naming.md) and [layout.md](layout.md). The [worked example](worked-example/)
applies all of it to one module.

This convention is for repositories whose code the graph substrate can extract. In
iteration 1 that means Python (`machinery/graph`, extractor `python-symbols@0.1.0`).

## 1. Doc types

A repository's documentation lives under its docs root (`docs/`). Each page is one
type; a page that needs two is two pages. The folder says the type: `docs/<type>/`
by default. A repository that groups its pages into manuals nests the type folders
in the manual that holds them (`docs/u/howto/`), and a manual that holds a single
type needs no type folder.

| Type | Folder | Answers | Names symbols |
|---|---|---|---|
| reference | `docs/reference/` | What does this symbol do, take and return? | Yes, every one it covers |
| howto | `docs/howto/` | How do I get a named task done? | The ones the task uses |
| explanation | `docs/explanation/` | Why is it built this way? | Where the reasoning is about them |
| tutorial | `docs/tutorial/` | How do I learn this from nothing? | Optional |

A page names a symbol by writing it in backticks, by its short name (`reconcile`) or
its full id (`ledger.reconcile.reconcile`). Backticks are how the graph links a doc to
the code; a name in plain text is not a reference.

## 2. Coverage

Every public symbol has a doc entry: a page of any type names it in backticks.
Public means what the extractor says it is: in Python, a module, class, function or
method whose name has no leading underscore, other than dunder methods and package
`__init__` modules.

Coverage is a deterministic query, `unmapped(graph)`. A symbol it returns is not a
finding on its own: a reference page may be missing (`doc_stale`), or the symbol may
be public by accident (a `boundary_leak` on whoever uses it, or a rename to make it
private). Triage decides which.

A symbol whose name and signature already say what it does still needs an entry; the
entry may be one line in a reference page's list. Coverage is about being findable,
not about prose length.

## 3. Triage

Every finding is triaged before it counts (rule 6). Triage sets:

- `disposition`: `accepted`, `rejected_as_noise` or `deferred`;
- `resolution_window`: `pre_merge` when the finding is in code the change touched
  and the fix is small, otherwise `post_merge`;
- `proposed_resolution`: `doc_fix`, `code_fix`, `design_note`, `test_fix`,
  `benchmark_add` or `regenerate_graph`.

A finding resolves (`status: resolved`) only through a mechanism: a merged commit
that the next graph run confirms, or a design note that a human reviewer accepted.
An agent saying it is fixed is not a resolution (rule 6). Each finding's class
decides its default resolution; see [taxonomy.md](taxonomy.md).

The worked example's [triage-log.md](worked-example/triage-log.md) is the format:
one entry per finding, class then disposition then resolution.

## 4. The graphify pre-step

Before any judge reasons about a scope, it calls `graphify` on that scope and works
from the bundle it returns (rule 13):

1. `graphify(scope, depth, max_tokens)` with the policy's budget. The default is
   depth 2 and 4000 tokens.
2. It reads only files the bundle names (`symbols[].file`, `inbound`/`outbound`,
   `tests`, `docs`). A read of any other file is refused by the bundle reader
   (`framework/src/guards/bundle-reader.js`).
3. It runs the detectors' queries first (rule 5). A judge is called only for what
   no detector can decide: `structural_ambiguity`, `code_bug` without a failing
   test, and `doc_stale` where the doc names the symbol but says the wrong thing.

If the bundle is over budget at its smallest (`budget_used > budget_max`), the
judge does not read further; it files `context_bloat` or `context_fragmentation`
for the scope and stops. A scope too big to read in budget is the finding.

If a directory in the bundle's layout is `inferred`, or `derived` because its
modules do not hang together, the judge treats the tree as unverified: see
"decorative hierarchy" in [layout.md](layout.md). It does not use the directory's
name as evidence for anything.

## 5. Evidence: `context_acquired`

Every finding carries `context_acquired`, detector or judge. The finding schema
requires it for `detected_by: judge:*`, and `emit-finding` refuses any finding
without it:

| Field | Holds |
|---|---|
| `query` | the `graphify` call, as text, with its scope, depth and budget |
| `bundle_hash` | `sha256:` of the bundle's JSON, as the bundle reader computes it |
| `tokens` | the bundle's `budget_used` |
| `summary_source` | the scope node's class, when the scope is one node |

A detector records the bundle of the finding's scope, so that a reviewer can
rebuild the same bundle and see what the detector saw. A finding whose hash matches
no bundle that can be rebuilt from the commit it names is not reproducible and is
rejected in triage.

A judge's own reasoning is never authoritative (rule 7). A judge finding is filed
on the bundle's deterministic facts (graph evidence, a measurement, a failing test)
plus, for `structural_ambiguity`, its attempted explanation and why that failed.
