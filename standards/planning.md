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
- A choice only the maintainer can make is asked for by number ([decisions](#decisions)).
- Every pull request answers an issue ([workflow](workflow.md#1-issue)), so
  the board shows all work, not only the work someone remembered to file.
- Close an issue with a reason: completed (by a PR, `Closes #N`) or not planned
  (with a closing label).

## Decisions

The maintainer works with agents in several projects (here a project is a workspace of
conversations, not the GitHub Project above), and an answer given in one often reaches
another without its question. So every decision has a number, and an answer that names the
number holds wherever it was given ([G-0038](../decisions/G-0038-numbered-decisions.md)).

**The number** is the repository and its pull request or issue, such as
`anisotropic-section-model#550`. A short name (ASM 550) will do where it can mean only
one repository. The pull request is used if there is one; otherwise open a decision
request issue first. One number holds one open question; a second question gets its own
issue. A release is asked for on its own release pull request.

**Asking.**

1. The project that owns the work states the request: in the body of a decision request
   issue, or in a comment on the pull request that starts "Decision request". It says
   what is asked, what would change, the effect on results and, for a pull request, the
   commit it applies to.
2. It adds `needs-decision`.
3. Any message or card that puts the question to the maintainer gives the number beside
   each item, and in each option of a card. Why: then a single tap or a short reply
   carries the number with it.

A request is not edited once asked. If it changes, post a new one that links the old,
and ask again. Why: an edit would change what an earlier yes appears to cover.

**What counts as a yes.** The maintainer's own words, or the option they picked, that
name the number and say yes, copied by the tooling and not retold by an agent.

- A bare "yes" or "yes to all" counts only in the conversation that asked, for the
  numbers listed in the question it answers. It does not carry to another project.
- A comment on GitHub is not a yes by itself, not even from the owner's account, because
  agents post from that account too.
- A "no" or "wait" needs no number: stop, then ask which item it meant if that is not
  clear. The latest answer holds.

**What a yes covers.** The request as it stood when the maintainer answered, and nothing
more. Commits added later to bring in `main` or to pass a check are covered while the
change and its effect stay as stated. If either grows, make a new request.

**Recording it.** The owning project replies on the issue or pull request before acting:

```text
Decision: yes | no
Request: <link to the request, and its commit>
Answered: <date and time, UTC>, in <this project | another project>
Conditions: <any the maintainer set, or none>
```

It then removes `needs-decision`. Without an answer that counts, the label stays. The
record gives the outcome, not the maintainer's words, and never names a private project.
Why: a public issue stays public, and the time is enough for the maintainer to find the
message. A record is there to be read; another decision needs its own yes.

Private figures stay out of a request in a public repository: it says that there are
some, and the maintainer sees them in the conversation
([data-and-security](data-and-security.md#what-never-goes-in-a-public-repository)). A
decision about a private repository is numbered there, and that number is not written in
public. A lasting choice also gets a decision record that links its number.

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
**Decisions needed:** each with its number and a recommendation
**Models used:** which, for what, and any result flagged for a second look
**One suggestion:** a single improvement
```
