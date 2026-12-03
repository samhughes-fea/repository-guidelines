# generator

Adopts the documentation domain in a consumer repository from
[`adopters/copier`](../adopters/copier/copier.yml), and keeps it pinned to a
manifest release (`@devloop/generator`, not released on its own tag). Iteration 1
works on a local path only; GitHub API integration is deferred.

```bash
node src/cli.js init ../my-repo --set project_name=my-repo          # dry run
node src/cli.js init ../my-repo --set project_name=my-repo --apply  # commit on devloop/init
node src/cli.js sync-manifest ../my-repo 2027-q1 --apply            # commit on devloop/sync-2027-q1
node src/cli.js validate ../my-repo
node src/cli.js check-compat ../my-repo
```

| Guarantee | How |
|---|---|
| Dry run by default | `init` and `sync-manifest` print the plan (create, update, unchanged, conflict) and write nothing without `--apply`. |
| Idempotent | A second `init` plans every file `unchanged` and commits nothing. |
| Consumer edits survive | The generator rewrites only the lines between `>>> devloop:generated` and `<<< devloop:generated`. A file whose markers were removed is a conflict, never overwritten. |
| Provenance | Every consumer gets `GENERATED.md` with the template and generator versions, and `.copier-answers.yml` with the answers. |
| Pull requests, not pushes | With `--apply` in a git repository, changes are committed on a new branch for a pull request. The generator never commits to the branch it found and never pushes (rule 8). |
| Pinned by manifest | `sync-manifest` takes a released `manifest/releases/<name>.json` and sets the policy's `manifest` and the workflow's `doc-v*` tag from it; `check-compat` fails when they drift. |

The template renders with Copier too (`copier copy`): it keeps to `[[ name ]]`
substitution, with `[[ ]]` delimiters so GitHub's `${{ }}` passes through.
