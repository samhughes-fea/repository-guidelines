# G-0031. The API is stable at every directory level, checked by one script

**Decision.** A directory's door is the `__all__` of its `__init__.py`: what is
outside the directory imports only names its door lists. The same holds one level
up, where a tool's public doors are all that another tool imports. One script here,
`shared/public_api.py`, checks both, and how much it asks grows with the tool:

1. Every tool has a public door, a record of its public names, and a comparison
   with `main`: a public name that is removed or changed needs the `breaking`
   label.
2. In a tool with subdirectories, every directory has a door, and the names it lists
   are recorded and compared in the same way. One that is removed or changed needs
   the `internal-breaking` label; no deprecation, because every use is in the
   repository and changes in the same pull request. Imports past a door are
   checked against a list of exceptions that only shrinks.
3. A tool with more than about 300 names may mark some *provisional*. Those change
   without a label.

A change to only the type hint of a parameter is not a break and needs no label: the
check shows it, and the reviewer sees that it still accepts what it did. A hint that
only leaves out some of its types still fails, and so does the hint of a constructor
parameter whose value users read back from the object. Names, order, defaults and
return types stay as strict as before.

A module holds at most 1,000 lines, not counting lines that are only a comment;
400 stays what to aim for. The three-level limit stays; a repository that needs a
fourth level somewhere records why in a decision of its own.

A repository takes the check up by adding `api` to its `repos.yml` entry. Without
it nothing changes.

**Why.** The maintainer asked for stable APIs at every directory level of the tools
(2026-12-26), and chose one shared rule after a review of the
geometry kernel's own version of it and of the other tools. Every tool kept a
record of its public names, but only the kernel compared it with `main`, so
elsewhere one commit could break a name and rewrite the record. Eight copies of
the script had drifted apart, and none saw inherited methods, attributes,
constants' values or property types. Inside the larger tools, imports reach past
directories to single files (about 200 to 400 of them in each), so no file can move
without a search through the whole tool. Two tools list everything in their
namespace as public, which nobody chose name by name.

The line limit is the kernel's (its decision 0053). The 400 lines this standard named
were measured nowhere, and most larger tools have modules past even 1,000, so a
limit that is checked, with 400 as the aim, says what is meant.

The kernel's tiers are not asked of a small tool: with a few dozen names, one
that is not ready is better left out of the door.

Type hints on inputs were let through later the same day, by the maintainer's decision:
the first tools to take the check up had hints narrower than what their functions
accept, and correcting one breaks no caller. The check reads a hint as text and cannot
tell whether a new type accepts all that the old one did, so a person looks.

**Follows.** [api-stability](../standards/api-stability.md) owns the rule and the
check, [architecture](../standards/architecture.md) the size limits, and
[repo-profile](../standards/repo-profile.md) the `api` value. Extends
[G-0009](G-0009-deprecate-before-removing.md). Each tool takes the check up in a
pull request of its own, which deletes its own copy of the script; the kernel keeps
its own until its planned mesh work is merged. A tool fixes its imports from another
tool before that tool takes the check up, or lists them as exceptions.
