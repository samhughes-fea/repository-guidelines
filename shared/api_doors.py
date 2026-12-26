"""Read a package's source and check that each directory is entered through its door.

A directory's door is the `__all__` of its `__init__.py`. The source is read with
`ast`; nothing of the package is imported. `problems` returns one line for each:

    no-door DIR               a directory with modules and no `__all__`
    computed-door DIR         an `__all__` that is not a plain list of names, so
                              nobody can read what the directory offers
    past-door FILE -> MODULE  an import from behind another directory's door
    private FILE -> MODULE:NAME
                              an underscore name imported from another directory
    two-way DIR: A <-> B      two siblings that import each other, so they have no
                              order; a sibling is a subdirectory, or `(modules)`,
                              the directory's own modules
    dependent DIR: A -> B     a sibling importing one it is declared independent of
    sibling FILE -> MODULE    another tool's module that is not one of its doors
    sibling FILE -> DOOR:NAME a name another tool's door does not list
    long-file FILE            more than MAX_LINES lines, comment lines left out

Imports inside functions and under TYPE_CHECKING count: they name the same path.
Modules of one directory import each other freely, and a module may import from
the modules of the directories above it. A module named by dynamic import (a
string given to importlib) is not seen.

Standard library only. Used by public_api.py (standards/api-stability.md).
"""

from __future__ import annotations

import ast
from collections.abc import Iterator, Mapping
from pathlib import Path

LOOSE = "(modules)"
MAX_LINES = 1000  # standards/architecture.md


def parse(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def door_names(path: Path, variable: str = "__all__") -> list[str] | None:
    """The names of a file's `__all__` when it is a plain list; an empty list when
    there is no `__all__` (or it is empty), None when it is computed. `variable` may
    be `__deprecated__` instead, a list or a mapping of name to replacement."""
    names: list[str] | None = []
    if not path.is_file():
        return names
    for node in parse(path).body:
        targets: list[ast.expr] = []
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, (ast.AugAssign, ast.AnnAssign)):
            targets = [node.target]
        if not any(isinstance(t, ast.Name) and t.id == variable for t in targets):
            continue
        try:
            value = ast.literal_eval(node.value)  # type: ignore[attr-defined]
        except ValueError:
            names = None
            continue
        if not isinstance(node, ast.AugAssign):
            names = list(value)
        elif names is not None:
            names = [*names, *value]
    return names


def module_file(source: Path, module: str) -> Path:
    """The file of a dotted module of the package at `source`."""
    path = source.joinpath(*module.split(".")[1:])
    return path / "__init__.py" if path.is_dir() else path.with_suffix(".py")


def directories(source: Path) -> list[Path]:
    """`source` and the directories under it that hold a Python module."""
    return [d for d in [source, *sorted(p for p in source.rglob("*") if p.is_dir())] if any(d.glob("*.py"))]


def label(path: Path, source: Path) -> str:
    return path.relative_to(source).as_posix()  # "." for the package itself


def code_lines(text: str) -> int:
    """Lines of a file, leaving out those that are only a comment."""
    return sum(1 for line in text.splitlines() if not line.lstrip().startswith("#"))


def imports(path: Path, source: Path, package: str) -> Iterator[tuple[str, list[str]]]:
    """Each import of a file as (absolute dotted module, imported names)."""
    here = [package, *path.parent.relative_to(source).parts]
    for node in ast.walk(parse(path)):
        if isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if node.level:
                base = here[: len(here) - (node.level - 1)]
                module = ".".join([*base, *([module] if module else [])])
            yield module, [alias.name for alias in node.names]
        elif isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name, []


def split(module: str, source: Path) -> tuple[Path, list[str]]:
    """The deepest directory of a dotted module, and what is left after it."""
    directory = source
    parts = module.split(".")[1:]
    for i, part in enumerate(parts):
        if not (directory / part).is_dir():
            return directory, parts[i:]
        directory = directory / part
    return directory, []


