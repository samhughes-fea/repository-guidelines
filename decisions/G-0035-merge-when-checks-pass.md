# G-0035. A pull request is merged when its checks pass, without a separate review

**Decision.** Whoever opens a pull request, an agent included, merges it once the
required checks pass. The maintainer's yes is needed first for a release, a breaking
change, a change that moves a default or a stored result beyond round-off, and a change
to this standard. Round-off is defined once, in
[testing](../standards/testing.md#round-off).

**Why.** The maintainer chose it (2026-12-29). The standard asked for a maintainer
review of every pull request, which nothing enforced and which made finished work wait.
The changes kept back are those that reach consumers or alter results, where a passing
check does not say whether the change is wanted.

**Follows.** [pull-requests](../standards/pull-requests.md#merging) owns the rule. The
rulesets already ask for no approvals ([github-settings](../standards/github-settings.md#rulesets)),
so no setting changes. Where [G-0031](G-0031-public-api-and-doors.md) has a person look
at a parameter's changed type hint, whoever merges now looks; a hint that accepts less
is a breaking change, so it still needs the maintainer.
