"""Check a tool's public API: its record, its breaks since main, and its doors.

    python ../repository-guidelines/shared/public_api.py . --repo bem           # check
    python ../repository-guidelines/shared/public_api.py . --repo bem --update  # rewrite
    python shared/public_api.py . --package bem --doors '["bem"]' --base HEAD^1 --labels '[]'

The first two forms run in a tool's environment, from its folder, and take the
values from repos.yml here (they need PyYAML); the third is the shared workflow
(reusable-api.yml). standards/api-stability.md has the rules. In the tool:

- tests/golden/public-api.json records every name in the `__all__` of each public
  door, and of every other directory of the package ("inner"): a function's
  signature; a class's signature, methods, properties with their types, attributes
  and base classes, those inherited inside the package included; a constant's
  value, and what an array, an object or a mapping holds (`content_of`). A module
  that a door lists is a door too: the names it offers are recorded with it. A name in
  a door's `__deprecated__` (a list, or a mapping to its replacement) has left
  `__all__` but still works, and is recorded too. The check fails when the record is
  not what the code gives.
- tests/golden/doors.txt lists the door problems (api_doors.py) that existed when
  the tool took up the check. A new problem fails, and so does a line that is
  fixed and still listed. With --base, the list may not grow for any kind.
- With --base, a name that is removed or changed since that commit fails unless
  --labels holds `breaking` (public names, and inner ones with them) or
  `internal-breaking` (inner names only). Adding a name, a member or an optional
  last parameter is not a break, nor is content that the old record does not hold. A
  parameter whose type hint alone changes is not one either, nor is a type written
  where there was none, but both are shown for the reviewer to read (see
  `with_old_hints`).
- pyproject.toml may hold, in [tool.public-api], `provisional` (patterns of
  `module.name` that may still change without a label) and `independent` (a
  directory's siblings that must not import each other).
"""

from __future__ import annotations

import argparse
import ast
import dataclasses
import enum
import functools
import hashlib
import importlib
import inspect
import json
import os
import re
import subprocess
import sys
import textwrap
import tomllib
import types
import warnings
from collections import Counter
from collections.abc import Collection, Iterator, Mapping, Sequence
from fnmatch import fnmatchcase
from pathlib import Path, PurePath
from typing import Any, NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import api_doors  # noqa: E402

RECORD = "tests/golden/public-api.json"
EXCEPTIONS = "tests/golden/doors.txt"
LONG = 300  # a longer constant is recorded by type, length and hash
PLAIN = (str, bytes, int, float, complex, bool, type(None))


# The record -----------------------------------------------------------------


def tidy(text: str) -> str:
    """A signature or value as text that is the same on every run and version."""
    text = re.sub(r" at 0x[0-9a-fA-F]+", "", text)
    array = r"numpy\.ndarray\[(?:tuple\[(?:typing\.)?Any, \.\.\.\]|(?:typing\.)?Any), numpy\.dtype\["
    text = re.sub(array + r"[~+]?_\w+\]\]", "NDArray", text)
    text = re.sub(array + r"([\w.]+)\]\]", r"NDArray[\1]", text)
    # A class by its package and name: the file it lives in is not part of the API.
    return re.sub(r"\b([A-Za-z]\w*)(?:\.[a-z_]\w*)+\.([A-Z]\w*)", r"\1.\2", text)


class Text:
    """A value that prints as the given text."""

    def __init__(self, text: str) -> None:
        self.text = text

    def __repr__(self) -> str:
        return self.text


def signature(obj: Any) -> str:
    try:
        found = inspect.signature(obj)
    except (TypeError, ValueError):
        return ""
    params = [p.replace(default=steady(p.default)) for p in found.parameters.values()]
    return tidy(str(found.replace(parameters=params)))


def steady(default: Any) -> Any:
    """A parameter's default, as text where Python prints it another way elsewhere: a
    set in another order on every run, a full path with the folder it is in."""
    if isinstance(default, (set, frozenset)):
        return Text(set_text(default))
    if isinstance(default, PurePath):
        return Text(f"Path({default.name!r})" if default.is_absolute() else f"Path({default.as_posix()!r})")
    return default


