# Loop shape: draft-and-audit

## Purpose

Keep a written artefact (documentation, a design note, a docstring) true to the code
it describes. One agent drafts; another, adversarial, audits the draft against the
code; deterministic checks decide what stands.

Used by: `documentation` (iteration 1).

## Trigger

Enqueued by the [router](router.md) only:

- a pull request changes a public symbol inside a policy `scope.modules` entry;
- a detector files `doc_stale`, `summary_unavailable` or a coverage gap;
- a scheduled review per the policy's `iteration.review_cadence`.

## Pre-step

`graphify(scope=<module>, max_tokens=<context.budget_tokens or the domain override>)`.
If the bundle's `budget_used` exceeds `budget_max`, the loop files `context_bloat`
and stops; it does not draft against a partial picture.

## Agent roles

| Role | Does | Tools |
|---|---|---|
| Drafter (archivist) | Writes or updates the doc entry for each symbol the bundle lists. | `graphify`, `read(file_in_bundle)`, write to `scope.docs_root` |
| Auditor | Tries to explain the module from the draft and the bundle; files a finding wherever it cannot. | `graphify`, `read(file_in_bundle)` only |

The two run as separate sessions with separate prompts; the auditor never sees the
drafter's reasoning, only its output.

## Adjudication

Mechanisms decide, not the auditor:

- the coverage detector confirms every public symbol in the bundle has an entry;
- the xref detector confirms every symbol the draft names resolves in the graph;
- a human triages judge findings (`disposition`); `assert-disposition` refuses an
  accepted judge finding without mechanism evidence.

## Output contract

- A pull request (never a merge) with the doc changes, and a provenance record
  valid against `provenance/v2.json` naming the drafter's prompt version. The
  pull request and its commits name no agent as author
  ([authorship](../../standards/commits.md#authorship)).
- Zero or more findings valid against `finding/v1.json`, each with
  `context_acquired`, stored in the policy's `conventions.findings_store`.

## Failure modes

| Failure | Detected by | Response |
|---|---|---|
| Draft invents behaviour | xref broken reference; auditor `doc_stale` | Finding; draft is not merged |
| Auditor rationalises vague prose | `structural_ambiguity` absent where cohesion is low | Scorecard `revert_rate`; prompt revision |
| Bundle too large to reason about | `budget_used > budget_max` | `context_bloat`, stop |
| Module too spread to fit any budget | Narrower graphify calls still exceed | `context_fragmentation` |
| Draft and audit loop on each other | Router cycle check | Router refuses the re-enqueue |
