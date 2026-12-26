# G-0031. One shared check of the public API and of directory doors

**Decision.** A directory's door is the `__all__` of its `__init__.py`: what is
outside the directory imports only names its door lists. The same holds one level
up, where a tool's public doors are all that another tool imports. One script here,
`shared/public_api.py`, checks both, and how much it asks grows with the tool:

1. Every tool has a public door, a record of its public names, and a comparison
   with `main`: a public name that is removed or changed needs the `breaking`
   label.
2. A tool with subdirectories also has its directory doors checked, against a list
   of exceptions that only shrinks, and the names they offer recorded.
3. A tool with more than about 300 public names may mark some *provisional*. Those
   change without the label.

A module holds at most 1,000 lines, not counting lines that are only a comment;
400 stays what to aim for. The three-level limit stays; a repository that needs a
fourth level somewhere records why in a decision of its own.

A repository takes the check up by adding `api` to its `repos.yml` entry. Without
it nothing changes.

**Why.** The maintainer chose the shared rule (2026-12-26), after a review of the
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

**Follows.** [api-stability](../standards/api-stability.md) owns the rule and the
check, [architecture](../standards/architecture.md) the size limits, and
[repo-profile](../standards/repo-profile.md) the `api` value. Extends
[G-0009](G-0009-deprecate-before-removing.md). Each tool takes the check up in a
pull request of its own, which deletes its own copy of the script; the kernel keeps
its own until its planned mesh work is merged. A tool fixes its imports from another
tool before that tool takes the check up, or lists them as exceptions.
