# G-0020. Sibling pins live in each repository's requirements files; variables are switches

**Decision.** A tool repository pins the sibling packages it installs from
GitHub once, in its own `requirements/*.txt`, with the kernel in a file of its
own. Its workflows, its `tests.setup` in `repos.yml` and another repository's
check that installs it read those files. An Actions variable is an on/off switch
and holds no pin; a secret holds one credential and goes once nothing reads it.
The weekly audit checks all of it, here, not in the orchestrator.

**Why.** The kernel's `CONSUMER_REPOS` variable carried its own copy of the
section model's pins. The section model moved to laminate-constitutive-model
0.5.0, the copy stayed at 0.3.0, and the kernel's consumer check failed on
`main` (2026-12-04). A variable has no review and no history, and agents cannot
read it, so nobody saw the copy drift. `repos.yml` held a third copy at 0.3.0
that the next sync would have rendered back. The maintainer chose to keep the
check in this repository's audit (2026-12-04), which already reads every tool
repository's settings.

**Follows.** The audit's token needs Variables and Secrets read. 1d-fem already
worked this way; shell-fem and the section model move to it
(`requirements/geometry.txt`, `requirements/suite.txt`), and the kernel's
consumer check drops its `CONSUMER_TOKEN` secret, as every consumer is public.
