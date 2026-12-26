# Synced files

Only the files GitHub must find inside a tool repository are copied there, by
`scripts/render.py` and the `sync` workflow ([repo-profile](../standards/repo-profile.md)).
They become public, so write them as public text. The standards are not copied:
synced text links to them by full URL.

| Folder | Copied into | How |
|---|---|---|
| `common/` | every repository | whole file, with a "synced" header |
| `python-package/`, `data-repo/` | repositories with that profile (`repos.yml`) | whole file, with a header; overrides `common/` at the same path |
| `blocks/` | every repository | only the text between `guidelines:start` and `guidelines:end` markers in the target file; the rest of the file is the repository's |

The workflows here are thin callers of `.github/workflows/reusable-*.yml` in
this repository; the steps live there. `api.yml` is written only for a repository
with an `api` value. Each call is pinned to
`@@workflows_sha@@`, the last commit that changed a shared workflow or
`shared/`, so rendering needs the git history. `shared/` holds files those workflows
read at run time (the base labels), which are not copied either.

Placeholders, replaced at render time from `repos.yml`: `@@repo@@`, `@@owner@@`,
`@@std_version@@` (the standard's version, from `CHANGELOG.md`), `@@docs_url@@`
(the repository's Pages site), `@@guide_url@@` (the standards folder here, as a
URL), `@@plan_doc_line@@`, `@@scopes@@` (space-separated), `@@package@@`,
`@@version_line@@`, `@@version_file@@` and `@@stable@@`. A placeholder in a YAML value is quoted,
except `@@stable@@`, which renders to a boolean.

The render deletes the files earlier versions copied (`RETIRED` in
`scripts/render.py`): `docs/conventions/standard/`, `.github/repo.yml` and
`.github/labels.base.yml`.
