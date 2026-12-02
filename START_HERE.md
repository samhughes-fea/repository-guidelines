# repository-guidelines — Starting Prompt v0.1.0

> Save as `START_HERE.md` in the root of the `repository-guidelines` repo.

---

You are building a repository called **`repository-guidelines`**. It is an internal developer platform whose job is to define, enforce, and measure engineering-practice conventions for other repositories. Read this entire prompt before writing any code, and re-read the relevant section before each phase.

## Mission

The repo makes engineering judgment **executable, versioned, and measurable**. It does this by defining a fixed set of convention domains — each an instrument for one dimension of code health — and providing the contracts, machinery, and adoption tooling needed to run them as agentic loops.

The framework's central pattern, applied per domain:

> **Pick a dimension of code health → build an instrument that makes it visible → build a loop that improves it → measure whether the loop works.**

Iteration 1 builds the **contracts** (the keystone), the **graph substrate** with the `graphify` retrieval API (without which agents pay full price to learn nothing), one **complete domain slice** (`documentation`, including its naming and layout sub-conventions), the **manifest** that makes version pinning tractable, the **generator** that scaffolds consumers, and the **dogfood** workflow that runs the framework on itself. Nothing else.

## Repository tree

Build exactly this structure. Every directory listed is required at `v0.1.0` unless marked deferred.

```text
repository-guidelines/
├── README.md                          # one paragraph + link to adopters/
├── CHARTER.md                         # scope fence, stop rule, split triggers
├── START_HERE.md                      # this prompt, saved verbatim
├── ROADMAP.md                         # iteration 1 → N+1, explicit
├── BACKLOG.md                         # tempting extensions, deliberately not built
├── .docs-policy.yml                   # this repo's own policy (dogfood)
├── findings/                          # this repo's own findings store (dogfood)
│
├── framework/
│   ├── schemas/
│   │   ├── finding/v1.json
│   │   ├── policy/v1.json
│   │   ├── provenance/v1.json
│   │   ├── scorecard/v1.json
│   │   └── context-bundle/v1.json
│   ├── loop-shapes/
│   │   ├── draft-and-audit.md
│   │   ├── hypothesise-and-measure.md
│   │   ├── spec-and-mutate.md
│   │   ├── gate-and-route.md
│   │   ├── build-and-refresh.md
│   │   └── router.md
│   ├── COMPATIBILITY.md
│   ├── VERSIONING.md
│   ├── src/validators/
│   ├── tests/
│   └── package.json
│
├── conventions/
│   ├── INDEX.md
│   └── documentation/
│       ├── spec.md
│       ├── rationale.md
│       ├── taxonomy.md
│       ├── naming.md
│       ├── layout.md
│       ├── worked-example/
│       │   ├── src/
│       │   ├── findings/
│       │   ├── bundles/
│       │   ├── triage-log.md
│       │   └── RETROSPECTIVE.md
│       └── CHANGELOG.md
│
├── machinery/
│   ├── INDEX.md
│   ├── graph/
│   │   ├── extractors/
│   │   ├── graphify/
│   │   ├── queries/
│   │   ├── actions/graphify/
│   │   ├── package.json
│   │   └── tests/
│   └── documentation/
│       ├── detectors/coverage/
│       ├── detectors/xref/
│       ├── detectors/naming/
│       ├── detectors/layout/
│       ├── judges/doc-auditor/v1.md
│       ├── judges/name-proposer/v1.md
│       ├── actions/emit-finding/
│       ├── package.json
│       └── tests/
│
├── manifest/
│   ├── releases/2026-q1.json
│   └── README.md
│
├── adopters/
│   ├── copier/
│   ├── templates/.docs-policy.yml
│   ├── templates/.github/agents/
│   └── templates/.github/workflows/
│
├── generator/
│   ├── src/
│   └── package.json
│
├── examples/
│   └── worked-example-index.md
│
├── out-of-scope/
│   └── platform-infra.md
│
└── .github/
├── workflows/
│   ├── ci.yml
│   ├── self-check.yml
│   ├── doc-audit.yml
│   ├── manifest-compat.yml
│   └── release.yml
├── agents/
├── CODEOWNERS
├── PULL_REQUEST_TEMPLATE.md
└── ISSUE_TEMPLATE/
```

