# Rationale

Why each rule in this convention exists, and the failure it is there to catch. Each
is grounded in what happened in the [worked example](worked-example/), a 283-line
ledger reconciliation package, and its five findings. Numbers are from the recorded
bundles in [worked-example/bundles/](worked-example/bundles/).

## The graphify pre-step (spec §4)

**Fails without it:** a judge reads whatever files it guesses are relevant, and two
runs on the same code read different files and file different findings.

**In the example:** `reconcile.py` imports from `misc/csvio.py` and `misc/fx.py`,
and `export.py` reaches into `reconcile._round_totals`. A reader starting from
`reconcile.py` and following its imports never opens `export.py`, so never sees that
the rounding helper has a second caller. The `reconcile.py` bundle (1292 tokens)
lists that caller in `inbound` before any file is read. doc-0004's
`why_it_failed` rests on exactly that edge.

## `context_acquired` (spec §5)

**Fails without it:** a finding cannot be reproduced, so it cannot be adjudicated by a
mechanism (rule 6). "The judge saw something" is not evidence.

**In the example:** every finding names the bundle it came from by hash, and
`bundles/go-no-go.mjs` checks each hash against a recorded bundle in CI. If the
extractor or the example changes, the check fails until the findings are re-filed
against the new bundles.

## Coverage: every public symbol has a doc entry (spec §2)

**Fails without it:** a public symbol nobody documented is either used and
unexplained, or public by accident.

**In the example:** the reference docs cover `accounts` and `reconcile` only.
`unmapped` lists the rest of the public surface, including `export.to_json`, the
function with the rounding bug. The same gap shows in the tests: there is no
`tests/ledger/test_export.py`, so nothing asserted what `to_json` returns, and
doc-0005 was found by reading, not by a failing test.

## The `name_only` contract (naming.md)

**Fails without it:** every node in a bundle needs prose to explain it, the prose
goes stale, and an agent cannot tell a stale explanation from a current one.

**In the example:** `utils.py` was classed `derived`: its summary was built from its
members' names (`to_minor_units, from_minor_units, round_half_even, format_money,
parse_signed`). The module was fine; its name was not. Renaming it `money.py`
(fix 01) made it `name_only`, and the `src/ledger` bundle went from 1474 to 1450
tokens with nothing else changed. That is success criterion 5.

## Banned buckets (naming.md rule 2)

**Fails without it:** a bucket attracts unrelated code, because any helper "fits".

**In the example:** `misc/` held a CSV statement parser, a currency converter, a
business-day calendar and an audit-record builder: four modules, four dependency
components, two of them imported by nothing (doc-0002). The bucket was classed
`inferred`, so the bundle could say nothing about it. Moving its modules to
`statements/`, `rates/`, `business_calendar.py` and `audit_trail.py` (fix 02) made
both new directories `name_only`. That is success criterion 6.

## No private reach-through (layout.md rule 5)

**Fails without it:** the private helper's behaviour becomes another module's
contract without anyone deciding so, and changing it breaks a caller that its
owner's tests do not cover.

**In the example:** `export.to_json` called `reconcile._round_totals` (doc-0003,
found by `hierarchy_conformance`). That helper rounds half to even, so the export
reported a matched £12.50 as £12.00 (doc-0005). The leak was where the bug lived,
and the owner's tests could not have caught it.

## Structural ambiguity as a finding (taxonomy.md)

**Fails without it:** a design smell is reported as a doc problem ("document the
flag better"), and the doc ends up explaining an exception instead of removing it.

**In the example:** `reconcile(..., for_export=True)` rounds the total and converts
leftover lines. The judge's attempted explanation needed "except when exporting",
and `Match.total_minor` means two different things depending on a flag the `Match`
does not record (doc-0004). No doc fix helps; the resolution is a design note that
moves presentation into `export`.

## Decorative hierarchy is safety-critical (layout.md)

**Fails without it:** an agent trusts a tidy tree, skips modules the tree files
elsewhere, and writes findings that cite the tree as evidence.

**In the example:** put the example's currency converter and audit-record builder in
a directory called `billing/` and the tree reads as one tidy boundary. Their imports
say otherwise: the two modules share nothing. The classifier gives that directory
`derived` (a list of its contents), not `name_only`, so a bundle never vouches for
the name. Move the audit module out and the same name over one module is
`name_only`. Both cases are a test in `machinery/graph/tests/graphify.test.js`.

## Depth and fanout bounds (layout.md rules 2 and 3)

**Fails without it:** a flat tree gives an agent no subtrees to skip; a deep or
fragmented one makes it walk many levels to reach one module.

**In the example:** splitting `misc/` produced two directories that hold one module
each (`rates/fx.py`, `statements/csvio.py`), which is `over_partitioning` by the
fanout rule. That was accepted for the example, because each directory is named for
a family that will grow, but the rule caught a real cost of the fix: the move
raised the `src/ledger` bundle from 1474 to 1813 tokens, because the modules lifted
to the package root are now its direct members. See the
[retrospective](worked-example/RETROSPECTIVE.md).