def leaves(module: str, names: list[str], source: Path) -> list[tuple[Path, list[str], list[str]]]:
    """What an import reaches, as (directory, module in it, names). A name imported
    from a package may itself be a directory or a module; a module that the door
    lists by name is entered through the door."""
    target, rest = split(module, source)
    if rest or not names:
        return [(target, rest, names)]
    listed = door_names(target / "__init__.py") or []
    out: list[tuple[Path, list[str], list[str]]] = []
    for name in names:
        if (target / name).is_dir():
            out.append((target / name, [], []))
        elif (target / f"{name}.py").is_file() and name not in listed:
            out.append((target, [name], []))
        else:
            out.append((target, [], [name]))
    return out


def sibling_problems(
    module: str, names: list[str], siblings: Mapping[str, Mapping[str, list[str] | None]]
) -> list[str]:
    """What an import of another tool takes from outside its doors. `siblings` maps
    a tool's package to its doors, each with the names it lists (None: unknown)."""
    doors = siblings.get(module.split(".")[0])
    if doors is None:
        return []
    out = []
    if module not in doors:
        # `from package import subpackage` reaches the door package.subpackage
        reached = [f"{module}.{name}" for name in names]
        return [] if reached and all(r in doors for r in reached) else [module]
    listed = doors[module]
    for name in names:
        if f"{module}.{name}" in doors or name == "__version__":
            continue
        if name.startswith("_") or (listed is not None and name != "*" and name not in listed):
            out.append(f"{module}:{name}")
    return out


def problems(
    source: Path,
    package: str,
    independent: Mapping[str, list[str]] | None = None,
    siblings: Mapping[str, Mapping[str, list[str] | None]] | None = None,
) -> list[str]:
    """Every problem of `package`, whose folder is `source`, as sorted lines
    (module docstring). `independent` maps a directory to the siblings in it that must not import each
    other."""
    found: set[str] = set()
    for directory in directories(source):
        names = door_names(directory / "__init__.py")
        if not names:
            found.add(f"{'computed' if names is None else 'no'}-door {label(directory, source)}")
    uses: set[tuple[Path, str, str]] = set()  # (directory, importing sibling, imported sibling)
    for path in sorted(source.rglob("*.py")):
        file = label(path, source)
        if code_lines(path.read_text(encoding="utf-8")) > MAX_LINES:
            found.add(f"long-file {file}")
        for module, names in imports(path, source, package):
            if module.split(".")[0] != package:
                found.update(f"sibling {file} -> {p}" for p in sibling_problems(module, names, siblings or {}))
                continue
            for directory, rest, leaf_names in leaves(module, names, source):
                found.update(_past_door(path, directory, rest, leaf_names, source))
                use = _sibling_use(path, directory, rest)
                if use:
                    uses.add(use)
    for parent, a, b in uses:
        where = label(parent, source)
        if {a, b} <= set((independent or {}).get(where, ())):
            found.add(f"dependent {where}: {a} -> {b}")
        if a < b and (parent, b, a) in uses:
            found.add(f"two-way {where}: {a} <-> {b}")
    return sorted(found)


def _common(path: Path, directory: Path) -> Path:
    """The deepest directory that holds both the importing file and the target."""
    return next(d for d in [directory, *directory.parents] if path.is_relative_to(d))


def _past_door(path: Path, directory: Path, rest: list[str], names: list[str], source: Path) -> Iterator[str]:
    common = _common(path, directory)
    if directory == common:
        return  # the importer's own directory, or one above it
    below = [*directory.relative_to(common).parts, *rest]
    file = label(path, source)
    dotted = ".".join([*directory.relative_to(source).parts, *rest])
    if len(below) > 1:
        yield f"past-door {file} -> {dotted}"
    hidden = any(part.startswith("_") for part in below)
    if hidden and not names:
        yield f"private {file} -> {dotted}:*"
    for name in names:
        if hidden or name.startswith("_"):
            yield f"private {file} -> {dotted}:{name}"


def _sibling_use(path: Path, directory: Path, rest: list[str]) -> tuple[Path, str, str] | None:
    common = _common(path, directory)
    mine = path.parent.relative_to(common).parts
    theirs = directory.relative_to(common).parts
    if path.name == "__init__.py" and not mine:
        return None  # a door imports what it offers
    if not theirs and not rest:
        return None  # the common directory's own door
    a, b = (mine or (LOOSE,))[0], (theirs or (LOOSE,))[0]
    return None if a == b else (common, a, b)