**Deferred, do not build:** `conventions/{solid,compute,commits,testing,security}`, `machinery/{solid,compute,commits,testing}`, additional judges, type/dataflow/semantic graph tiers, additional consumer templates. Anything you feel tempted to add goes into `BACKLOG.md`.

## Non-negotiable rules

These govern every artifact. Each has a corresponding test you will write. Violating any of these means the repo is not `v0.1.0`.

1. **Additive-only schema changes.** New fields are optional with defaults. Breaking changes require `v(N+1)/` in a new subdirectory, with a deprecation window. Never mutate a published schema in place.
2. **Every finding carries `schema_version`.** Validators accept version N and N−1.
3. **Machinery pins contracts by major.** `@devloop/contracts@^1`. No floating.
4. **Consumers pin a manifest version, not individual repos.** `manifest/releases/*.json` is the tested coherent set.
5. **Detectors before judges.** Each domain's deterministic detection must be exhausted before invoking an LLM. Aim for ≥70% of domain logic being deterministic.
6. **Agents propose; mechanisms adjudicate.** No finding resolves via an LLM assertion alone.
7. **No LLM-derived authority.** Semantic annotations carry `authoritative: false` and cannot file findings.
8. **Never auto-merge.** All generated PRs are human-reviewed. The generator does not push to default branches.
9. **`platform-infra` is out of scope.** Do not scaffold rulesets, environments, OIDC, or org-level config. Document the boundary in `out-of-scope/platform-infra.md` and stop.
10. **Consumer-side artifacts are generated, not hosted.** `adopters/` ships templates; `.github/agents/*.md` and `uses:` stubs live in consumers.
11. **Every top-level directory is `git subtree split`-able.** Enforce by import-lint: `machinery/x` may not import from `machinery/y` or `conventions/y`.
12. **Per-domain git tags.** `contracts-v*`, `doc-v*`. Not a single repo-wide version.
13. **Agents read only bundle-surfaced files.** The judge's tool surface is `graphify` + `read(file_in_bundle)`. No speculative file reads.
14. **Dogfood from the first commit.** `self-check.yml` runs the framework on itself and findings land in `findings/`.

## Iteration 1 scope — build in this order

### Phase 1 — Charter and contracts

**Deliverables:** `README.md`, `CHARTER.md`, `START_HERE.md` (this prompt), `ROADMAP.md`, `BACKLOG.md`, `framework/`.

`CHARTER.md` must state:

- What this repo is: framework + conventions + machinery + manifest + generator + adopters.
- What this repo is not: operational substrate (`platform-infra`), consumer-side artifacts (generated), findings from other repos, dashboards.
- **The stop rule** verbatim:
  > No new domain until (a) all consumers query `graph@` instead of extracting, (b) all correctness gates route through `testing@`, (c) the scorecard has produced at least one data-backed decision, and (d) one real project has completed a full module iteration across all six domains.
- **Split triggers:** split `framework/` into `devloop-contracts` when adopted outside your org without the conventions; split `machinery-<domain>` when a domain needs a release cadence >3× different from the rest; split `conventions-<domain>` when a domain gains a distinct owner.
- The boundary with `platform-infra`.

**Schemas** (`framework/schemas/`):

`finding/v1.json` — every field:

- `schema_version` (required)
- `finding_id`, `module`, `domain`, `subclass`
- `detected_by` (`detector:*` | `judge:*`), `agent` (`role`, `prompt_version`, `run_id`), `session_id`
- `disposition` (`accepted` | `rejected_as_noise` | `deferred`)
- `resolution_window` (`pre_merge` | `post_merge`)
- `evidence`: per-domain block — `graph_evidence` (`query`, `result`, `extractor`, `authoritative`), `mutation_evidence`, `measurement`, `attempted_explanation` + `why_it_failed` (for `structural_ambiguity`), `event_ref`, `artifact_ref`
- `context_acquired`: `{query, bundle_hash, tokens, summary_source}`
- `proposed_resolution` (`doc_fix` | `code_fix` | `design_note` | `test_fix` | `benchmark_add` | `regenerate_graph`)
- `proposed_break_point` (required for `circular_dependency`)
- `cross_refs` (array of finding IDs)
- `status`, `resolved_by`, `severity`

