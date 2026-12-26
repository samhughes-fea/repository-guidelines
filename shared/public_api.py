"""Check a tool's public API: its record, its breaks since main, and its doors.

    python ../repository-guidelines/shared/public_api.py . --repo bem           # check
    python ../repository-guidelines/shared/public_api.py . --repo bem --update  # rewrite
    python shared/public_api.py . --package bem --doors '["bem"]' --base HEAD^1 [--breaking]

The first two forms run in a tool's environment, from its folder, and take the
values from repos.yml here (they need PyYAML); the third is the shared workflow
(reusable-api.yml). standards/api-stability.md has the rules. In the tool:

- tests/golden/public-api.json records every name in the `__all__` of each public
  door: a function's signature; a class's signature, methods, properties with
  their types, attributes and base classes, those inherited inside the package
  included; a constant's value. It also lists the names every directory's own
  door offers. The check fails when the record is not what the code gives.
- tests/golden/doors.txt lists the door problems (api_doors.py) that existed when
  the tool took up the check. A new problem fails, and so does a line that is
  fixed and still listed. With --base, the list may not grow for any kind.
- With --base, a public name that is removed or changed since that commit fails
  unless --breaking says the pull request carries the `breaking` label. Adding a
  name, a member or an optional last parameter is not a break. A change to what
  an inner directory offers is printed and does not fail.
- pyproject.toml may hold, in [tool.public-api], `provisional` (patterns of
  `module.name` that may still change without the label) and `independent` (a
  directory's siblings that must not import each other).
"""

from __future__ import annotations

import argparse
import ast
import enum
import functools
import hashlib
import importlib
import inspect
import json
import re
import subprocess
import sys
import textwrap
import tomllib
import warnings
from collections import Counter
from collections.abc import Collection, Sequence
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any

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


def signature(obj: Any) -> str:
    try:
        return tidy(str(inspect.signature(obj)))
    except (TypeError, ValueError):
        return ""


def is_plain(value: Any) -> bool:
    """Whether a value is made only of numbers, text and containers of them."""
    if isinstance(value, dict):
        return all(is_plain(k) and is_plain(v) for k, v in value.items())
    if isinstance(value, (list, tuple, set, frozenset)):
        return all(is_plain(v) for v in value)
    return type(value) in PLAIN


def value_text(value: Any) -> str:
    """A constant's value; its type alone when it is not plain."""
    kind = tidy(f"{type(value).__module__}.{type(value).__qualname__}").removeprefix("builtins.")
    if not is_plain(value):
        return kind
    if isinstance(value, (set, frozenset)):
        text = f"{kind}({sorted(value, key=repr)!r})"
    else:
        text = repr(value)
    if len(text) <= LONG:
        return text
    return f"{kind} of length {len(value)}, sha256 {hashlib.sha256(text.encode()).hexdigest()[:12]}"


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
        return {"kind": "module"}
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
    return {"kind": "constant", "value": value_text(obj)}


def compute(source: Path, package: str, doors: Sequence[str], provisional: Sequence[str] = ()) -> dict[str, Any]:
    """The record of `package`, which is importable and whose folder is `source`."""
    listed: dict[str, list[str]] = {}
    for door in doors:
        names = api_doors.door_names(api_doors.module_file(source, door))
        if not names:
            why = "has no __all__" if names is not None else "computes its __all__"
            raise SystemExit(f"{door} {why}: a public door lists its names one by one")
        listed[door] = names
    everything = {name for names in listed.values() for name in names}
    public: dict[str, Any] = {}
    for door, names in listed.items():
        module = importlib.import_module(door)
        for name in names:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", DeprecationWarning)
                entry = describe(getattr(module, name), name, package, everything)
            if any(fnmatchcase(f"{door}.{name}", pattern) for pattern in provisional):
                entry["tier"] = "provisional"
            public[f"{door}.{name}"] = entry
    unused = [p for p in provisional if not any(fnmatchcase(name, p) for name in public)]
    if unused:
        raise SystemExit(f"[tool.public-api] provisional matches no public name: {', '.join(unused)}")
    inner = {
        api_doors.label(d, source): sorted(api_doors.door_names(d / "__init__.py") or [])
        for d in api_doors.directories(source)
        if ".".join([package, *d.relative_to(source).parts]) not in doors
    }
    return {"public": dict(sorted(public.items())), "directories": inner}


# Breaks ---------------------------------------------------------------------


def split_top(text: str) -> list[str]:
    """Split at the commas that are not inside brackets or quotes."""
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
        elif ch == "," and depth == 0:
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


