## Shared rules

These rules hold in every tool repository. The full standard, with the reason
for each rule, is in the [development guidelines](@@guide_url@@). The rules under
"Hard rules" below this block are this repository's own.

1. **Read before changing.** This file, then `SCOPE.md`@@plan_doc_clause@@.
2. **Work through pull requests.** `main` is protected. One concern per pull
   request; the title is a Conventional Commit
   ([commits](@@guide_url@@/commits.md)) and becomes the squash commit.
3. **Keep the plan doc current** in the same pull request as the work.
4. **No private data.** Never commit confidential inputs or name a private
   project ([data and security](@@guide_url@@/data-and-security.md)).
5. **Generic source.** `src/` and `tests/` never name or special-case a
   downstream project.
6. **Deprecate before removing** ([API stability](@@guide_url@@/api-stability.md)).
7. **Golden numbers move only on purpose**, with the `golden-change` label and
   the reason in the changelog.
8. **Never remove `needs-decision`**; record a lasting decision in `docs/decisions/`.
9. **Releases follow the workflow.** Prepare the release pull request; never push
   or move a tag ([releasing](@@guide_url@@/releasing.md)).
10. **Label everything**: one type, its areas, any flag
    ([labels](@@guide_url@@/labels.md)).
11. **Example figures are committed** and embedded in the example README; commit a
    regenerated PNG only when the example's subject changed.
12. **Re-run only what failed** while fixing a failing check.
13. **Commit as the owner.** Git's author is the repository owner; add no
    co-author trailer, session link or generated-by line
    ([authorship](@@guide_url@@/commits.md#authorship)).
