# Worked example retrospective

What applying the documentation convention to one 283-line Python package taught us.
Inputs: the five [findings](findings/), the [triage log](triage-log.md) and the
recorded [bundles](bundles/). This feeds the repository's iteration 1
retrospective (Phase 7).

## What the taxonomy got right

- **Detectors carried most of it.** Three of five findings (`opaque_name`,
  `flat_namespace`, `boundary_leak`) came from deterministic queries, with no judge.
  That is 60% of findings, under the 70% target of rule 5 for domain logic, but the
  two judge findings were the two a detector cannot see by design.
- **`structural_ambiguity` earned its place.** doc-0004 is the most useful finding in
  the set, and it would have been filed as "document the `for_export` flag" under a
  plain `doc_stale` class. Requiring `attempted_explanation` and `why_it_failed`
  forced the real statement: `Match.total_minor` means two things.
- **`cross_refs` showed one cause behind three findings.** The leak (doc-0003), the
  ambiguity (doc-0004) and the bug (doc-0005) are one design mistake: export logic
  living in matching. Triage handled them together because the links said so.

## What the taxonomy got wrong

- **`flat_namespace` and `generic_bucket` overlap.** `misc/` is both: a banned name
  and unrelated contents. The taxonomy does not say which to file. The triage rule we
  used (file by the fix: rename is `generic_bucket`, split is `flat_namespace`)
  should be written into [taxonomy.md](../taxonomy.md) or the classes merged.
- **`code_bug` has no deterministic route in this domain.** doc-0005 came from a judge
  reading `to_json`. The measurement makes it checkable, but nothing in the
  documentation machinery would have found it without a judge. It belongs to a
  testing domain (deferred); until then the doc auditor will keep finding bugs it has
  no detector for.
- **No class for a missing test mirror.** `export.py` has no test file, and that is
  why the bug survived. Naming rule 6 requires the mirror, but no class files its
  absence. Candidate: `test_mirror_missing`, a detector over the graph's test edges.

## What the naming and layout contracts missed

- **Moving code surfaces hidden problems.** Splitting `misc/` lifted `audit_trail.py`
  to the package root, and its `proc` function, which no bundle had shown while it
  sat in an `inferred` directory, is itself `inferred`. A bucket hides its contents'
  names from the bundle, so their findings appear only after the bucket is fixed.
  Expect a second round of naming findings after every bucket split.
- **The fanout rule fights the fix it recommends.** The split produced `rates/` and
  `statements/` with one module each: `over_partitioning` by layout rule 3. We
  accepted it because each is a family that will grow, but the convention gives no
  way to say so other than `rejected_as_noise`. A directory should be able to
  declare "one module, on purpose" in its `__init__` docstring.
- **Depth 3–5 does not fit a small package.** The whole example is depth 2–3. The
  rule is about large trees; it should say it applies above a size.

## What the retrieval reframe revealed

- **Criterion 5 holds, and it is small.** The rename saved 24 of 1474 tokens (1.6%).
  Good names save a summary line per node; the saving is real but linear. The value
  is less the tokens than the class: `name_only` needs no prose that can go stale.
- **Criterion 6 holds, and it costs tokens.** The move took `misc/` from `inferred`
  to two `name_only` directories, and the `src/ledger` bundle went from 1474 to 1813
  tokens. The bundle was small before because it said nothing about four modules; it
  is larger after because it now says true things about them. A lower
  `budget_used` is not always better: an `inferred` node is cheap because it is
  empty. Token count should be read alongside the share of `authoritative: false`
  nodes, never alone.
- **The `inbound` list is the most valuable part of a bundle.** The judge's key fact
  for doc-0004, the second caller of `_round_totals`, is an inbound edge, not a
  symbol in the scope. Shedding drops `reference` and `call` edges (levels 3 and 4)
  before it drops any public symbol; for a judge looking for design problems that order may be wrong.
- **Recorded bundles make findings reproducible.** Because each finding names its
  bundle by hash and CI rebuilds the bundles, a change to the extractor shows up as
  stale findings rather than silently different ones.