def set_text(value: set[Any] | frozenset[Any]) -> str:
    return f"{type(value).__name__}({sorted(value, key=repr)!r})"


def is_plain(value: Any) -> bool:
    """Whether a value is made only of numbers, text and containers of them."""
    if isinstance(value, dict):
        return all(is_plain(k) and is_plain(v) for k, v in value.items())
    if isinstance(value, (list, tuple, set, frozenset)):
        return all(is_plain(v) for v in value)
    return type(value) in PLAIN


def value_text(value: Any) -> str:
    """A constant's value; its type alone when it is not plain."""
    kind = type_name(value)
    if isinstance(value, PurePath):
        return repr(steady(value))
    if not is_plain(value):
        return kind
    if isinstance(value, (set, frozenset)):
        text = set_text(value)
    else:
        text = repr(value)
    if len(text) <= LONG:
        return text
    return f"{kind} of length {len(value)}, sha256 {hashlib.sha256(text.encode()).hexdigest()[:12]}"


def content_of(value: Any, package: str) -> str | dict[str, str] | None:
    """What a constant holds when `value_text` gives its type alone: an object of this
    package as its public attributes, anything else as one text; None when there is
    nothing to read."""
    if is_plain(value) or isinstance(value, PurePath):
        return None
    held = attributes_of(value, package)
    if held is not None:
        return {name: shortened(held_text(v, package)) for name, v in held.items()} or None
    text = held_text(value, package)
    return None if text == type_name(value) else shortened(text)


def attributes_of(value: Any, package: str) -> dict[str, Any] | None:
    """The public attributes of an object whose class this package defines, else None."""
    if isinstance(value, (type, enum.Enum, Mapping, list, tuple, set, frozenset)) or callable(value):
        return None
    if type(value).__module__.split(".")[0] != package:
        return None  # another package's object: its attributes are not ours to freeze
    if dataclasses.is_dataclass(value):
        names = [f.name for f in dataclasses.fields(value) if hasattr(value, f.name)]
    else:
        names = sorted(getattr(value, "__dict__", {}))
    return {name: getattr(value, name) for name in names if not name.startswith("_")}


def type_name(value: Any) -> str:
    return tidy(f"{type(value).__module__}.{type(value).__qualname__}").removeprefix("builtins.")


def shortened(text: str) -> str:
    """A long text as its start and a hash of the whole."""
    return text if len(text) <= LONG else f"{text[:60]}..., sha256 {hashlib.sha256(text.encode()).hexdigest()[:12]}"


def held_text(value: Any, package: str, inside: tuple[int, ...] = ()) -> str:
    """A value inside a constant, as text that is the same on every machine: numbers to
    12 digits, because the last ones of a computed number are not."""
    if id(value) in inside:
        return "..."

    def text(held: Any) -> str:
        return held_text(held, package, (*inside, id(value)))

    if isinstance(value, enum.Enum):
        return f"{type(value).__name__}.{value.name}"
    if type(value) is float:
        return repr(float(f"{value:.12g}") + 0.0)  # + 0.0: no negative zero
    if type(value) is complex:
        return f"complex({text(value.real)}, {text(value.imag)})"
    if type(value) in PLAIN:
        return repr(value)
    if type(value).__module__ == "numpy" and hasattr(value, "tolist"):  # an array or a scalar
        return f"{value.dtype} {value.shape} {text(value.tolist())}"
    if isinstance(value, Mapping):
        return "{" + ", ".join(f"{text(k)}: {text(v)}" for k, v in value.items()) + "}"
    if isinstance(value, (set, frozenset)):
        return f"{type(value).__name__}({', '.join(sorted(map(text, value)))})"
    if isinstance(value, (list, tuple)):
        ends = "[]" if isinstance(value, list) else "()"
        return ends[0] + ", ".join(map(text, value)) + ends[1]
    if isinstance(value, PurePath):
        return repr(steady(value))
    if isinstance(value, types.UnionType):
        return tidy(repr(value))
    if inspect.isclass(value):
        return tidy(f"{value.__module__}.{value.__qualname__}").removeprefix("builtins.")
    if inspect.isroutine(value):  # by its name when that is public; its door records how to call it
        name = getattr(value, "__qualname__", "_")
        return "function" if re.search(r"<|\b_", name) else f"function {name}"
    held = attributes_of(value, package)
    if held is None:
        return type_name(value)
    return f"{type_name(value)}({', '.join(f'{name}={text(v)}' for name, v in held.items())})"


