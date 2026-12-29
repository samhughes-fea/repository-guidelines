# Agents

Coding agents and people follow the same rules. Each repository has one entry
point for both.

## Files

| File | Holds |
|---|---|
| `AGENTS.md` | The rules: a shared block synced from this standard, then the repository's own hard rules and working conventions |
| `CLAUDE.md` | The line `@AGENTS.md`, which loads that file into a Claude Code session; the sync adds it where it is missing. A link would load nothing, and Claude Code does not read `AGENTS.md` by itself when there is a `CLAUDE.md`. No rules here, so they are never split; other text a repository already has is kept |
| `SCOPE.md` | What belongs in the repository and what never does, with the test for deciding |
| `ARCHITECTURE.md` | Where things live; the import layers |
| `CONTRIBUTING.md` | Set-up and the exact check commands, the same ones CI runs |

`AGENTS.md` keeps the shared part between `<!-- guidelines:start -->` and
`<!-- guidelines:end -->`. The sync replaces only that block. Local rules go
below it and are numbered on from the shared ones.

## Shared rules for every agent

This list is copied, word for word, into the shared block of every repository's
`AGENTS.md` by the sync; change it here.

1. **Read before changing.** `AGENTS.md`, `SCOPE.md`, then the plan doc, if the
   repository has one (its `AGENTS.md` names it).
2. **Work through pull requests.** `main` is protected. One concern per pull
   request; the title is a Conventional Commit ([commits](commits.md)) and
   becomes the squash commit. Merge once the required checks pass; a release, a
   breaking change, or a default or stored result that moves beyond round-off waits for
   the maintainer's yes ([pull-requests](pull-requests.md#merging)).
3. **Keep the plan doc current.** Update its status in the same pull request as
   the work, so anyone can resume from the repository alone.
4. **No private data.** Never commit confidential inputs or results computed
   from them, summaries included, or use a private design in a test; never name a
   private project. The full list, unpublished paper work included, is in
   [data-and-security](data-and-security.md#what-never-goes-in-a-public-repository).
5. **Generic source.** `src/` and `tests/` never name or special-case a downstream
   project ([architecture](architecture.md#across-the-suite)).
6. **Deprecate before removing** ([api-stability](api-stability.md)).
7. **Golden numbers move only on purpose**, with the `golden-change` label and the
   reason in the changelog ([testing](testing.md#golden-numbers)).
8. **Ask for decisions by number.** Only the maintainer settles one. State it on its
   pull request or issue with `needs-decision`, and give that number whenever you ask.
   A yes that names the number counts whichever project it was given in. Record it
   there, and only then remove the label ([planning](planning.md#decisions)). Record a
   lasting one in `docs/decisions/`.
9. **Releases follow the workflow.** Agents prepare release pull requests; merging
   one is the release, so it waits for the maintainer's yes
   ([releasing](releasing.md)). Never push or move a tag.
10. **Label everything**: one type, its areas, any flag, using only labels
    that exist; never create one ([labels](labels.md)).
11. **Example figures are committed** and embedded in the example README; commit a
    regenerated PNG only when the example's subject changed
    ([documentation](documentation.md#figures)).
12. **Re-run only what failed.** After a failing check, re-run that check while
    fixing it; run everything again before merging.
13. **Commit as the owner.** Set git's author to the repository owner and add no
    co-author trailer, session link or generated-by line
    ([commits](commits.md#authorship)).
14. **Log every bug.** A defect gets its issue first (rule 15), then an entry in the D
    manual's bug log with the fix, or within a week of the issue if that is sooner,
    with the fields [documentation](documentation.md#bug-and-feature-logs) lists. The
    fixing pull request carries the `bug` label, adds a test that fails before the
    fix, and marks the entry **Fixed**; the `conventional / bug-log` check fails one
    that leaves the bug log unchanged.
15. **Open an issue first.** Every pull request answers an issue: open it (with
    the issue form) before the work if none exists, and put `Closes #N`, or
    `Refs #N` for part of the work, in the pull request body. The
    `conventional / issue` check fails a body that links no issue; only
    Dependabot's and the sync's pull requests are exempt
    ([workflow](workflow.md#1-issue)).

## Which model to use

For work given to Claude:

| Model | Use for |
|---|---|
| **Fable** | new theory, new meshing methods, and faults Opus could not explain |
| **Opus** | everything else; the default |
| **Sonnet** | clear, repeatable work |

At a usage limit, use the next model down and flag the result for a second look, in
the reply and the [weekly report](planning.md#weekly-report), never in a commit or
pull request ([commits](commits.md#authorship)). Why: the strongest model is scarce, so
it goes where a wrong idea costs most.

## Writing for agents

- State a rule, then its reason in one line. Agents follow reasons better than bare
  orders, and people can tell when a rule has outlived its reason.
- Name files and commands exactly. "Run the checks" is weaker than the command.
- Put a rule where an agent will be when it matters: commit rules next to the
  commit template, figure rules in the examples README.
- Keep `AGENTS.md` short (under about 120 lines). Long material goes in the manual
  and is linked.
