"""Checks of shared/public_api.py and shared/api_doors.py on small packages."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "shared"), str(ROOT / "scripts")]
import api_doors  # noqa: E402
import public_api  # noqa: E402
import render  # noqa: E402

THING = '''
from dataclasses import dataclass

LIMITS = {"low": 1.0}
_SECRET = 1

def area(b, h=1.0, *, scale=1.0) -> float:
    return b * h * scale

class _Shared:
    def inherited(self, x):
        return x

class Beam(_Shared):
    def __init__(self, length):
        self.length = length
        self._private = 0

    @property
    def mass(self) -> float:
        return 1.0

    @classmethod
    def unit(cls):
        return cls(1.0)

@dataclass
class Point:
    x: float
    y: float = 0.0

    def moved(self, by: float) -> float:
        return self.x + by

class Failed(ValueError):
    pass
'''


def write(root: Path, files: dict[str, str]) -> Path:
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    return root


@pytest.fixture
def tool(tmp_path: Path) -> Path:
    """A tool with one public door and one inner directory, committed."""
    names = ["Beam", "Failed", "LIMITS", "Point", "area"]
    write(tmp_path, {
        "pyproject.toml": "[project]\nname = 'toy'\n",
        "src/toy/__init__.py": f"from .inner import {', '.join(names)}\n__all__ = {names}\n",
        "src/toy/inner/__init__.py": f"from .thing import {', '.join(names)}\n__all__ = {names}\n",
        "src/toy/inner/thing.py": THING,
    })
    assert run(tmp_path, "--update")[0] == 0
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    commit(tmp_path)
    return tmp_path


def commit(root: Path) -> None:
    for args in (["add", "."], ["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "x"]):
        subprocess.run(["git", *args], cwd=root, check=True)


def run(root: Path, *args: str) -> tuple[int, str]:
    """The check in a process of its own, so each run imports the code afresh."""
    done = subprocess.run(
        [sys.executable, "-B", str(ROOT / "shared/public_api.py"), ".", "--package", "toy", "--doors", '["toy"]', *args],
        cwd=root, env={"PYTHONPATH": "src", "PATH": "/usr/bin:/bin"}, capture_output=True, text=True,
    )
    return done.returncode, done.stdout + done.stderr


def edit(root: Path, old: str, new: str, file: str = "src/toy/inner/thing.py") -> None:
    path = root / file
    assert old in path.read_text()
    path.write_text(path.read_text().replace(old, new))


def test_the_record_holds_what_a_caller_can_use(tool: Path) -> None:
    record = json.loads((tool / public_api.RECORD).read_text())
    beam = record["public"]["toy.Beam"]
    assert beam["signature"] == "(length)"
    assert beam["members"] == {"inherited": "(self, x)", "mass": "property -> float", "unit": "classmethod (cls)"}
    assert beam["attributes"] == ["length"]
    assert record["public"]["toy.LIMITS"]["value"] == "{'low': 1.0}"
    assert record["public"]["toy.Point"]["attributes"] == ["x", "y"]
    assert "ValueError" in record["public"]["toy.Failed"]["bases"]
    assert record["inner"]["toy.inner.Beam"] == {"same as": "toy.Beam"}
    assert record["inner"]["toy.inner.LIMITS"]["value"] == "{'low': 1.0}"
    assert run(tool, "--base", "HEAD")[0] == 0


@pytest.mark.parametrize(("old", "new", "said"), [
    ("def area(b, h=1.0,", "def area(b,", "toy.area"),
    ("h=1.0,", "h=2.0,", "toy.area"),
    ("def area(b, h=1.0,", "def area(b, t=0.0, h=1.0,", "toy.area"),  # h moves for a positional call
    ("scale=1.0)", "scale=1.0, shear)", "toy.area"),
    ("def inherited(self, x)", "def renamed(self, x)", "toy.Beam.inherited: removed"),
    ("self.length = length", "self.span = length", "toy.Beam.length: removed"),
    ("def mass(self) -> float", "def mass(self) -> tuple", "toy.Beam.mass"),
    ("    @property\n", "", "toy.Beam.mass"),
    ('"low": 1.0', '"low": 2.0', "toy.LIMITS: value"),
    ("Failed(ValueError)", "Failed(RuntimeError)", "toy.Failed: no longer a ValueError"),
])
def test_a_break_needs_the_label(tool: Path, old: str, new: str, said: str) -> None:
    edit(tool, old, new)
    code, out = run(tool)
    assert code == 1 and "out of date" in out
    assert run(tool, "--update")[0] == 0
    code, out = run(tool, "--base", "HEAD")
    assert code == 1 and f"public name changed: {said}" in out
    assert run(tool, "--base", "HEAD", "--labels", '["internal-breaking"]')[0] == 1
    code, out = run(tool, "--base", "HEAD", "--labels", '["breaking"]')
    assert code == 0 and said in out


@pytest.mark.parametrize(("old", "new"), [
    ("h=1.0, *,", "h=1.0, t=0.0, *,"),
    ("scale=1.0)", "scale=1.0, shear=0.0)"),
    ("class Beam(_Shared):", "class Beam(_Shared):\n    def extra(self):\n        pass\n"),
])
def test_an_addition_is_not_a_break(tool: Path, old: str, new: str) -> None:
    edit(tool, old, new)
    assert run(tool, "--update")[0] == 0
    assert run(tool, "--base", "HEAD")[0] == 0


HELD = """
import collections.abc
import enum
from pathlib import Path
from types import MappingProxyType

