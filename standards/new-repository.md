# Setting up a new repository

The steps to bring a new repository up to the standard, in order. Each step
links the page that holds the rule; this page holds only the order and what to
check. Work down the list once when the repository is created, and again when a
repository changes type.

Each step says which [repository types](repo-types.md) it applies to: **T**
tool, **O** orchestrator, **D** database. The guideline repository is the source
of everything below and is not set up from this list.

## 1. Decide what it is

1. **Type** (T, O, D). Pick one of the four types and check the new repository
   holds only what that type may hold ([repo-types](repo-types.md)).
2. **Visibility** (T, O, D). Tools are public. A database or orchestrator that
   reads confidential data is private
   ([data-and-security](data-and-security.md#private-data)). A private
   repository's name never appears in a public one, this repository included.
3. **Layer** (T). Find the tools it depends on and the layer that puts it in
   ([architecture](architecture.md#across-the-suite)); nothing may depend on a
   tool above it ([G-0010](../decisions/G-0010-suite-layering.md)).

## 2. Create it

4. **Create the repository** (T, O, D) under the maintainer's account, with a
   `main` branch, then set the **General** settings: features, squash merging
   only, auto-merge, branch deletion
   ([github-settings](github-settings.md#general)). Commit an MIT `LICENSE` in
   the maintainer's name, private repositories included
   ([documentation](documentation.md#repository-files)).
5. **About box** (T, O). One-line description, topics, and the Pages URL in the
   Website field once the first docs deploy is live
   ([github-settings](github-settings.md#about-box)).

## 3. Register it with the standard

6. **Values** (T, public O). Add an entry to `repos.yml` in this repository:
   profile, package, version line, Python versions, scopes, `layer`, `tests`
   ([repo-profile](repo-profile.md)). A private repository is not listed; it
   writes the same thin files by hand with its values filled in.
7. **Sync token access** (T, public O). Add the repository to the fine-grained
   token saved here as `SYNC_TOKEN` (its repository list is explicit, so a new
   repository is not covered until it is added). Without it the sync skips the
   repository and the settings audit cannot read it
   ([SYNC.md](../SYNC.md#sync-token)).
8. **First sync** (T, public O). Merge the `repos.yml` pull request; the sync
   opens a pull request in the new repository with its thin files (workflows,
   issue forms, pull request template, Dependabot, `AGENTS.md` block,
   community files). Merge it there
   ([repo-profile](repo-profile.md#what-a-repository-carries)).

## 4. Add its own files

9. **Own files** (T, O, D). `SCOPE.md` with the type on its first line,
   `AGENTS.md` rules below the shared block, `CONTRIBUTING.md`, `CHANGELOG.md`
   with an `Unreleased` section, `docs/decisions/`
   ([repo-profile](repo-profile.md#what-a-repository-carries),
   [agents](agents.md)).
10. **Area labels** (T, O, D). One `area: <scope>` label per scope: the
    repository's `scopes` in `repos.yml`, each with the label's description,
    which the sync renders into its `label-sync.yml`. A private repository not in
    `repos.yml` passes them to its `label-sync.yml` caller as the `areas` input.
    `label-sync` applies them and the shared labels on the next push to `main`
    ([labels](labels.md)).
11. **Documentation domain** (T, O). Run the generator's `init` and then
    `sync-manifest` against the latest released manifest; merge the branch it
    commits ([generator](../generator/README.md), [adopters](../adopters/README.md)).
    This adds the `doc-audit` caller, the documentation policy and the findings
    store.

## 5. Automation permissions and secrets

12. **Workflow permissions** (T, O, D). Read-only `GITHUB_TOKEN`; "Allow Actions
    to create and approve pull requests" **off**; approval required for
    first-time contributors' fork runs
    ([github-settings](github-settings.md#actions)). Every workflow that writes
    asks for its own permissions in the file
    ([ci](ci.md#workflow-hygiene)); none of the synced ones need a secret.
13. **Documentation audit token** (T, O). The shared `doc-audit` opens its
    findings pull request with an optional `token` secret, from `doc-v0.5.0`. If
    the repository wants that pull request opened for it, create a fine-grained
    token with Contents and Pull requests write on this repository only, with an
    expiry, and save it as an Actions secret that the caller passes as `token`.
    Without it the run pushes the `devloop/doc-audit` branch and links it in the
    run summary ([github-settings](github-settings.md#actions),
    [data-and-security](data-and-security.md#secrets)).
14. **Publishing** (T, O with `pypi: true`). No token: create the `pypi`
    environment and register the repository's `release.yml` as a trusted
    publisher on PyPI ([github-settings](github-settings.md#environments),
    [releasing](releasing.md)).
15. **Other secrets** (T, O, D). Only what one of the repository's own workflows
    needs, each a fine-grained token scoped to the fewest repositories and
    permissions, with an expiry
    ([data-and-security](data-and-security.md#secrets)). Public CI never gets a
    token for private data.

## 6. Protect `main` and the tags

16. **`main` ruleset** (T, O, D). No deletion or force push, linear history,
    pull request required with conversation resolution, and the required checks
    with "up to date" on: `conventional / conventional`, `tests / result`, and
    the docs `build` when it has a docs site, plus any check of its own
    ([github-settings](github-settings.md#rulesets),
    [ci](ci.md#required-checks)). Add a check to the ruleset only after it has
    run once, or GitHub cannot find it by name. Set each check's source to
    "any source", so a [local run](ci.md#when-actions-cannot-run) can meet
    `tests / result` when Actions cannot.
17. **Tag ruleset** (T, O). `v*` tags cannot be updated or deleted. If
    "restrict creations" is on, put GitHub Actions on the bypass list, or
    `release.yml` cannot tag ([github-settings](github-settings.md#rulesets)).
    A private repository on a free plan has no rulesets and keeps these rules by
    convention.

## 7. Security, Pages and planning

18. **Code security** (T, O, D). Dependency graph, Dependabot alerts and
    security updates, secret scanning with push protection, private
    vulnerability reporting; CodeQL runs from the synced `codeql.yml`
    ([github-settings](github-settings.md#code-security)).
19. **Pages** (T, O with `docs-site: true`). Source: GitHub Actions
    ([github-settings](github-settings.md#pages),
    [documentation](documentation.md)).
20. **Roadmap** (T, O, D). Add the repository to the maintainer's roadmap
    project ([planning](planning.md#the-roadmap-project)).

## 8. First release and checks

21. **First release** (T, O). Set `__version__` and the version line, then merge
    a release pull request; `release.yml` tags it. Nobody pushes a tag by hand
    ([releasing](releasing.md), [versioning](versioning.md)).
22. **Audit** (T, public O). Run **Actions > audit > Run workflow** in this
    repository. The repository passes when the "Repository settings audit"
    issue does not list it.
