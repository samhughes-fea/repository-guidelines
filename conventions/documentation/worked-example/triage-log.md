# Triage log

One entry per finding in [findings/](findings/): class, then disposition, then
resolution. Bundles and token counts are in [bundles/](bundles/); each fix is a patch
in [fixes/](fixes/) that applies to `src/` and `tests/` as committed, on its own.

The example is committed **before** its fixes, so the findings stay reproducible:
`bundles/record.sh` rebuilds every bundle from `src/` and the patches, and
`bundles/go-no-go.mjs` checks each finding's `bundle_hash` against them. Every
finding is therefore still `status: open`. In a real repository the patches would be
merged and the findings resolved by the next graph run.

| Finding | Class | Disposition | Window | Resolution |
|---|---|---|---|---|
| [doc-0001](#doc-0001) | `opaque_name` | accepted | post-merge | code fix: [01-rename-utils-to-money.patch](fixes/01-rename-utils-to-money.patch) |
| [doc-0002](#doc-0002) | `flat_namespace` | accepted | post-merge | code fix: [02-split-misc.patch](fixes/02-split-misc.patch) |
| [doc-0003](#doc-0003) | `boundary_leak` | accepted | pre-merge | code fix: [03-close-the-rounding-leak.patch](fixes/03-close-the-rounding-leak.patch) |
| [doc-0004](#doc-0004) | `structural_ambiguity` | accepted | post-merge | design note (below) |
| [doc-0005](#doc-0005) | `code_bug` | accepted | pre-merge | code-fix issue (below) |

## doc-0001

`src/ledger/utils.py`: **opaque_name → accepted → code fix.**

- **Detected by** the summary-source detector. In the `src/ledger` bundle (depth 2,
  1474 tokens) `ledger.utils` is the only module not classed `name_only`: it is
  `derived`, its summary built from its members' names. Its name is a banned bucket.
- **Why accepted:** the members are all about money in minor units. The module is
  cohesive; only the name hides it. Cheapest possible fix.
- **Resolution:** fix 01 renames it to `money.py` and updates its three importers.
  Tests pass. `ledger.money` is `name_only`, and the bundle drops to **1450 tokens
  (−24)**: the derived summary line is gone. Success criterion 5.

## doc-0002

`src/ledger/misc/`: **flat_namespace → accepted → code fix.**

- **Detected by** the summary-source detector (the directory is `inferred`: a bucket
  name over 4 modules in 4 dependency components) and `orphans()` (`misc.audit` and
  `misc.calendar` are imported by nothing).
- **Why accepted:** the four modules do four unrelated jobs. Nothing a bundle can
  say about `misc/` is true of all of it. Also a candidate for `generic_bucket`;
  filed as `flat_namespace` because the fix is a split, not a rename. Cross-ref
  doc-0001, the same naming habit one level up.
- **Resolution:** fix 02 moves `csvio.py` to `statements/`, `fx.py` to `rates/`, and
  `calendar.py` and `audit.py` to the package root as `business_calendar.py` and
  `audit_trail.py`; each new package's `__init__` says what it holds. Tests pass.
  `statements/` and `rates/` are `name_only` where `misc/` was `inferred`. Success
  criterion 6. The bundle grows to **1813 tokens (+339)**: the two lifted modules are
  now direct members of `src/ledger`, so their symbols are listed instead of being
  hidden behind one opaque directory. One of them, `audit_trail.proc`, is itself
  `inferred`: the move surfaced a `summary_unavailable` that `misc/` had hidden. It is
  not filed here (the example keeps to five findings) and is noted in the
  [retrospective](RETROSPECTIVE.md).

## doc-0003

`src/ledger/export.py`: **boundary_leak → accepted → code fix.**

- **Detected by** `hierarchy_conformance()`: `ledger.export` reaches
  `ledger.reconcile._round_totals`, a private symbol of a sibling module.
- **Why pre-merge:** the leak is where doc-0005's bug lives. A change that touches
  either module should not leave it.
- **Resolution:** fix 03 makes the helper public as `round_to_whole_units` in the
  money module (still `utils.py` in this patch, since each fix applies on its own)
  and points both callers at it. It keeps the helper's behaviour exactly: closing
  the leak and fixing the rounding are two changes with two reasons. Bundle: 1478
  tokens (+4 for the new public function).

## doc-0004

`src/ledger/reconcile.py`: **structural_ambiguity → accepted → design note.**

- **Filed by** the doc-auditor judge, from the `reconcile.py` bundle (1292 tokens).
  Its attempted explanation of `reconcile` needs "except when exporting". The
  bundle's `inbound` shows the reason: `_round_totals` has a caller in `export`, so
  rounding is an export concern living in matching.
- **Why accepted:** the finding is not about wording. `Match.total_minor` means the
  exact total or a rounded one depending on a flag the `Match` does not record. No
  doc can make that one thing.
- **Design note:** `reconcile` does matching only and always returns exact totals.
  Rounding and conversion of leftover foreign lines move to `export`, which owns the
  output format. Remove the `for_export` parameter: nothing in the package passes
  `True`, and the only call is in the tests. That follows fix 03 and makes doc-0005's fix a one-line change in
  one module. Left as a note rather than a patch because it changes a public
  signature, which a human decides.

## doc-0005

`src/ledger/export.py`: **code_bug → accepted → code-fix issue.**

- **Filed by** the doc-auditor judge while explaining `to_json`, with a measurement:
  for one matched £12.50 entry, the `total` field is 1200 pence where the matched
  total is 1250.
- **Reproduce:** `to_json(Match([(entry, line)], [], [], 1250))` returns a
  `total` of £12.00. `round(12.5)` in Python rounds half to even, so
  `_round_totals(1250)` is 1200; `round(13.5)` would give 14.
- **Why pre-merge:** the dashboard reports a wrong total.
- **Resolution:** a code-fix issue, not a patch in this example. Whether the
  dashboard should show whole units at all is a product question; the design note
  in doc-0004 moves the rounding to `export`, where that question can be answered
  in one place. The fix needs a test: there is no `tests/ledger/test_export.py`
  (see [naming.md](../naming.md), the test-mirror rule).
