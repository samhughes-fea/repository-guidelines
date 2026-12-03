# documentation

The documentation domain's machinery (`@devloop/documentation`, tag `doc-vX.Y.Z`): the
detectors, the judges and `emit-finding` that check a repository against
[the documentation convention](../../conventions/documentation/spec.md). It depends on
`@devloop/graph` for every structural fact and on `@devloop/contracts` for the finding
schema and the judge's bundle reader. It imports nothing else from this repository
(rule 11).

| Part | Does |
|---|---|
| `detectors/coverage/` | Public symbols no doc names in backticks: `doc_stale` per module, under the policy's `coverage` gate and threshold. |
| `detectors/xref/` | Backticked references in docs that name a symbol that does not exist: `doc_stale` per doc. |
| `detectors/naming/` | Path lint (banned and vague names, segment count, test mirror), the `name_only` contract, import-vs-path (`name_content_mismatch`), symbol count per file (`generic_bucket` candidate), and the growth signal. |
| `detectors/layout/` | Graph queries only: boundary leaks, cycles, flat and decorative directories, orphans, co-change cohesion, fanout, depth, bundle bloat and fragmentation. |
| `judges/doc-auditor/` | The adversarial auditor prompt (`v1.md`, with the graphify protocol verbatim) and its tool surface (`tools.json`). Files only `structural_ambiguity`, `doc_stale` (wrong content), `code_bug` and `context_bloat`. |
| `judges/name-proposer/` | Proposes renames only, for naming findings. Files nothing. |
| `judges/harness.js` | Runs a judge with an injected model: builds the tool surface from `tools.json` (graphify plus a `read` that refuses unsurfaced files), runs protocol steps 1 and 3 itself, adds `context_acquired` from the calls actually made, and refuses output that breaks the protocol. |
| `emit.js`, `actions/emit-finding/` | Validate findings against `finding/v1.json` and write them to a store, all or nothing. Refuses a finding without `context_acquired`, `structural_ambiguity` without `attempted_explanation` and `why_it_failed`, `circular_dependency` without `proposed_break_point`, and an ID already in the store with different content. |
| `registry.json` | Which mechanism files each class. 17 of 19 classes are detected deterministically (rule 5 asks for 70%). |

```bash
node bin/cli.js detect <root> --policy .docs-policy.yml --store .docs-findings
node bin/cli.js emit-finding finding.json --store .docs-findings
```

Detectors read the sources in the policy's `scope.modules` (a `dir/**` entry reads
`dir`) and the docs under `scope.docs_root`, unless `--src` or `--docs` say otherwise.
They file findings untriaged and numbered from `--first-id`; triage is a human's
(rule 6). With `--store`, a run keeps only findings the store does not hold yet (same
class, module, detector and rule, whatever their status) and numbers them after the
store's highest ID, so a finding triaged as noise is not filed again. Consumers run it through
the reusable [`doc-audit`](../../.github/workflows/doc-audit.yml) workflow. Every finding carries `context_acquired`: the `graphify` call on its scope,
so a reviewer can rebuild the bundle it came from.

## Policy

Thresholds come from the consumer's `.docs-policy.yml` (`policy/v1.json`): coverage
gate and threshold, banned names, path segments, test mirror, depth, fanout, the
`summary_source` minimum and the token budget. Three thresholds are not in the policy
schema yet and are fixed in `policy.js`, stated in each finding's evidence: co-change
cohesion 0.2, 12 files per module bundle, 10 public symbols per file.

## Judges and models

The harness takes any object with `async run({ prompt, scope, bundle, budget, tools })`.
No model adapter ships in this package: the consumer workflow supplies one (Phase 6),
and the tests use a mock to prove the protocol holds whatever the model does.
