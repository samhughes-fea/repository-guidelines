# Worked example index

## documentation: the ledger package

[`conventions/documentation/worked-example/`](../conventions/documentation/worked-example/)
is a 283-line Python package with defects planted on purpose: an opaque `utils.py`,
a `misc/` bucket of four unrelated modules, a private helper reached from another
module, a flag that makes `reconcile` mean two things, and a rounding bug.

**What it proves**

- The graph substrate passes the iteration 1 go/no-go: renaming `utils.py` shrinks
  the `src/ledger` bundle (1474 → 1450 tokens, success criterion 5), and moving
  `misc/` apart turns an `inferred` directory into two `name_only` ones
  (criterion 6).
- The taxonomy can classify real defects with full evidence: five findings, three
  from detectors and two from the auditor, each tied to the bundle it came from.
- The detectors find, unaided, what the findings record by hand (the leak, the
  buckets, the flat namespace), plus missing doc entries and test mirrors.
- A consumer generated from `adopters/copier` adopts the domain by tag and gets a
  schema-valid finding from the doc audit (the generator's success test).

**What to check**

| Claim | Check |
|---|---|
| Recorded bundles are current and criteria 5 and 6 hold | `bundles/record.sh`, then `node bundles/go-no-go.mjs` (both run in `ci.yml`) |
| Findings are schema-valid and triaged | `node framework/src/cli.js validate --kind finding conventions/documentation/worked-example/findings/*.json` |
| Each finding's class, disposition and resolution | [`triage-log.md`](../conventions/documentation/worked-example/triage-log.md) |
| The detectors' output on the example | `node machinery/documentation/bin/cli.js detect conventions/documentation/worked-example --no-history` |
| A consumer adopts it end to end | `npm test --workspace generator` (the "success test") |
| What it taught us | [`RETROSPECTIVE.md`](../conventions/documentation/worked-example/RETROSPECTIVE.md) |
