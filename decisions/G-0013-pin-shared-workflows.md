# G-0013. Tool repositories pin the shared workflows to a commit

**Decision.** A tool repository calls each shared `reusable-*.yml` workflow at a
full commit SHA, not at `main`: the last commit that changed a shared workflow
or `shared/`. The sync renders that SHA into the callers, so a change to a shared
workflow reaches each repository as a sync pull request, run through that
repository's CI before it merges.

**Why.** The maintainer chose it (2026-12-03) after code scanning flagged the
`@main` callers: a pinned call is GitHub's hardening advice, and it keeps each
repository's CI reproducible and shows which version of a shared workflow it
runs. Pinning to the last shared-workflow change, not to the newest commit, means
a change to a standard page opens no pull requests.

**Follows.** The render needs this repository's git history (`fetch-depth: 0`).
The label sync reads `shared/labels.base.yml` at the same SHA. Supersedes the
`@main` ref in [G-0012](G-0012-link-the-standard-call-shared-workflows.md); the
rest of G-0012 stands.
