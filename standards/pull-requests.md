# Pull requests

## Title and body

- **Title:** a Conventional Commit ([commits](commits.md)). It becomes the squash
  commit, so it must read well in `git log`.
- **Body:** the repository's pull request template: *What and why*, `Closes #N`
  (or `Refs #N`) for the issue it answers, which the `conventional / issue`
  check requires ([workflow](workflow.md#1-issue)), the labels, and the checklist. Keep the checklist; tick what applies and strike
  through what does not, with a word on why.
- **No attribution.** The body names no agent, session or thread and carries no
  generated-by badge; the owner is the only author ([commits](commits.md#authorship)).

## Size and scope

- One concern per pull request. A refactor and a behaviour change are two pull
  requests, refactor first, so the refactor can be shown to leave results unchanged.
- Stacked pull requests name their base in the body and are merged in order.
- A pull request that moves golden numbers, deprecates a name or prepares a
  release carries the matching flag label ([labels](labels.md)).

## Checklist (shared part of the template)

The sync copies this list, word for word, into every repository's pull request
template; change it here.

- [ ] Title is a Conventional Commit; labels and milestone set
- [ ] Answers an issue: `Closes #N` or `Refs #N` above
- [ ] Checks in `CONTRIBUTING.md` pass locally
- [ ] `CHANGELOG.md` updated under the next version, line ending with this PR number
- [ ] Plan doc status updated (when the repository has one)
- [ ] A `bug` pull request: its bug log entry is **Fixed**, with the test that fails before the fix
- [ ] No public name removed or changed without a release of `DeprecationWarning`
- [ ] No private data and no downstream project names in `src/` or `tests/`
- [ ] Regenerated example figures committed only where the subject changed

Repositories add their own lines below these (for example a golden-number or
snapshot command).

## Review

- `CODEOWNERS` requests the maintainer on every pull request.
- Review comments are answered in the thread: fixed (with the commit), or why not.
  The author does not resolve a reviewer's thread with no reply.
- `needs-decision` blocks merging until the maintainer removes it.

## Merging

- **Squash-merge only**, with the PR title as the commit subject and the PR body as
  the commit body.
- Required checks must be green on a branch that is up to date with `main`. When
  `main` moves, update the branch and let CI run again.
- The head branch is deleted on merge.
- Auto-merge may be enabled on a pull request once it is approved; it merges when
  the checks pass.
