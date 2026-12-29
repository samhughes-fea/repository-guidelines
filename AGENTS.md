# Rules for agents and contributors

This repository holds the shared development standard. Read
[README.md](README.md) first. The rules below are for working **in this
repository**; the rules for tool repositories are in [standards/](standards/README.md).

## Hard rules

1. **Everything here is public.** This repository is public, and `sync/` is also
   copied into the tool repositories. Never write a confidential project or blade
   name, private data or a credential anywhere in it, and keep private notes out
   of it entirely. Synced text links into this repository by full URL (the
   `@@guide_url@@` placeholder), never by a relative path.
2. **Thin tool repositories.** A tool repository carries only what GitHub must
   find in it ([repo-profile](standards/repo-profile.md)); everything else is
   linked or called from here ([G-0012](decisions/G-0012-link-the-standard-call-shared-workflows.md)).
   A change to a `reusable-*.yml` workflow reaches every repository through the
   sync's pull requests, which pin its commit
   ([G-0013](decisions/G-0013-pin-shared-workflows.md)); review it as a change to
   all of them.
3. **Generic, not tailored.** A standard reads the same in every tool repository.
   Repository-specific values (scopes, version line, plan doc) are parameters in
   `repos.yml`, never hard-coded in a standard or a shared workflow.
4. **One rule, one home.** Each rule is stated once, in the standard that owns
   it; others link to it. Do not copy a rule into a second file.
5. **Decisions are records.** A lasting cross-repository choice gets a record in
   `decisions/`. To change one, add a new record that supersedes it; never edit
   an accepted one except to add the "Superseded by" line.
6. **The maintainer decides.** Agents propose changes to the standard in pull
   requests; a new rule is not in force until it is merged,
   and one is merged only on the maintainer's yes.

## Working conventions

- Conventional Commits for every commit and pull request title
  ([commits](standards/commits.md)). The allowed scopes are the list in
  [`pr-title.yml`](.github/workflows/pr-title.yml) plus the shared ones
  (`release`, `deps`, `ci`, `docs-site`, `examples`); a change to a standard page
  is `standards`, and a framework change names its part (`contracts`, `graph`,
  `documentation`, `generator`, ...).
- Pull requests are squash-merged on their title.
- Every pull request here answers an issue too: `Closes #N` or `Refs #N` in the
  body, checked by `conventional / issue` ([workflow](standards/workflow.md#1-issue)).
- Label every pull request with one type and its areas, as in the tool
  repositories ([labels](standards/labels.md)); this repository's areas are its
  scopes, listed with descriptions in [`label-sync.yml`](.github/workflows/label-sync.yml).
- The only author is the owner, `@samhughes-fea`: commit as that identity, with
  no co-author trailers, session links or generated-by lines
  ([authorship](standards/commits.md#authorship)).
- Every change adds a line, ending with the PR number, to the changelog of the
  part it changes: [CHANGELOG.md](CHANGELOG.md) for the standard, the package's
  own `CHANGELOG.md` for a framework part ([VERSIONING](framework/VERSIONING.md)).
- Write plainly: short sentences, British spelling, no marketing words. A rule
  says what to do, then why in one line.
- Before changing a rule that the tool repositories already follow, check how
  each of them does it today, and say in the PR which repositories change
  behaviour.

## Checks before a pull request

The same checks CI runs. Fetch the tags first: the rule and manifest checks
compare against the released `contracts-v*`, `graph-v*` and `doc-v*` tags, and
fail with "has no tag" without them.

```bash
git fetch --tags
npm ci && npm test --workspaces                      # framework, machinery/graph, machinery/documentation, generator
node framework/src/cli.js check-repo . --require-own-finding   # the fourteen rules against this checkout
node framework/src/cli.js check-manifest .           # manifest releases are consistent
pip install -r requirements.txt && python -m pytest -q   # the sync scripts and the public-text scan
python scripts/check_links.py                         # relative links in the Markdown
```

A change that makes the documentation detectors file a new finding records and
triages it in `findings/` in the same pull request (see the pull request template).

## The framework

The framework was built from [START_HERE.md](START_HERE.md), one phase per pull
request; [ROADMAP.md](ROADMAP.md) says what comes next. [CHARTER.md](CHARTER.md)
fences the scope; temptations go in [BACKLOG.md](BACKLOG.md).
