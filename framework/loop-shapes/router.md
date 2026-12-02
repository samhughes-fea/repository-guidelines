# Router

The router is the only component that dispatches work to loops. Every trigger in
the loop-shape files reaches its loop through the router; no loop enqueues another
directly.

## Properties

### Idempotent

The same event produces the same set of triggers. The router derives a trigger's key
from `(event id, loop shape, scope)` and drops a trigger whose key it has already
enqueued. Replaying a webhook, or re-running a workflow, enqueues nothing new.

### Cycle-aware

Before enqueuing loop L for scope S, the router asks whether L's declared outputs
(the files and finding subclasses its output contract names) could match L's own
trigger for S. If they could, it refuses the enqueue and files a finding against the
routing table instead. Example: `draft-and-audit` writes to `docs_root`; if a policy
also triggers `draft-and-audit` on changes to `docs_root`, the router refuses.

The check runs on declarations, not on observed history, so a cycle is refused
before it runs once.

### Sole enqueuer

Only the router writes to the work queue. A loop that needs follow-up work (the gate
routing a failure, an accepted `code_bug` needing a test) returns a routing request
to the router; it does not start the other loop.

## Routing table

A static map from `(event kind, subclass or path pattern)` to a loop shape, shipped
per domain with its machinery. Iteration 1 has one domain, so the table holds the
documentation rows only.

| Event | Condition | Loop |
|---|---|---|
| `pull_request` | changes a public symbol in `scope.modules` | `draft-and-audit` |
| `pull_request`, `merge_group` | any | `gate-and-route` |
| finding filed | subclass `doc_stale`, `summary_unavailable`, coverage gap | `draft-and-audit` |
| finding filed | `proposed_resolution: regenerate_graph` | `build-and-refresh` |
| `push` to default branch | changes extracted files | `build-and-refresh` |

## Output contract

For each event: the list of enqueued `(loop, scope, key)` triples, and the list of
refusals with their reason (`duplicate` or `cycle`). Both are logged so the
scorecard can count them.

## Failure modes

| Failure | Response |
|---|---|
| Two rows match one event | Both enqueue; keys differ by loop, so idempotence holds |
| A loop enqueues directly | Not possible by configuration: only the router holds the queue credential |
| Routing table names an unknown loop | Fails validation at load; the router does not start |