def own_classes(cls: type, package: str) -> list[type]:
    """The class and its base classes that this package defines, nearest first."""
    return [c for c in cls.__mro__ if c.__module__.split(".")[0] == package]


def self_attributes(cls: type) -> set[str]:
    """The public names a class's methods assign on `self`."""
    try:
        tree = ast.parse(textwrap.dedent(inspect.getsource(cls)))
    except (OSError, TypeError, SyntaxError):
        return set()
    return {
        node.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Attribute)
        and isinstance(node.ctx, ast.Store)
        and isinstance(node.value, ast.Name)
        and node.value.id == "self"
        and not node.attr.startswith("_")
    }


def member_text(value: Any) -> str | None:
    """How a class member is called or read; None for a plain attribute."""
    if isinstance(value, (property, functools.cached_property)):
        getter = value.fget if isinstance(value, property) else value.func
        returns = getattr(getter, "__annotations__", {}).get("return", "")
        name = returns if isinstance(returns, str) else inspect.formatannotation(returns)
        return tidy(f"property -> {name}" if name else "property")
    if isinstance(value, (classmethod, staticmethod)):
        return f"{type(value).__name__} {signature(value.__func__)}"
    if inspect.isroutine(value) or (callable(value) and not inspect.isclass(value)):
        return signature(value)
    return None


def class_entry(cls: type, package: str, public: Collection[str]) -> dict[str, Any]:
    own = own_classes(cls, package)
    entry: dict[str, Any] = {"kind": "class"}
    # base classes a caller can name: this package's public ones, and other packages'
    bases = [
        tidy(f"{c.__module__}.{c.__qualname__}").removeprefix("builtins.")
        for c in cls.__mro__[1:]
        if c is not object and not c.__name__.startswith("_") and (c not in own or c.__name__ in public)
    ]
    if bases:
        entry["bases"] = bases
    if issubclass(cls, enum.Enum):
        # an enum's call signature differs between Python versions
        entry["values"] = {name: value_text(m.value) for name, m in cls.__members__.items()}
    else:
        entry["signature"] = signature(cls)
    members: dict[str, str] = {}
    attributes: set[str] = set()
    for owner in reversed(own):
        attributes |= {a for a in owner.__dict__.get("__annotations__", {}) if not a.startswith("_")}
        attributes |= self_attributes(owner)
        for name, value in vars(owner).items():
            if (name.startswith("_") and name != "__call__") or name in entry.get("values", {}):
                continue
            text = member_text(value)
            if text is None or name in getattr(owner, "__dataclass_fields__", {}):
                attributes.add(name)
            else:
                members[name] = text
    if members:
        entry["members"] = dict(sorted(members.items()))
    if attributes - members.keys():
        entry["attributes"] = sorted(attributes - members.keys())
    return entry


def describe(obj: Any, name: str, package: str, public: Collection[str]) -> dict[str, Any]:
    """The record of one public name; `public` holds them all."""
    if inspect.ismodule(obj):
        # this package's module is recorded by its names, another's by which one it is
        own = obj.__name__.split(".")[0] == package
        return {"kind": "module"} if own else {"kind": "module", "content": obj.__name__}
    home = getattr(obj, "__module__", None)
    if (inspect.isclass(obj) or inspect.isroutine(obj)) and home and home.split(".")[0] != package:
        # another package's name offered again here: that package records it
        return {"kind": f"from {home.split('.')[0]}"}
    if inspect.isclass(obj) and not hasattr(obj, "__origin__"):
        return class_entry(obj, package, public)
    if name == "__version__":
        return {"kind": "constant"}
    if type(obj).__module__ == "typing" or hasattr(obj, "__origin__"):
        return {"kind": "type", "value": tidy(repr(obj))}
    if callable(obj):
        return {"kind": "function", "signature": signature(obj)}
    entry: dict[str, Any] = {"kind": "constant", "value": value_text(obj)}
    content = content_of(obj, package)
    return entry if content is None else {**entry, "content": content}