def entry_breaks(name: str, old: dict[str, Any], new: dict[str, Any]) -> list[str]:
    if old["kind"] != new["kind"]:
        return [f"{name}: {old['kind']} -> {new['kind']}"]
    out = []
    if new.get("tier") and not old.get("tier"):
        out.append(f"{name}: stable -> {new['tier']}")
    if old.get("value") != new.get("value"):
        out.append(f"{name}: value {old.get('value')} -> {new.get('value')}")
    if not extends(old.get("signature", ""), new.get("signature", "")):
        out.append(f"{name}: {old.get('signature')} -> {new.get('signature')}")
    out += [f"{name}: no longer a {b}" for b in old.get("bases", ()) if b not in new.get("bases", ())]
    for key, value in old.get("values", {}).items():
        if new.get("values", {}).get(key) != value:
            out.append(f"{name}.{key}: value {value} -> {new.get('values', {}).get(key, 'removed')}")
    members, attributes = new.get("members", {}), new.get("attributes", [])
    for key, text in old.get("members", {}).items():
        if key in members:
            if not extends(text, members[key]):
                out.append(f"{name}.{key}: {text} -> {members[key]}")
        elif not (key in attributes and text.startswith("property")):
            out.append(f"{name}.{key}: removed")
    for key in old.get("attributes", ()):
        if key not in attributes and not members.get(key, "").startswith("property"):
            out.append(f"{name}.{key}: {'now a method' if key in members else 'removed'}")
    return out


def breaks(old: dict[str, Any], new: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Breaks of the public names since `old`: (stable ones, provisional ones)."""
    stable: list[str] = []
    provisional: list[str] = []
    for name, entry in old["public"].items():
        found = entry_breaks(name, entry, new["public"][name]) if name in new["public"] else [f"{name}: removed"]
        (provisional if entry.get("tier") else stable).extend(found)
    return stable, provisional


def inner_changes(old: dict[str, Any], new: dict[str, Any]) -> list[str]:
    """Names an inner directory's door no longer offers."""
    return [
        f"{directory}: {name}"
        for directory, names in old["directories"].items()
        for name in names
        if name not in new["directories"].get(directory, ())
    ]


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


def compare_with_base(target: Path, ref: str, record: dict[str, Any], found: list[str], breaking: bool) -> list[str]:
    """What fails because of the change since `ref`; the rest is printed."""
    failures: list[str] = []
    text = at_commit(target, ref, RECORD)
    if text is None:
        print(f"{ref} has no {RECORD}: this change adds it, so there are no breaks to look for")
    else:
        old = json.loads(text)
        stable, provisional = breaks(old, record)
        for line in inner_changes(old, record):
            print(f"no longer offered inside the package: {line}")
        for line in provisional:
            print(f"provisional name changed: {line}")
        for line in stable:
            print(f"public name changed: {line}")
        if stable and not breaking:
            failures.append(
                f"{len(stable)} public name(s) changed: deprecate first, then label the pull request `breaking`"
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
    recorded = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {"public": {}, "directories": {}}
    for part in ("public", "directories"):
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
    print(f"{RECORD}: {len(record['public'])} public names, {len(record['directories'])} inner directories")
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


def values(repo: str) -> tuple[str, list[str], dict[str, list[str]]]:
    """A listed repository's package, doors and siblings with doors, from repos.yml."""
    import yaml  # the shared workflow passes the values instead

    repos = yaml.safe_load((Path(__file__).resolve().parents[1] / "repos.yml").read_text())["repos"]
    if repo not in repos:
        raise SystemExit(f"{repo} is not in repos.yml; give --package and --doors")
    return repos[repo]["package"], doors_of(repos[repo]), siblings_of(repos[repo], repos)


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
    ap.add_argument("--package", help="the import name")
    ap.add_argument("--doors", type=json.loads, help="JSON list of the public modules (default: the package)")
    ap.add_argument("--siblings", type=json.loads, default={}, help="JSON object of other tools' packages to their doors")
    ap.add_argument("--update", action="store_true", help="rewrite the two files")
    ap.add_argument("--base", help="also compare with this commit")
    ap.add_argument("--breaking", action="store_true", help="the pull request carries the `breaking` label")
    args = ap.parse_args(argv)
    if bool(args.repo) == bool(args.package):
        ap.error("give --repo or --package")
    package, doors, siblings = values(args.repo) if args.repo else (args.package, args.doors, args.siblings)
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
        failures += compare_with_base(target, args.base, record, found, args.breaking)
    for line in failures:
        print(f"FAILED: {line}")
    if not failures:
        print(f"{len(record['public'])} public names as recorded, {len(found)} listed door problems")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
