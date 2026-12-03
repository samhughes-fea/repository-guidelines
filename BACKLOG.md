# Backlog

Tempting extensions, deliberately not built. Add a line instead of building one; the
roadmap decides when, if ever, an item moves.

## Deferred by the brief

- `conventions/{solid,compute,commits,testing,security}` and their machinery.
- Further judges beyond `doc-auditor` and `name-proposer`.
- Type, dataflow and semantic graph tiers.
- Consumer templates beyond the documentation one.
- GitHub API integration in the generator.

## Noticed while building

- A JSON schema for the per-domain subclass registry that the rule-5 check reads
  (`framework/src/rules/`); today its shape is fixed in code (Phase 1).
- Publishing `@devloop/contracts` to a registry. Until then machinery packages depend
  on it by workspace, which the rule-3 check accepts only alongside a `^major` range
  (Phase 1).
- Decide whether `sync/python-package/.github/workflows/release.yml` (OIDC trusted
  publishing, `pypi` environment) moves to `platform-infra` (Phase 1).
- Decide whether `standards/documentation.md` folds into `conventions/documentation/`,
  or stays as the synced summary. Phase 4 left it as it is: it is synced to tool
  repositories, and changing it changes their files (Phase 1).
- Rename `manifest/releases/2026-q1.json` to the quarter it actually ships in, if the
  maintainer agrees (Phase 1).
- From the documentation worked example's retrospective (Phase 4):
  - say in `taxonomy.md` when to file `flat_namespace` and when `generic_bucket`,
    or merge them;
  - a `test_mirror_missing` class, found by a detector over test edges;
  - a way for a directory to declare "one module, on purpose" so the fanout rule
    does not flag a split it recommended;
  - a size above which the depth rule applies;
  - read `budget_used` alongside the share of non-authoritative nodes in a bundle;
  - reconsider the shedding order: inbound edges carry the most for a judge.
- From the documentation machinery (Phase 5):
  - policy fields for the three fixed thresholds in `machinery/documentation/policy.js`
    (co-change cohesion, files per module bundle, public symbols per file), as an
    additive `policy/v1` change;
  - a model adapter for the judge harness, supplied by the consumer workflow;
  - `doc_stale` is filed by two detectors (coverage and xref) but `registry.json`
    maps a class to one mechanism; let it map to a list.
- From the generator and adopters (Phase 6):
  - GitHub API integration in the generator (open the pull request itself);
  - run the doc-auditor judge in the `doc-audit` workflow once a model adapter exists;
  - the brief's success test names `doc-v0.2.0`, but the reusable workflow first
    exists at `doc-v0.3.0`, so consumers adopt that.
- From dogfooding (Phase 7):
  - a JavaScript extractor for the graph, so the framework can audit its own
    machinery; today only `scripts/` (Python) and the docs are audited;
  - a language-aware xref: it reads `name()` in any doc as a Python symbol, so prose
    about the graph's JavaScript queries is filed as `doc_stale` (doc-0001, doc-0002);
  - let the naming detector exempt entry points (`main`) from `opaque_name`
    (doc-0003, doc-0005, doc-0012);
  - honour `scope.excluded` in `detect`, and globs other than `dir/**` in
    `scope.modules`;
  - a `disposition_reason` (and who triaged) in `finding/v1`, as an additive change;
    today the reason lives in `findings/TRIAGE.md`;
  - regroup `scripts/` (two path segments where the policy asks for three:
    doc-0006 to doc-0009) once the sync platform is retired or moved;
  - a manifest release pinning `doc-v0.4.0`, and this repository's policy moved to it;
  - say in `release.yml` how the repository-wide `v*` tag is made; it tags
    components only.