def offered(door: str | types.ModuleType, name: str) -> Any:
    """What a door gives for a name of its `__all__`; the name may be a module that
    nothing has imported yet."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        module = importlib.import_module(door) if isinstance(door, str) else door
        try:
            return getattr(module, name)
        except AttributeError:
            try:
                return importlib.import_module(f"{module.__name__}.{name}")
            except ModuleNotFoundError:
                raise SystemExit(f"{module.__name__} lists {name} in its __all__ but does not have it") from None


def module_names(module: types.ModuleType) -> list[str]:
    """What a module offers: its `__all__`, or without one the public names it defines
    itself, so not what it imports."""
    if hasattr(module, "__all__"):
        return list(module.__all__)

    def defined(body: list[ast.stmt]) -> Iterator[str]:
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                yield node.name
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                found = (n for target in targets for n in ast.walk(target) if isinstance(n, ast.Name))
                yield from (n.id for n in found if isinstance(n.ctx, ast.Store))
            elif isinstance(node, (ast.If, ast.Try)):
                handlers = [line for h in getattr(node, "handlers", []) for line in h.body]
                yield from defined([*node.body, *handlers, *node.orelse, *getattr(node, "finalbody", [])])

    names = dict.fromkeys(defined(api_doors.parse(Path(module.__file__ or "")).body))
    return [n for n in names if not n.startswith("_") and hasattr(module, n)]


def listed_modules(door: str, names: Sequence[str], package: str) -> dict[str, types.ModuleType]:
    """The modules of this package that a door lists, and those that they list."""
    out: dict[str, types.ModuleType] = {}

    def visit(home: str | types.ModuleType, prefix: str, names: Sequence[str], above: tuple[str, ...]) -> None:
        for name in names:
            found = offered(home, name)
            if inspect.ismodule(found) and found.__name__.split(".")[0] == package and found.__name__ not in above:
                out[f"{prefix}.{name}"] = found
                visit(found, f"{prefix}.{name}", module_names(found), (*above, found.__name__))

    visit(door, door, names, (door,))
    return out


def compute(source: Path, package: str, doors: Sequence[str], provisional: Sequence[str] = ()) -> dict[str, Any]:
    """The record of `package`, which is importable and whose folder is `source`:
    the names of its public doors, then those of every other directory's door."""
    listed: dict[str, list[str]] = {}
    for door in doors:
        names = api_doors.door_names(api_doors.module_file(source, door))
        if not names:
            why = "has no __all__" if names is not None else "computes its __all__"
            raise SystemExit(f"{door} {why}: a public door lists its names one by one")
        listed[door] = names
    modules: dict[str, types.ModuleType] = {}  # the doors that are a listed module

    def add_modules() -> None:
        for door, names in [item for item in listed.items() if item[0] not in modules]:
            for full, module in listed_modules(door, names, package).items():
                if full not in listed:
                    listed[full], modules[full] = module_names(module), module

    add_modules()
    open_doors = set(listed)  # a module that a public door lists is as public as the door
    public = {name for names in listed.values() for name in names}
    for directory in api_doors.directories(source):
        door = ".".join([package, *directory.relative_to(source).parts])
        # a door that is missing or computed is a listed problem, not a record
        listed.setdefault(door, api_doors.door_names(directory / "__init__.py") or [])
    add_modules()
    leaving = {
        door: list(getattr(modules[door], "__deprecated__", ()))
        if door in modules
        else api_doors.door_names(api_doors.module_file(source, door), "__deprecated__") or []
        for door in listed
    }
    record: dict[str, dict[str, Any]] = {"public": {}, "inner": {}}
    first: dict[int, str] = {}  # a class or function that several doors offer is described once
    for door, names in listed.items():
        part = record["public" if door in open_doors else "inner"]
        for name in [*names, *(n for n in leaving[door] if n not in names)]:
            obj, full = offered(modules.get(door, door), name), f"{door}.{name}"
            if door not in open_doors and id(obj) in first:
                part[full] = {"same as": first[id(obj)]}
                continue
            part[full] = describe(obj, name, package, public)
            if inspect.isclass(obj) or inspect.isroutine(obj):
                first.setdefault(id(obj), full)
            if name in leaving[door]:
                part[full]["deprecated"] = True
            if any(fnmatchcase(full, pattern) for pattern in provisional):
                part[full]["tier"] = "provisional"
    known = [*record["public"], *record["inner"]]
    unused = [p for p in provisional if not any(fnmatchcase(name, p) for name in known)]
    if unused:
        raise SystemExit(f"[tool.public-api] provisional matches no recorded name: {', '.join(unused)}")
    return {part: dict(sorted(names.items())) for part, names in record.items()}