`policy/v1.json` — per-consumer config: `manifest` pin, `scope` (modules, `docs_root`, `excluded`), `agents` (`archivist`, `sync`, `auditor` with enabled flags), `coverage` (gate, threshold, tools), `naming` (path_segments, forbid list, allow_qualified, test_mirror, findings auto-triage), `layout` (depth_min, depth_max, fanout, mirror_required), `graph` (summary_source requirements, budget exclude/flag opaque, `depth` default), `context` (budget_tokens, domain_overrides, `graphify_required`, `cost_per_finding_target`), `conventions` (`findings_store`, `design_note_required_for`), `iteration` (`module_done_when`, `review_cadence`).

`provenance/v1.json` — authorship tags (`co-authored-by`, `assisted-by`, `generated-by`, `reviewed-by`, format `{agent}@{version}`), prompt versions map, session ID, commit SHA.

`scorecard/v1.json` — per-domain: `findings_total`, `disposition_breakdown`, `revert_rate`, `finding_resolution_rate`, `detector_yield` (findings / detector), `cost_per_finding`, `mutation_escape_rate`, `prompt_version` attribution.

`context-bundle/v1.json` — `scope`, `kind` (`module` | `directory` | `symbol` | `pr` | `change_set`), `symbols`, `inbound`, `outbound`, `tests`, `docs`, `recent`, `hot_path`, `layout` (`depth`, `children`, `cohesion`, `external_fan_in`, `external_fan_out`), `budget_used`, `budget_max`, `summary_source` per node (`name_only` | `docstring` | `derived` | `inferred`).

**Loop shapes** (`framework/loop-shapes/`) — one markdown per shape, each specifying: purpose, trigger, pre-step (always: `graphify(scope, max_tokens)`), agent roles, adjudication mechanism, output contract, failure modes. The five shapes are `draft-and-audit`, `hypothesise-and-measure`, `spec-and-mutate`, `gate-and-route`, `build-and-refresh`. `router.md` specifies: idempotent (same event → same triggers), cycle-aware (refuse enqueuing a loop whose output would re-trigger itself), sole-enqueuer (only the Router dispatches work to other loops).

**`framework/COMPATIBILITY.md`** — additive-only policy, N/N−1 acceptance, deprecation timeline, migration procedure.

**`framework/VERSIONING.md`** — per-domain semver, tag convention (`contracts-v1.0.0`, `doc-v0.1.0`), release workflow gating.

**Validators** (`framework/src/validators/`) — JSON Schema validators for all 5 schemas; a CLI with `validate`, `check-compat`, `assert-disposition`. **Tests** (`framework/tests/`) — at minimum: round-trip validate of example findings, rejection of unknown `schema_version`, N−1 acceptance, additive-only enforcement (a schema change that removes a field must fail), plus one failing test per non-negotiable rule above.

**Tag `contracts-v0.1.0` when Phase 1 is complete.**

### Phase 2 — Manifest and compat CI

**Deliverables:** `manifest/`, `.github/workflows/manifest-compat.yml`.

`manifest/releases/2026-q1.json` — pins `{contracts: "v0.1.0"}` initially; will extend as domains ship.

`manifest/README.md` — "adopt a manifest, not individual repos"; the upgrade story ("you're on `2026-q1`, here's what changes in `2026-q2`").

`.github/workflows/manifest-compat.yml` — runs on PRs touching more than one top-level directory. Validates: schema round-trips, cross-domain compatibility (machinery emits findings that contracts validate), worked-example passes, manifest is internally consistent.

### Phase 3 — Graph substrate (`machinery/graph/`)

**Deliverable:** a small but *real* graph substrate for one language (pick the one used in the worked example). Not a stub.

