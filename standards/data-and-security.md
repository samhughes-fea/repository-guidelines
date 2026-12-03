# Data and security

## Private data

Tool repositories and this one are public; an orchestrator or a database may be
private ([repo-types](repo-types.md)). Confidential inputs never enter a public
repository.

- **Never commit** non-public inputs (geometry, material data, load cases, test
  results) or data extracted from them (tables, meshes, baselines).
- **Never name** a private project, client or confidential design anywhere in a
  public repository, including commit messages, issues and pull requests.
- **Allowed:** figures and summary results of our own models for any design, and
  headline facts of published designs.
- **Private data** lives in a private database repository
  ([repo-types](repo-types.md#database)), which sets its own data classes and
  rules for consumers. A consumer reads it from a checkout outside version
  control: `PRIVATE_DATA_DIR`, or a `private_data/` folder listed in
  `.gitignore`. `src/` never depends on it; tests and examples skip when it is
  absent ([testing](testing.md#private-data)).
- **Names are generic.** A public variable, marker, folder or fixture is named
  for what it is (private data), never after the private data set or its
  repository, because the name alone tells a reader what exists.
- **Public CI never gets access** to the private data: no token, no deploy key.
  Tests that need it run locally or in private CI.
- If private data is committed by mistake: stop, tell the maintainer, and do not
  push further commits on top. Removing it from history is the maintainer's call.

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
