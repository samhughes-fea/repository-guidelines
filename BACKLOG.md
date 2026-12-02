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
- Decide whether `standards/documentation.md` folds into `conventions/documentation/`
  in Phase 4, or stays as the synced summary (Phase 1).
- Rename `manifest/releases/2026-q1.json` to the quarter it actually ships in, if the
  maintainer agrees (Phase 1).