`extractors/` — symbols (modules, classes, functions, public/private, stable symbol IDs), dependencies (imports, calls, references — typed edges), directories (as first-class nodes with parent/child edges), recent-changes (join with `git log`).

`graphify/` — the retrieval API. Signature: `graphify(scope, depth=1, max_tokens, include=['symbols','deps','dirs','changes'])` → returns a bundle valid against `context-bundle/v1.json`. Must support:

- Depth-recursive summarization (subtree summaries at `depth>1` — this is what makes it scale past ~50 files).
- Token budgeting: return a summary when `max_tokens` is set; raw on request.
- `summary_source` classification per node: `name_only` (name + signature is enough) → `docstring` → `derived` (name + sig + neighborhood) → `inferred` (LLM guess, flag it).

`queries/` — deterministic graph queries: `cycles`, `orphans`, `blast_radius`, `cohesion` (co-change correlation), `hierarchy_conformance` (tree distance of import edges), `fan_in` / `fan_out` per node, `unmapped` (nodes with no docs).

`actions/graphify/` — composite action wrapping the API for workflow use.

**Tests:** extractors produce expected graphs for the worked example; `graphify` respects `max_tokens`; `depth=2` returns aggregated subtree summaries with `cohesion` computed; queries return expected results.

**Tag `graph-v0.1.0`.**

### Phase 4 — Documentation convention

**Deliverables:** `conventions/INDEX.md`, `conventions/documentation/*`.

`spec.md` — the documentation convention: doc types (reference, howto, explanation, tutorial), coverage rules (every public symbol has a doc entry), triage taxonomy, the `graphify` pre-step requirement, the `context_acquired` evidence requirement.

`rationale.md` — why each rule exists, what it's designed to detect. Grounded in *specific* failure modes observed in the worked example, not generic style-guide claims.

`taxonomy.md` — the finding subclasses with required evidence per subclass:

- `doc_stale`, `code_bug` — standard.
- `structural_ambiguity` — requires `attempted_explanation` + `why_it_failed`. This is the architectural smell report.
- `context_bloat` — bundle exceeded budget without complexity justification.
- `context_fragmentation` — module requires more files than budget allows to understand; SRP smell.
- `opaque_name`, `generic_bucket`, `name_content_mismatch`, `summary_unavailable` — naming.
- `decorative_hierarchy`, `boundary_leak`, `flat_namespace`, `orphan_directory`, `directory_cohesion`, `imbalanced_fanout`, `over_partitioning`, `deep_nesting` — layout.

`naming.md` — the naming sub-convention: path segments meaningful (≥3), banned buckets (`utils`, `helpers`, `common`, `misc`, `core`, `base`, `shared`, `lib`, `types` unless qualified), file primary-symbol nameability, test-mirror requirement, **the contract that a graph node's summary must be derivable from `name + type signature` alone** — `summary_unavailable` is the finding when it isn't.

`layout.md` — the tree-as-claim sub-convention: every directory asserts a boundary; depth 3–5; fanout 3–15; public surface declared via `__init__.py` / `index.ts`; **`decorative_hierarchy` is safety-critical** — an agent given a bundle with a clean-looking tree trusts it, so a lying tree produces *confidently wrong findings*. Fix or annotate the tree *before* trusting its summaries.

`worked-example/` — a real 200–500 line module (Python or TypeScript; pick one and commit to it). Must include:

- `src/` — the module, with at least: one `utils.py`-style opaque file (to be renamed), one flat directory (to be restructured), one boundary leak, one `structural_ambiguity` candidate.
- `findings/` — 3–5 classified findings, schema-valid, with full evidence.
- `bundles/` — recorded `graphify` output before and after each fix, **with token counts**.
- `triage-log.md` — one entry per finding: class → disposition → resolution (doc-fix, code-fix issue, design-note).
- `RETROSPECTIVE.md` — what the taxonomy got right/wrong; what the naming/layout contracts missed; what the retrieval reframe revealed.

**Tag `doc-v0.1.0`.**

### Phase 5 — Documentation machinery

**Deliverables:** `machinery/INDEX.md`, `machinery/documentation/*`.

