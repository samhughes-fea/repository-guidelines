# Iteration 1 retrospective

What building the framework, one phase per pull request (#5 to #14 and Phase 7),
taught us. It is the input to iteration 2 ([ROADMAP.md](ROADMAP.md)). The worked
example has its own, narrower retrospective
([conventions/documentation/worked-example/RETROSPECTIVE.md](conventions/documentation/worked-example/RETROSPECTIVE.md));
this one draws on it and does not repeat it.

## Where the success criteria stand

| # | Criterion | State | Evidence |
|---|---|---|---|
| 1 | Manifest consistent, `manifest-compat` passes | Holds | `check-manifest`; releases `2026-q1`, `2026-q4`, `2027-q1` released against their tags |
| 2 | `graphify` bundle valid, within `max_tokens`, depth-2 summaries | Holds | `machinery/graph` tests |
| 3 | Naming and layout detectors emit schema-valid findings on the worked example | Holds | `machinery/documentation` tests |
| 4 | doc-auditor uses `graphify`, reads only bundle files, emits `context_acquired` | Holds, **by mock** | the judge harness tests; no model has run it (below) |
| 5 | A rename lowers `budget_used` | Holds, **small** | 1474 to 1450 tokens (1.6%), `bundles/` and `go-no-go.mjs` |
| 6 | A move upgrades `summary_source` from `inferred` to `name_only` | Holds | `misc/` to `rates/` and `statements/`, same files |
| 7 | A generated consumer adopts the doc domain by tag and runs doc-audit | Holds, **with a change** | adopts `doc-v0.3.0`, not `doc-v0.2.0`; the generator's success test runs what the workflow runs, on a local consumer |
| 8 | `self-check` files a real finding about this repository | Holds | [findings/](findings/TRIAGE.md): 12 filed, 3 accepted and resolved |
| 9 | This file covers the five points | Holds | the five sections below |

Three of these hold in a weaker form than the brief reads, and are stated as such:

- **Criterion 4.** No judge has run against a model. The harness enforces the
  protocol (graphify first, reads limited to the bundle, `context_acquired`) and a
  mock proves the harness. Whether a real model can do the audit inside those
  limits is untested. The model adapter is in BACKLOG.md.
- **Criterion 7.** `doc-v0.2.0` has no reusable workflow; it first exists at
  `doc-v0.3.0`, so a consumer adopts that. The reusable workflow has not yet run on
  GitHub for a separate consumer repository: there is none, and the generator works
  on local paths only in iteration 1. It runs in this repository's merge queue once
  a merge queue is turned on (a repository setting, which is platform-infra).
- **Criterion 8.** The real findings are about `scripts/`, the Python left from the
  sync platform, not about the framework's machinery. The graph reads Python only,
  and the machinery is JavaScript. The framework can check its own documents but
  not its own code.

## What the compatibility policy missed

[framework/COMPATIBILITY.md](framework/COMPATIBILITY.md) governs schemas:
additive-only within a major, N and N−1 accepted. It held for the schemas. Every
break we met was somewhere else:

- **Behaviour behind an unchanged schema.** `@devloop/documentation` 0.4.0 changed
  the key a findings store uses to recognise a finding it already holds (it now
  includes the rule that fired). The finding schema did not change, so
  `check-compat` passes, but a store written under 0.3.0 can see a finding filed a
  second time. The identity of a finding is a contract and belongs in `finding/v1`,
  not in `emit.js`.
- **Interfaces that are not schemas.** The reusable workflow's inputs, the CLI
  flags, and what a policy field means (`scope.modules` is a glob in the schema; the
  machinery reads only `dir/**`) are all pinned by consumers and covered by nothing.
  A consumer pins `doc-audit.yml@doc-v0.3.0`; renaming an input breaks it silently.
- **Compatible is not adoptable.** A manifest release checks that its tags exist and
  that each package's version at its tag matches. Nothing checks that a consumer
  can adopt it. `doc-v0.2.0` was a valid, tagged component that no consumer could
  call, because the workflow it is called through did not exist yet; a release
  pinning it would have passed every check. A release needs a check that it can be
  adopted (the generator's success test, run against the release) before it is
  marked released.
- **Two sources for one version.** The doc domain took its version from its
  changelog heading until it had a package, then from `package.json`. The release
  workflow handles both, but every check that reads a version has to know which
  applies when. One source from the start would have avoided it.
- **Release names.** `2026-q1` was released in December 2026, and `2027-q1` is named
  for the quarter it is adopted in. A name that is a date and is not the release's
  date will mislead. Either name releases by when they ship or drop the date.
- **The repository-wide tag.** Rule 12 is per-domain tags, and `release.yml` makes
  only those. `v0.1.0` has no mechanism; it is made by hand.

## What the worked example revealed about the taxonomy

The worked example's retrospective has the detail. Across iteration 1:

- **Detectors carry the domain.** 17 of 19 classes are filed by detectors; on this
  repository every one of the 12 findings was a detector's. Judges are left the
  findings a detector cannot see by design (`structural_ambiguity`, wrong content).
- **Missing classes appeared only when something was applied.** `test_mirror_missing`
  and `circular_dependency` were added in 0.2.0 because the worked example needed
  them, and `test_mirror_missing` then gave this repository its first real findings.
  A taxonomy written ahead of use was incomplete in exactly the cases that mattered.
- **One cause, several classes.** Fixing doc-0004 here (nothing called
  `check_links.main`, so its summary could only be inferred) made the naming
  detector file doc-0012 on the same symbol: once it had a caller, its name was
  judged instead. A fix can move a finding to another class. The taxonomy has
  `cross_refs` for one cause behind several findings, but nothing for one finding
  turning into another.
- **Noise has a shape.** Five of 12 findings here were noise, of two kinds: a
  language-blind cross-reference (`orphans()` in prose read as a Python symbol), and
  `main`. Both are detector bugs, not taxonomy bugs, but the taxonomy has no way to
  say "this class does not apply to entry points".
- **Triage reasons have nowhere to go.** `disposition` records the outcome; the
  reason and who decided are not in the schema, so they live in
  [findings/TRIAGE.md](findings/TRIAGE.md). That is a second record that can drift.

## Which loop shapes proved under-specified

- **The router does not exist.** Every loop shape says it is reached through the
  router, and the router's idempotence key is `(event, loop shape, scope)`. Nothing
  implements it: each workflow is wired to its own events. The idempotence that
  mattered in practice was a different one, at the level of findings (the store
  key), which the router document does not mention.
- **draft-and-audit has no drafter.** The documentation loop is
  detect, file, triage by hand. The drafting agent and the adversarial auditor are
  specified and not built; nothing in iteration 1 needed them to reach the success
  criteria, which says the criteria test the substrate more than the loop.
- **Triage is outside every loop.** Rule 6 says mechanisms adjudicate, and they do
  for resolution (`resolved_by` is a detector that no longer files the finding). But
  the step between "filed" and "resolved", where a person accepts, defers or
  dismisses, is in no loop shape: not its trigger, not its record, not its deadline.
- **gate-and-route did not say what a gate fails on.** `self-check` now fails on a
  finding `findings/` does not record. That rule (file and triage in the same pull
  request) is a gate policy the loop shape should have stated; it was invented here.
- **build-and-refresh did not say what to do with a consumer's edits.** The
  generator needed generated regions and a `conflict` outcome. The loop shape
  assumes the derived artefact is wholly derived.

## What the graph substrate revealed about `summary_source`

- **It measures what the graph knows, not what the code says.** `check_links.main`
  went from `inferred` to `derived` when a test started calling it. A test is a
  caller, so test coverage raises a symbol's summary class. That is useful (the
  graph learns from tests) but it couples the documentation domain to testing in a
  way neither domain states.
- **`inferred` is cheap because it is empty.** The worked example's move raised a
  bundle from 1474 to 1813 tokens because the bundle started saying true things.
  `budget_used` has to be read with the share of non-authoritative nodes, never
  alone.
- **The rename saving is real and small.** 24 tokens of 1474. The value of a good
  name is the class (`name_only` needs no prose that can go stale), not the tokens.
- **A language it cannot read is invisible, not unknown.** The JavaScript machinery
  has no nodes at all, so it has no `summary_source`, so no detector files
  `summary_unavailable` about it. The substrate cannot tell "nothing to say" from
  "cannot see". A bundle should record what it could not extract.
- **Prose is not code.** xref treats `name()` in a document as a symbol of the
  graph's one language. Documents that discuss another language's functions are
  filed as stale.

## What iteration 2 should reorder

1. **A second extractor (JavaScript) before a second domain.** A framework that
   cannot audit its own code is the clearest gap iteration 1 leaves. It also tests
   whether the graph's schema is really language-neutral.
2. **The consumer path in the same phase as the machinery.** The reusable workflow
   came a phase after the machinery, so the first doc release could not be adopted.
   A domain's release should include how a consumer calls it, tested by the
   generator, before the release is marked released.
3. **Dogfood from the first machinery commit.** Rule 14 is "dogfood from the first
   commit", but the detectors first ran on this repository in the last phase, and
   found untested scripts that had been here the whole time. Run each detector on
   this repository in the pull request that adds it.
4. **Put finding identity and triage in the contract first.** The store key, the
   disposition reason and who triaged belong in `finding/v1` (additively) before
   more stores exist in consumers.
5. **A model adapter before more judges.** Every judge so far is proven by mock.
   One real run of the doc-auditor, with its cost recorded, should come before a
   second domain's judges are written.
