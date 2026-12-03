# doc-auditor (this repository)

The documentation auditor, run on this repository by itself. The prompt is
[`machinery/documentation/judges/doc-auditor/v1.md`](../../machinery/documentation/judges/doc-auditor/v1.md),
with its tool surface in `tools.json` beside it: `graphify` and `read` of files
the bundle surfaced, nothing else (rule 13). Run it only through the judge
harness in `machinery/documentation/judges/harness.js`, which enforces the
protocol; this file does not.

- Policy: [`.docs-policy.yml`](../../.docs-policy.yml), pinned to manifest `2027-q1`.
- Findings: [`findings/`](../../findings/), written only through `emit-finding`
  (or `detect --store findings`), and triaged in [`findings/TRIAGE.md`](../../findings/TRIAGE.md).
- Run the deterministic detectors first; call the auditor only for
  `structural_ambiguity`, `code_bug` and wrong doc content (rule 5).
- The auditor is off in the policy (`agents.auditor.enabled: false`): iteration 1
  has no model adapter in CI (BACKLOG.md). Self-check runs the detectors.

## What the auditor should know here

- The graph extracts Python only. In this repository that is `scripts/`; the
  machinery itself is JavaScript and has no bundle, so the auditor cannot read
  it. Do not propose findings about `framework/`, `machinery/` or `generator/`
  code: no bundle can back them.
- `conventions/documentation/` names JavaScript query functions in prose
  (`hierarchy_conformance()`, `orphans()`). The xref detector reads these as
  symbols missing from the Python graph; they are recorded as noise
  (doc-0001, doc-0002), not stale docs.
- Everything here is public (AGENTS.md rule 1). A finding's evidence is
  committed; never quote private material into one.
