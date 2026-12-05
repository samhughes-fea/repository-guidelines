# G-0027. A local test run can meet `tests / result` when Actions cannot

**Decision.** When GitHub Actions cannot run a pull request's `tests` workflow,
the maintainer may run the whole test suite locally on the pull request's head
commit with `scripts/local_result.py` from this repository, which posts a
commit status `tests / result` = success if every test passes. The `main`
rulesets accept their required checks from any source, so that status meets
the check.

**Why.** A required check that only Actions can report blocks every merge for
as long as Actions is down or the account has no minutes left. GitHub cannot
require "CI or a local run", but it does not need to: CI runs the same pytest
suite, so a status with the same name, from a run of that suite, is the
smallest change that keeps one required check. The script refuses a dirty or
wrong checkout and a commit on which Actions already failed, so it replaces a
missing run and never overrules a failed one.

**Follows.** [ci](../standards/ci.md#when-actions-cannot-run) owns the rule and
[github-settings](../standards/github-settings.md#rulesets) the ruleset setting.

- The script lives here and is run against a sibling checkout; it is not synced,
  because a tool repository carries only what GitHub must find in it
  ([G-0012](G-0012-link-the-standard-call-shared-workflows.md)).
- The local run covers pytest only, on one Python; lint, the type check, the
  wheel install and the examples wait for the next run on `main` or the nightly.
- Anyone with write access can post a commit status, so "any source" trusts
  every writer; while the maintainer is the only one, that is the maintainer.