class ndarray:  # stands in for an array: the check reads these three from NumPy's
    def __init__(self, rows):
        self.rows, self.dtype, self.shape = rows, "float64", (len(rows),)

    def tolist(self):
        return self.rows

ndarray.__module__ = "numpy"

class Side(enum.Enum):
    LEFT = 1

class Case:
    def __init__(self):
        self.size = ndarray([1.0])
        self.side = Side.LEFT
        self.itself = self
        self._cache = object()

def solve(n):
    return n

SIGNS = ndarray([0.1 + 0.2, -0.0, -1.0])
CASE = Case()
TABLE = MappingProxyType({"solve": solve, "other": lambda n: n})
FOLDER = Path(__file__).parent
"""


@pytest.fixture
def holder(tool: Path) -> Path:
    """The tool with constants that are not plain values, in a committed record."""
    names = ["CASE", "FOLDER", "SIGNS", "TABLE"]
    write(tool, {"src/toy/held.py": HELD, "src/toy/__init__.py": f"from .held import {', '.join(names)}\n__all__ = {names}\n"})
    assert run(tool, "--update")[0] == 0
    commit(tool)
    return tool


def test_a_constant_is_recorded_with_what_it_holds(holder: Path) -> None:
    record = json.loads((holder / public_api.RECORD).read_text())["public"]
    assert record["toy.SIGNS"] == {
        "kind": "constant", "value": "numpy.ndarray", "content": "float64 (3,) [0.3, 0.0, -1.0]"}
    assert record["toy.CASE"]["content"] == {
        "itself": "toy.Case(itself=..., side=Side.LEFT, size=float64 (1,) [1.0])",
        "side": "Side.LEFT", "size": "float64 (1,) [1.0]"}
    assert record["toy.TABLE"]["content"] == "{'solve': function solve, 'other': function}"
    assert record["toy.FOLDER"]["value"] == "Path('toy')"


@pytest.mark.parametrize(("old", "new", "said"), [
    ("-1.0])", "1.0])", "toy.SIGNS: holds"),
    ("self.size = ndarray([1.0])", "self.size = ndarray([2.0])", "toy.CASE.size: value"),
    ("self.side =", "self.edge =", "toy.CASE.side: value Side.LEFT -> removed"),
    ('"solve": solve, ', "", "toy.TABLE: holds"),
])
def test_a_change_inside_a_constant_is_a_break(holder: Path, old: str, new: str, said: str) -> None:
    edit(holder, old, new, "src/toy/held.py")
    assert run(holder)[0] == 1
    run(holder, "--update")
    code, out = run(holder, "--base", "HEAD")
    assert code == 1 and f"public name changed: {said}" in out
    assert run(holder, "--base", "HEAD", "--labels", '["breaking"]')[0] == 0


@pytest.mark.parametrize(("old", "new"), [
    ("self._cache = object()", "self._store = 1"),
    ("self.side =", "self.more = 1\n        self.side ="),
    ("lambda n: n", "lambda n: n + 1"),
])
def test_what_a_constant_may_gain_or_hide(holder: Path, old: str, new: str) -> None:
    edit(holder, "        self.itself = self\n", "", "src/toy/held.py")
    run(holder, "--update")
    commit(holder)
    edit(holder, old, new, "src/toy/held.py")
    run(holder, "--update")
    assert run(holder, "--base", "HEAD")[0] == 0


MODULES = {
    "src/toy/__init__.py": "from . import codes\n__all__ = ['codes']\n",
    "src/toy/codes/__init__.py": "__all__ = ['one', 'two']\n",  # neither is imported yet
    "src/toy/codes/one.py": "import json\nfrom pathlib import Path\nif True:\n    ORDER = (0, 1)\n_hidden = 1\ndef read(path, digits=9):\n    pass\n",
    "src/toy/codes/two.py": "from . import one\n__all__ = ['one', 'write']\ndef write(path):\n    pass\ndef helper():\n    pass\n",
}


def test_a_listed_module_is_a_door(tool: Path) -> None:
    write(tool, MODULES)
    run(tool, "--update")
    commit(tool)
    record = json.loads((tool / public_api.RECORD).read_text())
    assert [n for n in record["public"] if n.startswith("toy.codes.")] == [
        "toy.codes.one", "toy.codes.one.ORDER", "toy.codes.one.read",
        "toy.codes.two", "toy.codes.two.one", "toy.codes.two.one.ORDER", "toy.codes.two.one.read", "toy.codes.two.write"]
    assert not [n for n in record["inner"] if n.startswith("toy.codes")]
    edit(tool, "digits=9", "digits=8", "src/toy/codes/one.py")
    edit(tool, "def write", "def gone", "src/toy/codes/two.py")
    edit(tool, ", 'write'", "", "src/toy/codes/two.py")
    run(tool, "--update")
    code, out = run(tool, "--base", "HEAD")
    assert code == 1 and "toy.codes.one.read: (path, digits=9) -> (path, digits=8)" in out
    assert "public name changed: toy.codes.two.write: removed" in out


def test_modules_that_list_each_other_end(tool: Path) -> None:
    write(tool, MODULES)
    write(tool, {"src/toy/codes/one.py": "from . import two\n__all__ = ['two']\n"})
    assert run(tool, "--update")[0] == 0


def test_another_packages_module_is_recorded_by_its_name(tool: Path) -> None:
    write(tool, {"src/toy/__init__.py": "import json as text\n__all__ = ['text']\n"})
    run(tool, "--update")
    commit(tool)
    edit(tool, "json", "csv", "src/toy/__init__.py")
    run(tool, "--update")
    assert "toy.text: holds json -> csv" in run(tool, "--base", "HEAD")[1]


def test_what_an_older_record_lacks_is_not_a_break(holder: Path) -> None:
    """The first rewrite with a script that records more needs no label."""
    write(holder, {name: text for name, text in MODULES.items() if "/codes/" in name})
    door = "src/toy/__init__.py"
    edit(holder, "\n__all__ = [", "\nfrom . import codes\n__all__ = ['codes', ", door)
    run(holder, "--update")
    path = holder / public_api.RECORD
    record = json.loads(path.read_text())
    for entry in record["public"].values():
        entry.pop("content", None)
    record["public"] = {n: e for n, e in record["public"].items() if not n.startswith("toy.codes.")}
    path.write_text(json.dumps(record))
    commit(holder)
    assert run(holder)[0] == 1  # out of date until it is rewritten
    run(holder, "--update")
    code, out = run(holder, "--base", "HEAD")
    assert code == 0 and "name changed" not in out


def test_a_changed_type_hint_is_shown_and_passes(tool: Path) -> None:
    edit(tool, "by: float)", "by: complex)")
    assert run(tool, "--update")[0] == 0
    code, out = run(tool, "--base", "HEAD")
    assert code == 0 and "name changed" not in out
    assert "type hints changed" in out and "toy.Point.moved: (self, by: float) -> float -> (self, by: complex) -> float" in out


def test_a_first_type_is_shown_and_passes(tool: Path) -> None:
    edit(tool, "def mass(self) -> float", "def mass(self)")
    run(tool, "--update")
    commit(tool)
    edit(tool, "def mass(self)", "def mass(self) -> float")
    edit(tool, "def __init__(self, length)", "def __init__(self, length: float) -> None")
    run(tool, "--update")
    code, out = run(tool, "--base", "HEAD")
    assert code == 0 and "name changed" not in out
    assert "toy.Beam.mass: property -> property -> float" in out and "toy.Beam: (length) -> (length: float)" in out


def test_the_hint_of_a_value_that_is_kept_is_a_break(tool: Path) -> None:
    edit(tool, "    x: float\n", "    x: complex\n")
    assert run(tool, "--update")[0] == 0
    code, out = run(tool, "--base", "HEAD")
    assert code == 1 and "public name changed: toy.Point: " in out


def test_moving_a_class_to_another_file_is_not_a_change(tool: Path) -> None:
    (tool / "src/toy/inner/thing.py").rename(tool / "src/toy/inner/moved.py")
    edit(tool, "from .thing", "from .moved", "src/toy/inner/__init__.py")
    assert run(tool, "--base", "HEAD")[0] == 0


def test_an_inner_name_is_frozen_too(tool: Path) -> None:
    offer = "from .thing import helper\n__all__ += ['helper']\n"
    edit(tool, "'area']\n", f"'area']\n{offer}", "src/toy/inner/__init__.py")
    edit(tool, "_SECRET = 1\n", "_SECRET = 1\n\ndef helper(a):\n    return a\n")
    run(tool, "--update")
    assert run(tool, "--base", "HEAD")[0] == 0  # added
    commit(tool)
    edit(tool, "def helper(a)", "def helper(a, b)")
    run(tool, "--update")
    code, out = run(tool, "--base", "HEAD")
    assert code == 1 and "inner name changed: toy.inner.helper: (a) -> (a, b)" in out and "public name" not in out
    for label in ("internal-breaking", "breaking"):
        assert run(tool, "--base", "HEAD", "--labels", f'["{label}"]')[0] == 0


def test_a_name_leaving_one_of_two_doors_breaks_only_there(tool: Path) -> None:
    edit(tool, "'area']", "]", "src/toy/__init__.py")
    run(tool, "--update")
    out = run(tool, "--base", "HEAD")[1]
    assert "public name changed: toy.area: removed" in out and "toy.inner.area" not in out


def test_a_deprecated_name_leaves_all_without_a_break(tool: Path) -> None:
    edit(tool, "'area']", "]\n__deprecated__ = {'area': 'toy.Beam'}", "src/toy/__init__.py")
    run(tool, "--update")
    assert json.loads((tool / public_api.RECORD).read_text())["public"]["toy.area"]["deprecated"] is True
    assert run(tool, "--base", "HEAD")[0] == 0
    commit(tool)
    edit(tool, "'area': 'toy.Beam'", "", "src/toy/__init__.py")
    run(tool, "--update")
    code, out = run(tool, "--base", "HEAD")
    assert code == 1 and "public name changed: toy.area: removed" in out


def test_a_door_has_what_it_lists(tool: Path) -> None:
    edit(tool, "'area']", "'area', 'gone']", "src/toy/inner/__init__.py")
    code, out = run(tool)
    assert code == 1 and "toy.inner lists gone" in out


def test_a_provisional_name_may_change(tool: Path) -> None:
    write(tool, {"pyproject.toml": "[tool.public-api]\nprovisional = ['toy.area']\n"})
    run(tool, "--update")
    code, out = run(tool, "--base", "HEAD")
    assert code == 1 and "toy.area: stable -> provisional" in out
    write(tool, {"pyproject.toml": "[tool.public-api]\nprovisional = ['toy.gone']\n"})
    code, out = run(tool)
    assert code == 1 and "matches no recorded name" in out


def test_door_exceptions_only_shrink(tool: Path) -> None:
    write(tool, {"src/toy/other.py": "from .inner.thing import area\n"})
    code, out = run(tool)
    assert code == 1 and "new problem: past-door other.py -> inner.thing" in out
    assert run(tool, "--update")[0] == 0
    commit(tool)
    write(tool, {"src/toy/third.py": "from .inner.thing import area\n"})
    run(tool, "--update")
    code, out = run(tool, "--base", "HEAD")
    assert code == 1 and "the list only shrinks" in out
    (tool / "src/toy/third.py").unlink()
    edit(tool, "from .inner.thing", "from .inner", "src/toy/other.py")
    code, out = run(tool)
    assert code == 1 and "delete its line" in out


def test_a_public_door_lists_its_names(tool: Path) -> None:
    write(tool, {"src/toy/__init__.py": "x = 1\n__all__ = [n for n in dir()]\n"})
    code, out = run(tool)
    assert code == 1 and "computes its __all__" in out


def test_an_unknown_base_fails(tool: Path) -> None:
    code, out = run(tool, "--base", "nowhere")
    assert code == 1 and "not a commit" in out


def test_door_problems(tmp_path: Path) -> None:
    source = write(tmp_path / "toy", {
        "__init__.py": "from .a import one\n__all__ = ['one']\n",
        "common.py": "_hidden = 1\n",
        "a/__init__.py": "from .deep import one\n__all__ = ['one', 'deep']\n",
        "a/deep.py": "from ..common import _hidden\nfrom ..b import two\nfrom ..a import one\none = 1\n",
        "b/__init__.py": "__all__ = ['two']\n__all__ += ['three']\ntwo = 1\n",
        "b/use.py": "from ..a import one, _x\nfrom ..a.deep import one as o\nfrom ..a import deep\n",
        "c/__init__.py": "",
        "c/lib.py": "from lam import Ply, _q, Hidden\nfrom lam.inner import z\nfrom lam import tables\nimport numpy\n",
        "d/__init__.py": "__all__ = sorted(globals())\n",
        "d/long.py": "# note\n" * 900 + "x = 1\n" * 1001,
    })
    siblings = {"lam": {"lam": ["Ply"], "lam.tables": None}}
    assert api_doors.problems(source, "toy", {".": ["a", "b"]}, siblings) == [
        "computed-door d",
        "dependent .: a -> b",
        "dependent .: b -> a",
        "long-file d/long.py",
        "no-door c",
        "past-door b/use.py -> a.deep",
        "private b/use.py -> a:_x",
        "sibling c/lib.py -> lam.inner",
        "sibling c/lib.py -> lam:Hidden",
        "sibling c/lib.py -> lam:_q",
        "two-way .: a <-> b",
    ]


@pytest.mark.parametrize(("old", "new", "fits"), [
    ("(a, b=1)", "(a, b=1, *, c=2)", True),
    ("(a, *, b)", "(a, *, c=1, b)", True),
    ("(a, *args)", "(a, b=1, *args)", False),
    ("(a, *, b)", "(a, *, b, c)", False),
    ("(a) -> int", "(a) -> str", False),
    ("(self)", "classmethod (self)", False),
    ("(a='x, y')", "(a='x, y', b=(1, 2))", True),
    ("(a, **k)", "(a)", False),
    ("", "", True),
])
def test_extends(old: str, new: str, fits: bool) -> None:
    assert public_api.extends(old, new) is fits


@pytest.mark.parametrize(("old", "new", "fits"), [
    ("(s: 'State') -> 'Load'", "(s: 'AnyState') -> 'Load'", True),
    ("(s: 'State')", "(s: 'AnyState', t: 'int' = 0)", True),
    ("(s: 'Optional[State]' = None)", "(s: 'Optional[AnyState]' = None)", True),
    ("(*s: 'int', **k: 'int')", "(*s: 'float', **k: 'float')", True),
    ("(p: 'Path')", "(p: 'str | Path')", True),
    ("(p)", "(p: 'str')", True),
    ("(p: 'str | Path')", "(p: 'Path')", False),
    ("(p: typing.Optional[int] = None)", "(p: int = None)", False),
    ("(m: \"Literal['a=b', 'c:d']\" = 'c:d')", "(m: \"Literal['c:d']\" = 'c:d')", False),
    ("(m: 'dict[str, int | None]')", "(m: 'dict[str, float | None]')", True),
    ("(p: 'int' = 1)", "(p: 'float' = 2)", False),
    ("(p: 'int')", "(q: 'int')", False),
    ("(a: 'int', b: 'int')", "(b: 'int', a: 'int')", False),
    ("(p: 'int') -> 'int'", "(p: 'int') -> 'float'", False),
    ("(kept: 'int')", "(kept: 'int | None')", False),
    ("(kept)", "(kept: 'int')", True),
    ("(kept=1)", "(kept: 'int' = 2)", False),
    ("(p)", "(p) -> 'int'", True),
    ("(p)", "(p: 'str', q=1) -> 'int'", True),
    ("(p)", "(q) -> 'int'", False),
    ("(p) -> 'int'", "(p)", False),
    ("classmethod (cls)", "classmethod (cls) -> 'Beam'", True),
    ("property", "property -> float", True),
    ("property -> int", "property -> float", False),
    ("property -> float", "property", False),
    ("property", "(self) -> float", False),
])
def test_which_hints_may_change(old: str, new: str, fits: bool) -> None:
    assert public_api.extends(old, public_api.with_old_hints(old, new, {"kept"})) is fits


def test_text_is_the_same_on_every_version() -> None:
    assert public_api.tidy("(p: pathlib._local.Path = <f at 0x7f1>)") == "(p: pathlib.Path = <f>)"
    assert public_api.tidy("numpy.ndarray[tuple[Any, ...], numpy.dtype[numpy.float64]]") == "NDArray[numpy.float64]"
    assert public_api.value_text({"b", "a"}) == "set(['a', 'b'])"
    assert public_api.signature(lambda a=frozenset({"b", "a"}): a) == "(a=frozenset(['a', 'b']))"
    assert public_api.signature(lambda p=Path("/home/me/tool/data.yml"): p) == "(p=Path('data.yml'))"
    assert public_api.signature(lambda p=Path("data/a.yml"): p) == "(p=Path('data/a.yml'))"
    assert public_api.value_text(list(range(500))) != public_api.value_text(list(range(1, 501)))


def test_the_workflow_reaches_only_repositories_with_api(tmp_path: Path) -> None:
    values = {"profile": "python-package", "package": "toy", "python": ["3.11"], "scopes": {"a": "A"}}
    caller = render.API_WORKFLOW
    assert caller not in render.plan("toy", tmp_path, "samhughes-fea", values).files
    text = render.plan("toy", tmp_path, "samhughes-fea", {**values, "api": {"doors": ["toy", "toy.io"]}}).files[caller]
    job = yaml.safe_load(text)["jobs"]["api"]
    assert json.loads(job["with"]["doors"]) == ["toy", "toy.io"]
    assert isinstance(json.loads(job["with"]["siblings"]), dict)
    shared = yaml.safe_load((ROOT / ".github/workflows/reusable-api.yml").read_text())
    assert job["with"].keys() <= shared[True]["workflow_call"]["inputs"].keys()  # YAML reads `on` as True
    assert re.fullmatch(r".*/reusable-api\.yml@[0-9a-f]{40}", job["uses"])


def test_siblings_are_the_other_repositories_with_api() -> None:
    repos = {"a": {"package": "a", "api": {}}, "b": {"package": "b"}, "c": {"package": "c", "api": {"doors": ["c.x"]}}}
    assert public_api.siblings_of(repos["b"], repos) == {"a": ["a"], "c": ["c.x"]}
    assert public_api.siblings_of(repos["a"], repos) == {"c": ["c.x"]}


def test_values_of_a_repository_not_listed(tmp_path: Path) -> None:
    file = tmp_path / "standard.yml"
    file.write_text("repo: toy\npackage: toy\napi: {doors: [toy, toy.io]}\n")
    package, doors, siblings = public_api.values(None, file)
    assert (package, doors) == ("toy", ["toy", "toy.io"]) and "bem" in siblings
    assert public_api.values("bem", None)[:2] == ("bem", ["bem"])
    with pytest.raises(SystemExit, match="--values"):
        public_api.values("toy", None)


def test_api_doors_belong_to_the_package() -> None:
    repos = yaml.safe_load((ROOT / "repos.yml").read_text())["repos"]
    for name, cfg in repos.items():
        for door in public_api.doors_of(cfg) if "api" in cfg else []:
            assert door.split(".")[0] == cfg["package"], f"{name}: {door}"
