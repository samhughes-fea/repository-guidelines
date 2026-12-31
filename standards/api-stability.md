# API stability

Every directory of a tool has a stable API, not only its top level: the names its
`__all__` lists. A public name is a promise to users; an inner name is a promise to
the tool's other directories. Both change only on purpose, and visibly.

## What is public

- Names in the `__all__` of a tool's **public doors**: its top-level package, and
  each subpackage or module that its `api` value in `repos.yml` names
  ([repo-profile](repo-profile.md)).
- Their call signatures, return types, attributes, constants' values and documented
  behaviour.

A public door lists its names one by one, never by a computation: a name is public
because somebody chose it. The API reference documents each one.

A door that lists one of the tool's modules offers that module's names too, so the
check freezes them with it: the module's `__all__`, or without one every name it
defines that has no leading underscore. Give such a module an `__all__`, so that its
helpers stay internal.

A name that only an inner directory's door lists is an **inner name**: not public, but
frozen too ([below](#changing-an-inner-name)). Everything else is internal: names no
door lists, names starting with `_`, attributes reached only for tests. Internal names
can change in any release.

## Doors

A directory's **door** is the `__all__` of its `__init__.py`, and every directory
with modules has one ([G-0031](../decisions/G-0031-public-api-and-doors.md)).

- **Between tools.** A tool imports another only through that tool's public doors,
  never by the path of a module behind one. A name it needs that no door lists is a
  gap, logged as an issue on the other tool.
- **Between directories.** A file imports another directory's names from that
  directory's door, not from the files or directories behind it. Modules of one
  directory import each other directly, and may import from the modules of the
  directories above them.
- **Underscore names stay home.** They are not imported into another directory.
- **Siblings have one order.** If one subdirectory imports another, the other never
  imports it back. Two that check each other's results do not import each other at
  all; the tool declares them `independent` (below).

## What each tool needs

| Tool | Public names frozen | Every directory's door checked and its names frozen | Tiers |
|---|---|---|---|
| every tool | must | - | - |
| with subdirectories | must | must | - |
| with more than about 300 names | must | must | may |

With tiers, a name is **stable** unless the tool marks it **provisional**: it is still
moving, and may change without a label; a public one still gets one release of
warning. A smaller tool leaves a name out of the door until it is ready.
Making a stable name provisional is itself a break.

## Changing a public name

1. Add the new name or behaviour. Adding is allowed in any release.
2. Keep the old name working for **at least one release** with a
   `DeprecationWarning` that names the replacement and the release it goes in.
   Label the pull request `deprecation` and add a row to the repository's
   "Currently deprecated" table. The name stays in `__all__`, or moves to the door's
   `__deprecated__` (a mapping of the name to its replacement), where the check still
   holds it.
3. Remove it in a later release, with the `breaking` label, `!` in the commit
   title, a `BREAKING CHANGE:` footer, a line under "Removed" in `CHANGELOG.md` and
   an entry in `MIGRATING.md`.

## Changing a type hint

Correcting the type hint of a parameter so that it accepts more breaks no caller: it
needs no label or deprecation, for public and inner names alike. The check passes and
lists each change; whoever merges sees that the new hint still accepts everything the old
one did. If it does not, the pull request needs the label of a changed name.

The check still fails when the new hint only leaves out some of the old one's types
(`str | Path` to `Path`), and when the parameter belongs to a constructor and its value
is an attribute of the object, as in a dataclass, because users read that value too. A
return type that changes from one written type to another is always a changed name.

A type written where there was none, on a property, a return value or any parameter, is an
addition: nothing was promised there before. It needs no label either, and the check lists
it, so that whoever merges sees that it says what the code already gives.

## Changing an inner name

An inner name's users are all in the same repository, so it needs no deprecation: one
pull request changes the name and every use of it, and carries the `internal-breaking`
label ([labels](labels.md)). Adding is free here too. Moving a file behind its door
changes no name and needs no label.

## Changed results

A bug fix that changes results is not a deprecation; it is listed in the
changelog with its bug log entry.

## Checks

`api.yml` (synced) runs the shared `reusable-api.yml` in a repository with an `api`
value: the check is `api / public-names`, made by `shared/public_api.py` in the
guidelines repository. The tool commits two files, both written by the script:

| File | Holds | The check fails when |
|---|---|---|
| `tests/golden/public-api.json` | every name of every door, public and inner, with its signature, members, attributes, base classes or value, and what an array, an object or a mapping holds | it is not what the code gives; or a stable name was removed or changed since `main` and the pull request has no `breaking` label (public) or `internal-breaking` label (inner; `breaking` covers these too) |
| `tests/golden/doors.txt` | the door problems still to fix; no file when there are none | the code has a problem that is not listed; a listed one is fixed; or there are more of a kind than on `main` |

From the tool's folder, in its environment on its oldest Python:

```bash
pip install pyyaml
python ../repository-guidelines/shared/public_api.py . --repo <repo>           # check
python ../repository-guidelines/shared/public_api.py . --repo <repo> --update  # rewrite both files
```

A newer script may record more than the committed file holds. The check then fails until
the file is rewritten with `--update`, so do that in the pull request that moves the pin
in `api.yml`. What the old record did not hold is an addition, so it needs no label.

A repository that is not in `repos.yml` keeps its `api` value in its own
`.github/standard.yml` and gives `--values .github/standard.yml` instead of `--repo`.

What changes with the code stays with the code, in the tool's `pyproject.toml`; both
are optional:

```toml
[tool.public-api]
provisional = ["my_tool.plotting.*"]                 # patterns of module.name
independent = { "integration" = ["area", "boundary"] }  # directory = siblings
```

In a constant that is not plain text or numbers, numbers are compared to 12 digits and a
function by its name. An object of the tool's own classes is compared by its public
attributes, and may gain one.

The check does not see a module imported by a name built at run time
(`importlib.import_module`), a private attribute used on an object, what a constant
keeps in private attributes (a registry's entries, say) or in another package's object,
or a result that changes behind the same signature. Golden numbers catch results that move without a
changelog entry. The docs build runs with `-W`, so a public name whose docstring does
not render fails CI.

### Taking the check up

1. Give each public door a written `__all__`. Fix the tool's imports from tools that
   already have an `api` value.
2. Run the script with `--update`, commit the two files, and delete the tool's own
   snapshot script, its record and its test.
3. Add `api` to its entry in `repos.yml`, and commit the `api.yml` that
   `scripts/render.py` then writes in the same pull request as step 2, so the check
   runs there first. Merge the `repos.yml` change after it.
4. Shorten `doors.txt` in later pull requests, a directory at a time, from the
   bottom up. A directory listed there as `no-door` or `computed-door` has no frozen
   names yet, so those lines go first.

A tool that has not taken it up keeps its own snapshot test, which compares the
signatures of its public names with a golden file.

## Where the deprecation table lives

In the repository's own `docs/conventions/` (or D manual) page, "Currently
deprecated": name, use instead, removed in.
