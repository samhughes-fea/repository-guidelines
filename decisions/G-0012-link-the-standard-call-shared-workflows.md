# G-0012. Tool repositories link the standard and call shared workflows

**Decision.** The standard lives only in this repository, which is public. Tool
repositories link to it instead of carrying copies: no `docs/conventions/standard/`,
no `.github/repo.yml`, no shared labels file. Their shared workflows are thin
callers of the `reusable-*.yml` workflows in this repository's
`.github/workflows/`, with the repository's values (from `repos.yml`) passed as
inputs. The sync still writes the few files GitHub reads only from the
repository itself (thin workflows, issue forms, pull request template,
Dependabot, community files) and the short shared block of `AGENTS.md`.

**Why.** The maintainer does not want guideline material bloating the tool
repositories (2026-12-02). Once this repository is public, public repositories
can call its workflows, so the reason for copying in G-0001 no longer holds.

**Follows.** A change to a shared workflow reaches every repository on merge,
because callers use `@main`; such a change is reviewed as a change to every
repository. A private repository not listed in `repos.yml` writes the same thin
files by hand. PyPI publishing, which trusted publishing does not allow from a
called workflow, stays in the repository's own `release.yml`. Supersedes
[G-0001](G-0001-one-private-source-synced-copies.md).

**Superseded by** [G-0013](G-0013-pin-shared-workflows.md) for the `@main` ref only.