# Breaks ---------------------------------------------------------------------


def split_top(text: str, separator: str = ",") -> list[str]:
    """Split at the separators that are not inside brackets or quotes."""
    parts, depth, quote, start = [], 0, "", 0
    for i, ch in enumerate(text):
        if quote:
            if ch == quote and text[i - 1] != "\\":
                quote = ""
        elif ch in "'\"":
            quote = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif ch == separator and depth == 0:
            parts.append(text[start:i].strip())
            start = i + 1
    return [p for p in [*parts, text[start:].strip()] if p]


def parameters(text: str) -> tuple[str, list[str], str] | None:
    """A signature as (what comes before it, its parameters, what comes after)."""
    start = text.find("(")
    depth = 0
    for i in range(max(start, 0), len(text)):
        depth += (text[i] == "(") - (text[i] == ")")
        if start >= 0 and depth == 0:
            return text[:start], split_top(text[start + 1 : i]), text[i + 1 :]
    return None


def parameter(text: str) -> tuple[str, str, str]:
    """A parameter as (name with its stars, type hint, default), "" for what it lacks."""
    head, *default = split_top(text, "=")
    name, *hint = split_top(head, ":")
    return name, ":".join(hint), "=".join(default)


def alternatives(hint: str) -> set[str]:
    """The types a hint lists: the members of a union, and each value of a `Literal`."""
    hint = re.sub(r"\btyping\.", "", hint.strip())
    if hint[:1] in ("'", '"') and hint.endswith(hint[0]):
        return alternatives(hint[1:-1])
    parts = split_top(hint, "|")
    if len(parts) == 1:
        found = re.fullmatch(r"(Optional|Union|Literal)\[(.*)\]", hint)
        if found is None:
            return {hint}
        parts = split_top(found[2])
        if found[1] == "Literal":
            return {f"Literal[{p}]" for p in parts}
        if found[1] == "Optional":
            parts.append("None")
    return set().union(*map(alternatives, parts))


def with_old_hints(old: str, new: str, read_back: Collection[str] = ()) -> str:
    """`new` with the type hints of `old` put back where a hint may change.

    A wider hint accepts every call that worked, but a hint is only text here: an alias or
    a class does not say what it accepts, so whether it is wider is for the reviewer. The
    new hint stays, and so counts as a break, where it leaves out alternatives and adds
    none, and for a parameter in `read_back`: a user reads its value from the object too.

    Where `old` has no hint, a parameter's or a return type, it promised none, so a new
    one is always put back."""
    if old == "property" and new.startswith("property -> "):
        return old
    a, b = parameters(old), parameters(new)
    if a is None or b is None:
        return new
    before = {parameter(text)[0]: text for text in a[1]}
    out = []
    for text in b[1]:
        name, hint, default = parameter(text)
        was = before.get(name, text)
        _, old_hint, old_default = parameter(was)
        narrower = bool(hint and old_hint) and alternatives(hint) < alternatives(old_hint)
        free = not old_hint or (not narrower and name not in read_back)
        out.append(was if default == old_default and free else text)
    returns = b[2] if a[2] else ""
    return f"{b[0]}({', '.join(out)}){returns}"


