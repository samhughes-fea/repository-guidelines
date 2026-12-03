# G-0001. One private source of the standard, synced into each repository

**Decision.** The development standard lives in the private
`repository-guidelines` repository. A sync workflow copies the shared files into
each tool repository by pull request: the standards into `docs/conventions/`, and
the workflows, issue forms, PR template, base labels and community files into
place. Repository-specific rules stay in each repository.

**Why.** One place to change a rule. Public repositories cannot call workflows or
actions stored in a private repository, and GitHub's account-wide defaults
repository must be public, so the rules must be copied, not referenced. Copies
also keep each repository readable on its own, by people and by agents.

**Follows.** Everything synced is public text. Synced files carry a header and
are changed only here. Public repositories never link into this repository. Chosen
over a public `.github` repository of shared workflows (option B) and making this
repository public (option C).

**Superseded by** [G-0012](G-0012-link-the-standard-call-shared-workflows.md).
