# Adopters

Templates a consumer repository is generated from. Nothing here is a consumer's own
file: the [generator](../generator/README.md), or Copier, renders these into the
consumer, which then owns them (rule 10).

| Path | Is |
|---|---|
| `copier/` | The Copier template: `copier.yml` (questions and defaults) and `template/`. |
| `templates/` | The same files rendered with the defaults, for reading and for the rule checks. A test keeps them identical to the template's output. |

What a consumer gets:

| File | Does |
|---|---|
| `.docs-policy.yml` | The documentation policy (`policy/v1.json`), pinned to a manifest release. |
| `.github/workflows/doc-audit.yml` | A `uses:` stub that calls this repository's `doc-audit` workflow at a `doc-v*` tag. It puts new findings on the `devloop/doc-audit` branch and, from `doc-v0.5.0` with a `token` secret (the stub passes the repository's `DOC_AUDIT_TOKEN`), opens a pull request from it; nothing merges by itself. |
| `.github/agents/doc-auditor.md` | A thin adapter that points at `machinery/documentation/judges/doc-auditor/v1.md` at the same tag. |
| `.docs-findings/` | The findings store, written only through `emit-finding`. |
| `GENERATED.md`, `.copier-answers.yml` | What was generated, from which template and generator versions, with which answers. |