def extends(old: str, new: str) -> bool:
    """Whether every call that fits `old` still fits `new`: the parameters keep
    their text and order, and an added one is optional and comes after them."""
    if old == new:
        return True
    a, b = parameters(old), parameters(new)
    if a is None or b is None or a[0] != b[0] or a[2] != b[2]:
        return False

    def groups(params: list[str]) -> tuple[list[str], list[str]]:
        star = next((i for i, p in enumerate(params) if p.startswith("*")), len(params))
        return params[:star], [p for p in params[star:] if p != "*"]

    (old_first, old_rest), (new_first, new_rest) = groups(a[1]), groups(b[1])
    added = new_first[len(old_first) :] + [p for p in new_rest if p not in old_rest]
    if new_first[: len(old_first)] != old_first or any(p not in b[1] for p in old_rest):
        return False
    if any(re.match(r"\*\w", p) for p in old_rest) and len(new_first) > len(old_first):
        return False  # a new parameter takes a value that went to *args
    return all("=" in p or p.startswith("*") or p in old_rest for p in added)


def signatures(name: str, old: dict[str, Any], new: dict[str, Any]) -> list[tuple[str, str, str, str]]:
    """The signatures that `old` and `new` both have, each as (its name, the old text,
    the new one, the new one with the old hints)."""
    kept = {key for key, text in new.get("members", {}).items() if text.startswith("property")}
    kept.update(new.get("attributes", ()))
    pairs = [(name, old.get("signature", ""), new.get("signature", ""), kept)]
    members = new.get("members", {})
    pairs += [(f"{name}.{key}", text, members[key], set()) for key, text in old.get("members", {}).items() if key in members]
    return [(label, was, now, with_old_hints(was, now, read_back)) for label, was, now, read_back in pairs]


def content_breaks(name: str, old: str | dict[str, str], new: str | dict[str, str] | None) -> list[str]:
    """An object may gain an attribute; anything else that is held stays as it was."""
    if isinstance(old, dict):
        now = new if isinstance(new, dict) else {}
        return [f"{name}.{key}: value {text} -> {now.get(key, 'removed')}" for key, text in old.items() if now.get(key) != text]
    return [] if old == new else [f"{name}: holds {old} -> {new}"]


def entry_breaks(name: str, old: dict[str, Any], new: dict[str, Any]) -> list[str]:
    if old["kind"] != new["kind"]:
        return [f"{name}: {old['kind']} -> {new['kind']}"]
    out = []
    if new.get("tier") and not old.get("tier"):
        out.append(f"{name}: stable -> {new['tier']}")
    if old.get("value") != new.get("value"):
        out.append(f"{name}: value {old.get('value')} -> {new.get('value')}")
    elif "content" in old:  # a record from before content was held has none to compare
        out += content_breaks(name, old["content"], new.get("content"))
    out += [f"{label}: {was} -> {now}" for label, was, now, eased in signatures(name, old, new) if not extends(was, eased)]
    out += [f"{name}: no longer a {b}" for b in old.get("bases", ()) if b not in new.get("bases", ())]
    for key, value in old.get("values", {}).items():
        if new.get("values", {}).get(key) != value:
            out.append(f"{name}.{key}: value {value} -> {new.get('values', {}).get(key, 'removed')}")
    members, attributes = new.get("members", {}), new.get("attributes", [])
    for key, text in old.get("members", {}).items():
        if key not in members and not (key in attributes and text.startswith("property")):
            out.append(f"{name}.{key}: removed")
    for key in old.get("attributes", ()):
        if key not in attributes and not members.get(key, "").startswith("property"):
            out.append(f"{name}.{key}: {'now a method' if key in members else 'removed'}")
    return out


class Breaks(NamedTuple):
    public: list[str]
    inner: list[str]
    provisional: list[str]
    hints: list[str]  # not breaks: type hints for the reviewer to read


def breaks(old: dict[str, Any], new: dict[str, Any]) -> Breaks:
    """The names of each part of the record that broke since `old`. A name that
    several doors offer is reported where it is described, not at each door."""
    out = Breaks([], [], [], [])
    was, now = ({**record["public"], **record["inner"]} for record in (old, new))

    def broken(name: str, entry: dict[str, Any]) -> list[str]:
        if name not in now:
            return [f"{name}: removed"]
        return entry_breaks(name, entry, now.get(now[name].get("same as"), now[name]))

    for name, entry in was.items():
        home = entry.get("same as")
        found = broken(name, was.get(home, entry))
        if home and name in now and broken(home, was[home]):
            continue
        if was.get(home, entry).get("tier"):
            out.provisional.extend(found)
        else:
            (out.public if name in old["public"] else out.inner).extend(found)
        if not home and name in now and "same as" not in now[name]:
            out.hints.extend(
                f"{label}: {was_text} -> {now_text}"
                for label, was_text, now_text, eased in signatures(name, entry, now[name])
                if eased != now_text and extends(was_text, eased)
            )
    return out


