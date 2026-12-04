# Changelog: generator

`@devloop/generator`, released under `generator-v*` tags
([framework/VERSIONING.md](../framework/VERSIONING.md)), together with the
templates in `adopters/` it renders. Each line ends with its pull request.

## 0.1.2

- The `doc-audit` stub passes the `DOC_AUDIT_TOKEN` repository secret as the
  reusable workflow's `token`, so the audit opens its findings pull request while
  "Allow GitHub Actions to create and approve pull requests" stays off
  (standards/github-settings.md). Without the secret, doc-v0.5.0 and later push the
  `devloop/doc-audit` branch and link it, and the run passes (#41).

## 0.1.1

- Depends on `@devloop/contracts` ^0.2.0 (provenance v2); no behaviour change (#22).

## 0.1.0

- `init`, `sync-manifest`, `validate` and `check-compat`: dry run by default,
  generated regions, commits on a new branch, never pushes. `adopters/copier` and
  `adopters/templates` (policy, `doc-audit` stub, auditor adapter, findings
  store) and `examples/worked-example-index.md` (#14). Tagged `generator-v0.1.0`
  from #24, when the tag prefix was added.
