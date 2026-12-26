# Development standard

These are the conventions every `samhughes-fea` repository follows, as far as
its [type](repo-types.md) allows: tools and orchestrators follow all of them; a
database follows those on data, workflow, commits, pull requests and settings.
They live only here: repositories link to these pages instead of copying them,
and carry only the thin files GitHub must find in the repository itself
([repo-profile](repo-profile.md)). A repository
adds what is specific to it in its own `AGENTS.md`, `SCOPE.md` and
`docs/decisions/`; where the two differ, the repository's own rule wins and should
say why.

| Standard | Covers |
|---|---|
| [principles](principles.md) | What "run like a professional team" means here |
| [repo-types](repo-types.md) | The four repository types, what each may hold, and the contracts between them |
| [repo-profile](repo-profile.md) | Each repository's values, and the files it carries |
| [new-repository](new-repository.md) | Setting up a new repository: every step, in order, by type |
| [agents](agents.md) | `AGENTS.md`, `CLAUDE.md`, how coding agents work in a repository |
| [workflow](workflow.md) | Issue, branch, pull request, squash commit, release |
| [commits](commits.md) | Conventional Commits, types, scopes, breaking changes |
| [pull-requests](pull-requests.md) | Title, body, checks, review, merging |
| [labels](labels.md) | Type, area and flag labels, from one source; label sync and the type-label check |
| [releasing](releasing.md) | Release pull request, tags, GitHub releases, PyPI, pinning |
| [versioning](versioning.md) | Version lines, pre-1.0, the changelog |
| [ci](ci.md) | Required checks, workflow hygiene, Dependabot, security scanning |
| [testing](testing.md) | Test layout, markers, golden numbers, examples, private data skips |
| [documentation](documentation.md) | The manual (U, R, V, D), derivations, figures, docstrings, Pages |
| [verification and validation](verification_and_validation/README.md) | Local V&V in tools, global V&V in orchestrators, external-program adapters and licensed programs |
| [api-stability](api-stability.md) | What is public; stable names at every directory level; deprecate before removing |
| [typing](typing.md) | mypy levels and the typing roadmap |
| [architecture](architecture.md) | Down-only imports, extras, module size, dependencies |
| [data-and-security](data-and-security.md) | Private data, secrets, vulnerability reports |
| [github-settings](github-settings.md) | Rulesets, merge settings, Actions, Pages, security features |
| [planning](planning.md) | Projects, milestones, issues, sub-issues |

Words: **must** is a rule CI or review enforces; **should** is the default, with a
reason in the PR when it is not followed.