# The check ------------------------------------------------------------------


def exceptions(text: str) -> list[str]:
    return [line for line in text.splitlines() if line and not line.startswith("#")]


def at_commit(target: Path, ref: str, path: str) -> str | None:
    """A file as it is in a commit, or None if the commit does not have it."""
    git = ["git", "-C", str(target)]
    if subprocess.run([*git, "rev-parse", "--verify", "-q", f"{ref}^{{commit}}"], capture_output=True).returncode:
        raise SystemExit(f"{ref} is not a commit here, so there is nothing to compare with")
    shown = subprocess.run([*git, "show", f"{ref}:./{path}"], capture_output=True, text=True)
    return shown.stdout if shown.returncode == 0 else None


def compare_with_base(target: Path, ref: str, record: dict[str, Any], found: list[str], labels: Collection[str]) -> list[str]:
    """What fails because of the change since `ref`; the rest is printed."""
    failures: list[str] = []
    text = at_commit(target, ref, RECORD)
    if text is None:
        print(f"{ref} has no {RECORD}: this change adds it, so there are no breaks to look for")
    else:
        old = json.loads(text)
        since = breaks(old, record)
        for part in ("public", "inner", "provisional"):
            for line in getattr(since, part):
                print(f"{part} name changed: {line}")
        if since.hints:
            print("type hints changed; check that each still accepts what it did, and that a new one is right:")
            print("\n".join(f"  {line}" for line in since.hints))
            if os.environ.get("GITHUB_ACTIONS"):  # a note on the pull request itself
                note = "%0A".join(line.replace("%", "%25") for line in since.hints)
                print(f"::warning file={RECORD},title=Type hints changed::Check that each still accepts what it did, and that a new one is right.%0A{note}")
        if since.public and "breaking" not in labels:
            failures.append(
                f"{len(since.public)} public name(s) changed: deprecate first, then label the pull request `breaking`"
            )
        if since.inner and not {"breaking", "internal-breaking"} & set(labels):
            failures.append(
                f"{len(since.inner)} inner name(s) changed: change every use, then label the pull request `internal-breaking`"
            )
    text = at_commit(target, ref, EXCEPTIONS)
    if text is not None:
        before, now = (Counter(line.split()[0] for line in lines) for lines in (exceptions(text), found))
        failures += [f"{kind}: {before[kind]} exceptions before, {now[kind]} now; the list only shrinks"
                     for kind in now if now[kind] > before[kind]]
    return failures


def check(target: Path, record: dict[str, Any], found: list[str]) -> list[str]:
    """Where the tool's two committed files differ from its code."""
    failures = []
    path = target / RECORD
    recorded = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {"public": {}, "inner": {}}
    for part in ("public", "inner"):
        names = recorded[part].keys() | record[part].keys()
        for name in sorted(n for n in names if recorded[part].get(n) != record[part].get(n)):
            print(f"not as recorded: {name}")
            failures.append(name)
    if failures:
        failures = [f"{RECORD} is out of date in {len(failures)} place(s): run with --update"]
    path = target / EXCEPTIONS
    listed = exceptions(path.read_text(encoding="utf-8")) if path.is_file() else []
    new, fixed = sorted(set(found) - set(listed)), sorted(set(listed) - set(found))
    for line in new:
        print(f"new problem: {line}")
    for line in fixed:
        print(f"fixed, so delete its line: {line}")
    if new:
        failures.append(f"{len(new)} new door problem(s)")
    if fixed:
        failures.append(f"{len(fixed)} line(s) to delete from {EXCEPTIONS}")
    return failures


