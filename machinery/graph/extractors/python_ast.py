"""Extract symbols and typed edges from a tree of Python files.

Usage: python3 -I python_ast.py <root> [<source dir>...]

Prints one JSON document: {"modules": [...]} where each module lists its
classes, functions and methods (with signatures, docstrings, line numbers and
visibility), its imports (resolved to dotted module or symbol ids), and the
names it calls or references. Resolution of calls and references to symbol ids
happens in the Node extractor, which sees every module at once.

Standard library only; the file is run with -I so nothing on the target's path
can shadow it.
"""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path


def module_id(root: Path, path: Path) -> str:
    rel = path.relative_to(root).with_suffix("")
    parts = list(rel.parts)
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> tuple[str, bool]:
    """The signature as text, and whether every parameter and the return are annotated."""
    args = node.args
    params = []
    annotated = True
    every = args.posonlyargs + args.args + args.kwonlyargs
    defaults = [None] * (len(args.posonlyargs + args.args) - len(args.defaults)) + list(args.defaults)
    defaults += list(args.kw_defaults)
    for i, a in enumerate(every):
        text = a.arg
        if a.annotation is not None:
            text += f": {ast.unparse(a.annotation)}"
        elif a.arg not in ("self", "cls"):
            annotated = False
        d = defaults[i] if i < len(defaults) else None
        if d is not None:
            text += f" = {ast.unparse(d)}"
        params.append(text)
    if args.vararg:
        params.insert(len(args.posonlyargs + args.args), "*" + args.vararg.arg)
    if args.kwarg:
        params.append("**" + args.kwarg.arg)
    ret = ""
    if node.returns is not None:
        ret = f" -> {ast.unparse(node.returns)}"
    elif node.name != "__init__":
        annotated = False
    return f"({', '.join(params)}){ret}", annotated


def first_line(doc: str | None) -> str | None:
    if not doc:
        return None
    return doc.strip().splitlines()[0].strip() or None


class Collector(ast.NodeVisitor):
    """Collects calls and references made inside one function or class body."""

    def __init__(self) -> None:
        self.calls: set[str] = set()
        self.refs: set[str] = set()

    @staticmethod
    def dotted(node: ast.AST) -> str | None:
        parts = []
        while isinstance(node, ast.Attribute):
            parts.append(node.attr)
            node = node.value
        if isinstance(node, ast.Name):
            parts.append(node.id)
            return ".".join(reversed(parts))
        return None

    def visit_Call(self, node: ast.Call) -> None:
        name = self.dotted(node.func)
        if name:
            self.calls.add(name)
        self.generic_visit(node)

    def visit_Name(self, node: ast.Name) -> None:
        if isinstance(node.ctx, ast.Load):
            self.refs.add(node.id)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        name = self.dotted(node)
        if name and isinstance(node.ctx, ast.Load):
            self.refs.add(name)
        self.generic_visit(node)


def function_record(node, mod: str, parent: str | None, kind: str) -> dict:
    sig, annotated = signature(node)
    c = Collector()
    for stmt in node.body:
        c.visit(stmt)
    for d in node.args.defaults + [a.annotation for a in node.args.args if a.annotation is not None]:
        c.visit(d)
    if node.returns is not None:
        c.visit(node.returns)
    qual = f"{parent}.{node.name}" if parent else node.name
    return {
        "kind": kind,
        "name": node.name,
        "qualname": qual,
        "signature": sig,
        "annotated": annotated,
        "docstring": first_line(ast.get_docstring(node)),
        "line": node.lineno,
        "end_line": node.end_lineno,
        "public": not node.name.startswith("_") or (node.name.startswith("__") and node.name.endswith("__")),
        "calls": sorted(c.calls - {node.name}),
        "refs": sorted(c.refs - c.calls),
    }


def resolve_relative(mod: str, is_package: bool, level: int, target: str | None) -> str:
    base = mod.split(".") if is_package else mod.split(".")[:-1]
    if level > 1:
        base = base[: len(base) - (level - 1)]
    return ".".join([*base, *([target] if target else [])])


def extract(root: Path, path: Path) -> dict:
    text = path.read_text(encoding="utf-8-sig")  # Python accepts a byte-order mark
    tree = ast.parse(text, filename=str(path))
    mod = module_id(root, path)
    is_package = path.name == "__init__.py"
    imports = []
    symbols = []
    for node in tree.body:
        if isinstance(node, ast.Import):
            for a in node.names:
                imports.append({"module": a.name, "name": None, "alias": a.asname or a.name.split(".")[0], "line": node.lineno})
        elif isinstance(node, ast.ImportFrom):
            target = resolve_relative(mod, is_package, node.level, node.module) if node.level else node.module
            for a in node.names:
                imports.append({"module": target, "name": a.name, "alias": a.asname or a.name, "line": node.lineno})
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            symbols.append(function_record(node, mod, None, "function"))
        elif isinstance(node, ast.ClassDef):
            c = Collector()
            for b in node.bases:
                c.visit(b)
            fields = []
            for stmt in node.body:
                if isinstance(stmt, ast.AnnAssign):
                    c.visit(stmt.annotation)
                    if stmt.value is not None:
                        c.visit(stmt.value)
                    if isinstance(stmt.target, ast.Name):
                        fields.append(f"{stmt.target.id}: {ast.unparse(stmt.annotation)}")
            symbols.append(
                {
                    "kind": "class",
                    "name": node.name,
                    "qualname": node.name,
                    "signature": f"({', '.join(fields)})" if fields else "",
                    "annotated": True,
                    "docstring": first_line(ast.get_docstring(node)),
                    "line": node.lineno,
                    "end_line": node.end_lineno,
                    "public": not node.name.startswith("_"),
                    "calls": sorted(c.calls),
                    "refs": sorted(c.refs - c.calls),
                }
            )
            for stmt in node.body:
                if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    symbols.append(function_record(stmt, mod, node.name, "method"))
    all_names = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets):
            if isinstance(node.value, (ast.List, ast.Tuple)):
                all_names = [e.value for e in node.value.elts if isinstance(e, ast.Constant)]
    return {
        "id": mod,
        "file": path.relative_to(root).as_posix(),
        "package": is_package,
        "docstring": first_line(ast.get_docstring(tree)),
        "lines": len(text.splitlines()),
        "all": all_names,
        "imports": imports,
        "symbols": symbols,
    }


def main(argv: list[str]) -> int:
    root = Path(argv[1]).resolve()
    sources = [root / s for s in argv[2:]] or [root]
    modules = []
    for src in sources:
        for path in sorted(src.rglob("*.py")):
            if any(part.startswith(".") or part in ("__pycache__", "node_modules") for part in path.relative_to(root).parts):
                continue
            # Test trees are not packages on the import path; their ids keep the
            # directory name so they never collide with the code they test.
            base = root if src.name in ("tests", "test") else src
            rec = extract(base, path)
            rec["file"] = path.relative_to(root).as_posix()
            modules.append(rec)
    json.dump({"modules": modules}, sys.stdout, indent=None, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
