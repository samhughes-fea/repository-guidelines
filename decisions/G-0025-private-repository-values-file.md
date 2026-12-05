# G-0025. A private repository keeps its values in its own file

**Decision.** A repository that is not listed in `repos.yml` keeps the values a
`repos.yml` entry would hold in its own `.github/standard.yml`, with its `repo`
name and `owner` added, and its thin files are rendered from that file with
`scripts/render.py --values` instead of being written by hand. With
`private: true` it gets every file of its profile except `codeql.yml` and
`private-words.yml`. The shared `release.yml` takes a `version-file` for a
package whose folder is `src/` itself.

**Why.** Writing the files by hand ([repo-profile](../standards/repo-profile.md)
before this record) let a private repository drift from the standard with
nothing to show it: the 2026-12-04 audit found the private orchestrator on none
of the shared workflows. Rendering from a values file gives it the same files,
pins and headers as a listed repository, and `--check` shows drift, while its
name and values stay out of this public repository and its run logs. Code
scanning of a private repository needs GitHub Advanced Security, and the
private-words scan guards public text only, so those two files would only fail.

**Follows.** [repo-profile](../standards/repo-profile.md#a-repository-not-in-reposyml)
owns the rule.

- The sync does not reach a private repository; its maintainer renders and
  opens the pull request when the standard releases a version.
- The file holds plain values, so the generator can take it as input when it
  replaces the sync ([G-0019](G-0019-generator-is-the-delivery-path.md)).
- `render.py` refuses a values file whose `repo` is listed in `repos.yml`, so a
  repository has one source of values.
