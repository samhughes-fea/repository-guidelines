# Data and security

## Private data

Tool repositories and this one are public; an orchestrator or a database may be
private ([repo-types](repo-types.md)). Confidential inputs never enter a public
repository.

- **Never commit** non-public inputs (geometry, material data, load cases, test
  results) or data extracted from them (tables, meshes, baselines).
- **Never name** a private project, client or confidential design anywhere in a
  public repository, including commit messages, issues and pull requests.
- **Never publish results computed from it.** A result computed from private or
  commercially sensitive data is as private as the data: tables, figures, golden
  values, report numbers and summaries (a mass, a frequency, a percentage
  difference). This holds for a published design too, when the numbers were
  computed from a private database's files. Such results go in a private
  repository kept for results, never in a public one, its issues, pull requests,
  CI logs or docs site. Why: a summary can give away the input it came from, and
  one rule with no exceptions needs no judgement case by case
  ([G-0032](../decisions/G-0032-results-from-private-data-stay-private.md)).
- **Allowed:** results computed only from public or synthetic inputs, and the
  numbers a published design's own sources state, quoted with their source. Public
  tests may hold those published values and the tolerances set on them.
- **A private design never enters a tool's tests or examples**, not even one that is
  skipped. They may read a *published* design's files from a local checkout of a
  private database, and skip without it.
- **Private data** lives in a private database repository
  ([repo-types](repo-types.md#database)), which sets its own data classes and
  rules for consumers. A consumer reads it from a checkout outside version
  control: `PRIVATE_DATA_DIR`, or a `private_data/` folder listed in
  `.gitignore`. `src/` never depends on it
  ([testing](testing.md#private-data)).
- **Names are generic.** A public variable, marker, folder or fixture is named
  for what it is (private data), never after the private data set or its
  repository, because the name alone tells a reader what exists.
- **Public CI never gets access** to the private data: no token, no deploy key.
  Tests that need it run locally or in private CI.
- If private data is committed by mistake: stop, tell the maintainer, and do not
  push further commits on top. Removing it from history is the maintainer's call.

### Numbers for published blades

Where a file of a public repository names a published reference design and gives
numbers, it says in the same place where they come from, in a comment or in the text:

```text
blade-numbers: published, <the source, with its table or figure>
blade-numbers: public-inputs, <the public or synthetic inputs they were computed from>
```

A result computed from a private database's files has no such line, because it is
not published at all. A file that cannot hold a comment (JSON, CSV, a figure) is
listed in `.github/blade-numbers.txt`, one `path | origin | source` a line.

`rules / blade-results` reports the places without the line, by file and line, never
by number ([ci](ci.md#rule-checks)). Why ask for the origin: no script can tell a
computed number from a published one, and a list of the private numbers to look for,
even hashed, would give them away
([G-0034](../decisions/G-0034-shared-rule-checks.md)). It is a prompt to look,
not a proof: it believes what the line says, knows only the designs
named in `shared/blade_results.py`, and sees a figure only when its path names the
design. Run it before pushing, because a pushed number is already public:
`python ../repository-guidelines/shared/blade_results.py .`

### The private-words check

Every public repository runs `private-words.yml` (synced; the steps are
`reusable-private-words.yml` and the scan `shared/private_words.py` here) on each
pull request and each push to `main`. It fails when any tracked file, or the pull
request's title, body or commit messages, holds one of the confidential words:
the names of the private repositories, data sets, projects and clients. The words
live only in the repository's `PRIVATE_WORDS` Actions secret, one per line or
separated by `|`, never in a file, and a hit is reported by file and line, never by
the word. The check `private-words / scan` is required on `main`
([ci](ci.md#required-checks)), so no merge from any branch, person or tool can
bring a private name back. An empty secret fails the check, so a repository
without the words is visibly unguarded rather than silently passing.

## Secrets

- No credentials in code, configuration, notebooks or logs. Use repository or
  environment secrets.
- Secret scanning with push protection is on in every repository
  ([github-settings](github-settings.md)).
- Prefer OpenID Connect (PyPI trusted publishing) over stored tokens.
- A token the maintainer creates for automation is fine-grained, scoped to the
  repositories it needs, with the fewest permissions and an expiry date.

## Reporting a vulnerability

Each repository's `SECURITY.md` (synced) asks for private reports through
**Security > Report a vulnerability** and says which versions get fixes (the
latest release only). Private vulnerability reporting is enabled in settings.

## Supply chain

- Actions pinned by SHA ([ci](ci.md#workflow-hygiene)).
- Release artefacts carry build provenance attestations.
- Untrusted input files (YAML, CSV) are parsed with safe loaders; libraries never
  call `yaml.load` without `SafeLoader`.
