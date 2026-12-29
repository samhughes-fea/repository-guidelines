# Planning

GitHub Issues is the live record of work. A user-level GitHub Project ties the
repositories together; milestones tie issues to releases.

## The roadmap project

One project, **Tools roadmap**, owned by the maintainer's account, across every
repository in the suite.

| Field | Values |
|---|---|
| Status | Inbox, Ready, In progress, In review, Done |
| Priority | P0 (now), P1 (next), P2 (later) |
| Size | S (hours), M (days), L (a week or more) |
| Release | the milestone, mirrored from each issue |
| Repository | built in |

Views: **Board** by Status; **Roadmap** by Release; **Table** grouped by
Repository; **Decisions**, filtered to `label:needs-decision`.

Built-in project workflows:

- Auto-add issues and pull requests from every repository in the suite, Status **Inbox**.
- Pull request merged or issue closed: Status **Done**.
- Item reopened: Status **In progress**.
- Auto-archive items Done for 14 days.

## Milestones

- One milestone per planned release in each repository, named after the version
  (`0.9.6`), with a due date when there is one.
- Every issue planned for a release is in its milestone; the release pull request
  closes it.
- Agents may create the next milestone when they prepare a release.

## Issues

- **Issue forms** (synced): bug report, feature request, decision request, gap
  in a lower package, release plan. Blank issues are off; the chooser links to the manual and to
  private vulnerability reporting.
- **Type labels** stand in for issue types, which personal accounts do not have.
- **Sub-issues** split a large piece of work into parts, across repositories where
  needed. The parent's description says the goal and the order.
- A decision request carries `needs-decision`; once settled, the maintainer
  removes it and a decision record links the issue.
- Every pull request answers an issue ([workflow](workflow.md#1-issue)), so
  the board shows all work, not only the work someone remembered to file.
- Close an issue with a reason: completed (by a PR, `Closes #N`) or not planned
  (with a closing label).

## The plan doc

Some repositories also keep a plan doc in the repository (named in
its profile, [repo-profile](repo-profile.md), and so in its `AGENTS.md`), so the plan travels with the code and an agent can resume
from the repository alone. Its rows link their issues, so the document and
GitHub agree; the project board is the overview, the plan doc the detail.

## Weekly report

One page to the maintainer on the week's work, across the repositories it covers. Leave
a heading in with "none" rather than drop it. A report that quotes a private result
stays private ([data-and-security](data-and-security.md#private-data)).

```markdown
# Week of YYYY-MM-DD

**Released and merged:** releases, pull requests, and any result that moved, by how much
**Bugs:** found, fixed and still open, by number
**V&V:** evidence added, and the biggest gap left
**Next:** the work to come, and what it waits on
**Decisions needed:** each with a recommendation
**Models used:** which, for what, and any result flagged for a second look
**One suggestion:** a single improvement
```
