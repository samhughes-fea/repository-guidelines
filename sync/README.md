# Synced files

Everything here is copied into the tool repositories by `scripts/render.py` and
the `sync` workflow. It becomes public, so write it as public text.

| Folder | Copied into | How |
|---|---|---|
| `common/` | every repository | whole file, with a "synced" header |
| `python-package/`, `data-repo/` | repositories with that profile (`repos.yml`) | whole file, with a header; overrides `common/` at the same path |
| `blocks/` | every repository | only the text between `guidelines:start` and `guidelines:end` markers in the target file; the rest of the file is the repository's |
| `../standards/` | every repository, `docs/conventions/standard/` | whole file, with a header |

Placeholders, replaced at render time: `@@repo@@` (repository name),
`@@owner@@`, `@@std_version@@` (the standard's version, from `CHANGELOG.md`),
`@@docs_url@@` (the repository's Pages site).

Workflows read the repository's own values (package, version line, scopes,
`pypi`) from `.github/repo.yml` at run time with `yq`, so the files stay
identical in every repository.