`detectors/coverage/` — coverage detector for the worked-example language. Reports public symbols without doc entries.

`detectors/xref/` — doc-to-code symbol reference validator. Broken refs are findings.

`detectors/naming/` — path lint (banned names, segment count, test mirror), import-vs-path (`name_content_mismatch`), symbol count per file (`generic_bucket` candidate), growth signal. All deterministic, no LLM.

`detectors/layout/` — hierarchy conformance, directory cohesion (co-change), fan-in/fan-out, depth, orphan, test-mirror. All graph queries. Half a day of work once `graph@` exists; if they're not free, `graph@` is wrong.

`judges/doc-auditor/v1.md` — the adversarial prompt. **Must include the graphify protocol verbatim:**

> Before reasoning about anything: (1) call `graphify(scope=<module>, max_tokens=<budget>)`; (2) read only files listed in the bundle's `outbound` and `docs`; (3) if the bundle exceeded its budget, emit `context_bloat` and stop; (4) if a symbol you need isn't in the bundle, query again with narrower scope — do not read files speculatively; (5) include `context_acquired: {query, bundle_hash, tokens}` in the finding's evidence.
>
> Do not rationalise vague prose. If you cannot write a clear, contradiction-free explanation of this module, do not invent one — emit `structural_ambiguity` with `attempted_explanation` and `why_it_failed`.

The judge's **tool surface is `graphify` + `read(file_in_bundle)`**. Enforce by tool configuration, not prompt text.

`judges/name-proposer/v1.md` — proposes renames only. Must not propose structural changes.

`actions/emit-finding/` — composite action that schema-validates and refuses on failure. Rejects findings lacking `context_acquired`, lacking `attempted_explanation` on `structural_ambiguity`, or lacking `proposed_break_point` on `circular_dependency`.

**Tests:** each detector runs against the worked example and produces expected findings; `emit-finding` refuses invalid findings; `doc-auditor` protocol test (given a bundle, the judge reads only surfaced files — enforce with a mock).

**Tag `doc-v0.2.0`.**

### Phase 6 — Generator and adopters

**Deliverable:** `generator/`, `adopters/`, `examples/worked-example-index.md`.

`generator/src/` — CLI with at minimum `init`, `sync-manifest`, `validate`, `check-compat`. Requirements:

- Idempotent (`init` twice produces no changes).
- Dry-run by default; `--apply` required.
- Never overwrites consumer edits outside generated regions.
- Every generated repo carries `GENERATED.md` with template version + generator version.
- Opens PRs to target repos; never pushes to default branches.
- Iteration 1: local filesystem path only; GitHub API integration deferred.

`adopters/copier/` — Copier template for consumers. Includes `.docs-policy.yml`, `.github/agents/doc-auditor.md` (a thin adapter wrapping `machinery/documentation/judges/doc-auditor/v1.md`), `.github/workflows/doc-audit.yml` (a `uses:` stub referencing this repo by tag), and `.docs-findings/.gitkeep`.

`examples/worked-example-index.md` — one entry describing what the worked example proves and what to check.

**Success test:** generate a consumer repo, adopt `doc-v0.2.0` by tag, run the doc-audit workflow against the worked example, open a PR with a schema-valid finding.

### Phase 7 — Dogfood and success

**Deliverables:** `.github/workflows/{ci,self-check,doc-audit,manifest-compat,release}.yml`, `.docs-policy.yml`, `findings/`, `.github/agents/`, `CODEOWNERS`, PR template.

`.github/workflows/doc-audit.yml` — reusable (`workflow_call`), subscribes to `merge_group`, has `concurrency` with `cancel-in-progress: true` scoped to PR, opens PRs only.

`.github/workflows/self-check.yml` — runs the doc-auditor on this repo's own `conventions/documentation/` and `machinery/documentation/`. Findings land in `findings/`. **At least one real finding must exist at `v0.1.0`** — a dogfooded framework that finds nothing about itself is decoration.

`.docs-policy.yml` — this repo's own policy. Must include `manifest` pin, `scope`, `coverage`, `naming`, `layout`, `graph`, `context`, `conventions`, `iteration`.

