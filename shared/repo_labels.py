"""Build one repository's labels for the shared label-sync (standards/labels.md).

    AREAS='{"sdf": "Signed distance fields (sdf/)"}' LABELS='[]' \\
        python3 shared/repo_labels.py shared/labels.base.yml > .repo-labels.yml

Reads the repository's scopes (AREAS, a JSON object of scope to description)
and its own labels (LABELS, a JSON list of {name, color, description}) from the
environment, and prints them as a label file: one `area: <scope>` label per
scope, then the repository's own labels. JSON is YAML, so the output is read by
the label-sync action as it is. Runs in the shared workflow with the standard
library only.

Exits 1 when a value breaks the rules: a scope that is not lower-case words
joined by hyphens, a label without a name or a six-digit colour, or a label
that is already in the shared file (the shared file is its one home).
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

AREA_COLOUR = "fef2c0"
SCOPE_RE = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
COLOUR_RE = re.compile(r"[0-9a-f]{6}")
BASE_NAME_RE = re.compile(r"^- name: (.+?)\s*$", re.M)


def base_names(text: str) -> set[str]:
    """The label names in the shared file (one `- name:` line each)."""
    return {name.strip("\"'") for name in BASE_NAME_RE.findall(text)}


def area_label(scope: str, description: str) -> dict[str, str]:
    return {"name": f"area: {scope}", "color": AREA_COLOUR, "description": description}


def build(areas: dict[str, str], labels: list[dict[str, str]], shared: set[str]) -> list[dict[str, str]]:
    errors: list[str] = []
    out: list[dict[str, str]] = []
    if not isinstance(areas, dict) or not areas:
        errors.append("areas must be a JSON object with at least one scope")
        areas = {}
    for scope, description in areas.items():
        if not SCOPE_RE.fullmatch(scope):
            errors.append(f"scope {scope!r} is not lower-case words joined by hyphens")
        if not isinstance(description, str) or not description.strip():
            errors.append(f"scope {scope!r} has no description")
            description = ""
        out.append(area_label(scope, description))
    if not isinstance(labels, list):
        errors.append("labels must be a JSON list")
        labels = []
    for label in labels:
        name = label.get("name", "") if isinstance(label, dict) else ""
        if not name:
            errors.append(f"label {label!r} has no name")
            continue
        if not COLOUR_RE.fullmatch(str(label.get("color", ""))):
            errors.append(f"label {name!r} needs a six-digit lower-case hex colour")
        if name.startswith("area: "):
            errors.append(f"label {name!r}: area labels come from the scopes")
        out.append({"name": name, "color": str(label.get("color", "")), "description": str(label.get("description", ""))})
    for label in out:
        if label["name"] in shared:
            errors.append(f"label {label['name']!r} is in the shared file; do not repeat it")
    names = [label["name"] for label in out]
    for name in sorted({n for n in names if names.count(n) > 1}):
        errors.append(f"label {name!r} is given twice")
    if errors:
        raise ValueError("\n".join(errors))
    return out


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        areas = json.loads(os.environ.get("AREAS", "{}") or "{}")
        labels = json.loads(os.environ.get("LABELS", "[]") or "[]")
        result = build(areas, labels, base_names(Path(args[0]).read_text()))
    except (ValueError, json.JSONDecodeError) as exc:
        for line in str(exc).splitlines():
            print(f"::error::{line}")
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
