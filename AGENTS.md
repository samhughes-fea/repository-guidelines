# Rules for agents and contributors

This repository holds the shared development standard. Read
[README.md](README.md) first. The rules below are for working **in this
repository**; the rules for tool repositories are in [standards/](standards/README.md).

## Hard rules

1. **Everything here is public.** This repository is public, and `standards/` and
   `sync/` are also copied into the tool repositories. Never write a confidential
   project or blade name, private data or a credential anywhere in it, and keep
   private notes out of it entirely. Synced text never links into this
   repository: its relative links resolve in the tool repository it lands in.
2. **Generic, not tailored.** A standard reads the same in every tool repository.
   Repository-specific values (scopes, area labels, version line, Python versions)
   are parameters in `repos.yml` and the target's `.github/repo.yml`, never
   hard-coded in a standard.
3. **One rule, one home.** Each rule is stated once, in the standard that owns
   it; others link to it. Do not copy a rule into a second file.
4. **Decisions are records.** A lasting cross-repository choice gets a record in
   `decisions/`. To change one, add a new record that supersedes it; never edit
   an accepted one except to add the "Superseded by" line.
5. **The maintainer decides.** Agents propose changes to the standard in pull
   requests; a new rule is not in force until it is merged.

## Working conventions

- Conventional Commits for every commit and pull request title
  ([commits](standards/commits.md)); scopes here are the standard's file names
  (`commits`, `releasing`, `ci`, ...) plus `sync`, `decisions` and `deps`; for
  the framework rebuild, the part or convention changed (`contracts`, `graph`,
  `manifest`, `naming`, `layout`, ...).
- Pull requests are squash-merged on their title.
- Every change adds a line to [CHANGELOG.md](CHANGELOG.md) ending with the PR
  number.
- Write plainly: short sentences, British spelling, no marketing words. A rule
  says what to do, then why in one line.
- Before changing a rule that the tool repositories already follow, check how
  each of them does it today, and say in the PR which repositories change
  behaviour.

## The framework rebuild

The repository is being rebuilt as the framework described in
[START_HERE.md](START_HERE.md), one phase per pull request, in the order its
"Iteration 1 scope" gives. [CHARTER.md](CHARTER.md) fences the scope; temptations go
in [BACKLOG.md](BACKLOG.md). Before a framework pull request:

```bash
npm ci && npm test --workspaces            # every package: framework, machinery/graph
node framework/src/cli.js check-repo .      # the fourteen rules against this checkout
```
