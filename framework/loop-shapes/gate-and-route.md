# Loop shape: gate-and-route

## Purpose

Decide whether a change may proceed, and send each failure to the loop that can fix
it. Gate-and-route makes no changes of its own.

Used by: every domain's pre-merge check; the correctness gates in `testing@` once it
exists (the stop rule, condition b, in [CHARTER.md](../../CHARTER.md)).

## Trigger

A pull request event or a merge-queue (`merge_group`) event, delivered by the router.

## Pre-step

`graphify(scope=<change_set>, max_tokens=<budget>)` with `kind: change_set`. The
bundle's `inbound` edges give the blast radius the gate must cover.

## Agent roles

None on the gate itself. The gate is deterministic: detectors, tests, schema
validation and policy checks. An agent may summarise the result for the pull
request, as a comment with `authoritative: false` and no effect on the verdict.

## Adjudication

The policy: `coverage.gate`, `resolution_window: pre_merge` findings still open,
and the rule checks. Block or pass is computed, never argued.

## Output contract

- A check status (pass or fail) on the pull request.
- For each failure, a finding (if none exists) and a routing request to the router,
  naming the loop that owns the subclass.

## Failure modes

| Failure | Response |
|---|---|
| Flaky check | Re-run once; a second disagreement files a finding against the check, not the change |
| Gate blocks on a `post_merge` finding | Policy bug; the gate reads `resolution_window` |
| Routing creates a cycle | Router refuses; the gate still reports fail |