def update(target: Path, record: dict[str, Any], found: list[str]) -> None:
    (target / RECORD).parent.mkdir(parents=True, exist_ok=True)
    (target / RECORD).write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{RECORD}: {len(record['public'])} public names, {len(record['inner'])} inner names")
    path = target / EXCEPTIONS
    if found:
        head = "# Door problems still to fix (the development standard, api-stability). This list only shrinks.\n"
        path.write_text(head + "\n".join(found) + "\n", encoding="utf-8")
    else:
        path.unlink(missing_ok=True)
    print(f"{EXCEPTIONS}: {len(found)} problems")


def sibling_doors(siblings: dict[str, list[str]]) -> dict[str, dict[str, list[str] | None]]:
    """Each sibling's doors with the names they list, None where it is not installed."""
    out: dict[str, dict[str, list[str] | None]] = {}
    for package, doors in siblings.items():
        out[package] = {}
        for door in doors:
            try:
                out[package][door] = list(importlib.import_module(door).__all__)
            except (ImportError, AttributeError):
                out[package][door] = None
    return out


def values(repo: str | None, file: Path | None) -> tuple[str, list[str], dict[str, list[str]]]:
    """A repository's package, doors and siblings with doors, from its entry in
    repos.yml or, for one that is not listed there, from its own values file."""
    import yaml  # the shared workflow passes the values instead

    repos = yaml.safe_load((Path(__file__).resolve().parents[1] / "repos.yml").read_text())["repos"]
    if file is None and repo not in repos:
        raise SystemExit(f"{repo} is not in repos.yml; give --values, its .github/standard.yml")
    cfg = yaml.safe_load(file.read_text()) if file else repos[repo]
    return cfg["package"], doors_of(cfg), siblings_of(cfg, repos)


def doors_of(cfg: dict[str, Any]) -> list[str]:
    """A repository's public doors; the top-level package when it names none."""
    return (cfg.get("api") or {}).get("doors") or [cfg["package"]]


def siblings_of(cfg: dict[str, Any], repos: dict[str, Any]) -> dict[str, list[str]]:
    """The doors of every other repository that has taken up the check."""
    return {r["package"]: doors_of(r) for r in repos.values() if "api" in r and r["package"] != cfg.get("package")}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("target", type=Path, help="the tool's checkout; its package must be installed")
    ap.add_argument("--repo", help="take the values below from this repository's entry in repos.yml")
    ap.add_argument("--values", type=Path, help="the values file of a repository not listed there")
    ap.add_argument("--package", help="the import name")
    ap.add_argument("--doors", type=json.loads, help="JSON list of the public modules (default: the package)")
    ap.add_argument("--siblings", type=json.loads, default={}, help="JSON object of other tools' packages to their doors")
    ap.add_argument("--update", action="store_true", help="rewrite the two files")
    ap.add_argument("--base", help="also compare with this commit")
    ap.add_argument("--labels", type=json.loads, default=[], help="JSON list of the pull request's labels")
    args = ap.parse_args(argv)
    if sum(map(bool, (args.repo, args.values, args.package))) != 1:
        ap.error("give one of --repo, --values and --package")
    listed = args.repo or args.values
    package, doors, siblings = values(args.repo, args.values) if listed else (args.package, args.doors, args.siblings)
    target = args.target.resolve()
    source = Path(importlib.import_module(package).__file__ or "").resolve().parent
    if not source.is_relative_to(target):
        raise SystemExit(f"{package} is imported from {source}, not from {target}: install that checkout (pip install -e)")
    config = tomllib.loads((target / "pyproject.toml").read_text(encoding="utf-8")).get("tool", {}).get("public-api", {})
    record = compute(source, package, doors or [package], config.get("provisional", []))
    found = api_doors.problems(source, package, config.get("independent"), sibling_doors(siblings))
    if args.update:
        update(target, record, found)
        return 0
    failures = check(target, record, found)
    if args.base:
        failures += compare_with_base(target, args.base, record, found, args.labels)
    for line in failures:
        print(f"FAILED: {line}")
    if not failures:
        print(f"{len(record['public'])} public and {len(record['inner'])} inner names as recorded, {len(found)} listed door problems")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
