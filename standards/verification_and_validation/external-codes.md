# External codes

How a repository writes input for, runs and reads an external program (a
solver, a mesher, a section code, an aeroelastic code) that it compares
against. An external program is never a runtime dependency of a tool.

## Who owns an adapter

**One adapter, one owner.**

- **A tool owns the adapters its local V&V uses.** If a tool compares its own
  formulation against a program, the writer, runner and reader for that
  program live in the tool.
- **An orchestrator imports them.** When an orchestrator needs the same program
  for a global study, it imports the tool's adapter through the tool's public
  API and adds only what its application needs (assembling a whole design,
  mapping its records). It never copies or forks the adapter.
- **An orchestrator owns only adapters no single tool needs:** programs that
  model the whole system, or decks that combine several tools' outputs.
- **A gap in a tool's adapter is filed in the tool**
  ([bugs flow back](../repo-types.md#bugs-flow-back-to-the-tool)).

Why: the adapter is then tested where the formulation it checks is, it has one
home to fix, and the tool's local evidence can be rerun by anyone who installs
the tool.

## Shape of an adapter

- **Optional and isolated.** Adapters sit in their own subpackage or module
  (for example `<package>/external/`), are not imported by the tool's core, and
  any Python packages they need are an optional extra
  ([architecture](../architecture.md#dependencies)).
- **Three parts.** A writer from the tool's own types to the program's input
  format; a runner that starts the program with a timeout and kills its
  process tree on expiry; a reader from the program's output to the tool's own
  types. A failed run returns a status the caller can test, with the program's
  message.
- **Found, not bundled.** The program is found on `PATH` or through an
  environment variable named in the U manual's install page; its version is
  read and returned with every result.
- **Tested both ways.** Writer and reader are tested without the program, on
  committed small files the repository wrote itself; a live run carries the
  `external` marker ([testing](../testing.md#markers)).

## Open-source programs

Install them from their upstream release, as the U manual's install page says,
in CI where it is cheap and locally otherwise. Do not vendor their source into
a repository, and record the version used with every result.

## Licensed programs

A program under a licence that restricts sharing (an academic licence, a
commercial solver) is used only on machines whose user holds the licence.

- **Never commit** its source, binaries, documentation, examples, or the input
  and output files it was supplied with, and never upload them to CI, a
  release, an artifact or an issue.
- **Commit only our own side:** the writer, runner and reader, and the files our
  writer produces from public inputs if the terms allow it.
- **Results may be public** when the terms allow it and the inputs are public
  ([data-and-security](../data-and-security.md#private-data)): numbers from our
  own study run with the program may go in a recorded reference file, a V manual page or
  a paper, cited as the licence asks
  ([local](local.md#recorded-reference-numbers)).
- **Block it in `.gitignore`:** the folder the program is installed in, and its
  own file extensions, so it cannot be committed by accident.

## No repository of external programs

Do not create a repository to hold third-party programs, public or private.
Each user installs a program under its own terms; a repository holds only our
adapters and the numbers they produced. Why: a copy goes stale, and a private
copy of a licensed program is still a redistribution.