**Tag `v0.1.0` when all of the below pass.**

## Working style

- **Iterate in the phase order above.** Contracts before manifest before graph before documentation. Do not skip ahead; later phases will be wrong if earlier phases are stubbed.
- **Write the test alongside the artifact.** A schema without a failing test for each rule above is incomplete.
- **Prefer a thin working slice to a broad scaffold.** `machinery/documentation` handling one language correctly beats seven languages with no validated output.
- **Conventional commits** for every commit in this repo (dogfood the framework's own convention). `feat(contracts): ...`, `docs(naming): ...`, etc.
- **Commit `BACKLOG.md` additions instead of building temptations.** If you notice a missing feature, add a line; do not build it.
- **At the end, produce `RETROSPECTIVE.md` at the repo root** covering: what the compatibility policy missed, what the worked example revealed about the taxonomy, which loop shapes proved under-specified, what the graph substrate revealed about `summary_source` classification, and what iteration 2 should reorder.
- **Do not report partially-working as done.** If any success criterion fails, report what failed.

## Success criteria

Iteration 1 is complete only when a fresh checkout supports this command sequence, end-to-end:

1. `manifest-compat.yml` passes; the manifest is internally consistent.
2. `graphify` returns a valid `context-bundle/v1.json` for a scope in the worked example, respects `max_tokens`, and produces `depth=2` subtree summaries.
3. Naming and layout detectors run against the worked example and emit schema-valid findings.
4. The doc-auditor uses `graphify`, reads only bundle-surfaced files (verified by mock), and emits a finding with `context_acquired` evidence.
5. **One rename in the worked example reduces the next bundle's `budget_used`.** Record the before/after token counts in `bundles/`. This is the proof the retrieval reframe is real.
6. **One directory move in the worked example upgrades a subtree's `summary_source` from `inferred` to `name_only`.** Record the before/after in `bundles/`.
7. `generator init` scaffolds a consumer repo; that consumer adopts `doc-v0.2.0` by tag and runs the doc-audit workflow successfully.
8. `self-check.yml` runs the framework on itself and files at least one real finding in `findings/`.
9. `RETROSPECTIVE.md` exists and covers the five points listed under Working style.

If any of criteria 5–6 fails, stop and report. Those two criteria test whether the naming, layout, and retrieval layers are real or decorative. Everything else can be iterated; those two cannot.

## What NOT to build

- `conventions/{solid,compute,commits,testing,security}` — deferred to iteration 2+.
- `machinery/{solid,compute,commits,testing}` — deferred.
- Additional graph tiers (types, dataflow, semantic) — deferred.
- `platform-infra` (rulesets, environments, OIDC) — permanently out of scope; document in `out-of-scope/`.
- GitHub API integration in the generator — iteration 2.
- Any dashboard, UI, or web surface — not in scope.
- Additional consumer templates beyond the single `documentation` one — iteration 2.

If you feel the need to build one of these, add a `BACKLOG.md` entry and continue with the current phase.

---

## Notes on running this prompt

- **Expect multiple sessions.** The prompt is self-contained but the work is 1–2 weeks of focused effort. Point the agent back to the "Iteration 1 scope — build in this order" section if it drifts.
- **Phase 1 is the keystone and should be reviewed before Phase 2 starts.** If the schemas are wrong, everything downstream inherits the mistake. Treat `framework/schemas/finding/v1.json` as the artifact most worth reading carefully.
- **Criteria 5 and 6 are the go/no-go signals.** If renaming and directory moves don't measurably shrink bundles, the graph substrate needs work before any other domain is worth building. That's the empirical test the whole design is staked on.
- **Phase 3 is where the graph gets its chance to fail fast.** If the extractors are hard, or if `graphify` can't produce a useful bundle, `documentation@` cannot be built on top of it. Don't paper over a weak graph by making the judge read more files — that defeats the reframe.
- **`RETROSPECTIVE.md` is the highest-value artifact in iteration 1** and the input to the iteration 2 prompt. Don't skip it, and don't let it be a list of platitudes.
