"""Checks of the shared rule checks (reusable-rules.yml): shared/blade_results.py,
shared/bug_log_fields.py and shared/downstream_names.py. Every number and entry
here is invented."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "shared"), str(ROOT / "scripts")]
import blade_results  # noqa: E402
import bug_log_fields  # noqa: E402
import downstream_names  # noqa: E402
import render  # noqa: E402

BLADE = "RM" + "1"  # split, so that this file does not name a design next to numbers
SAID = "blade-numbers: published, Author 2020, Table 3"


def repo(root: Path, files: dict[str, str | bytes]) -> Path:
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text if isinstance(text, bytes) else text.encode())
    if not (root / ".git").exists():
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    return root


def commit(root: Path) -> str:
    who = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", *who, "commit", "-qm", "x"], cwd=root, check=True)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True).stdout.strip()


# Results for published blades ------------------------------------------------


@pytest.mark.parametrize(
    ("name", "text", "lines"),
    [
        ("a.md", f"The {BLADE} blade weighs 123.4 kg.\n", [1]),
        ("a.md", f"The {BLADE} blade is a public design.\n", []),
        ("a.md", "The blade weighs 123.4 kg.\n", []),
        ("a.md", f"See {BLADE} in v1.2.3, section 4.2 and [x](https://e.org/1.5).\n", []),
        # The heading names it, so the section below is about it, and the next is not.
        ("a.md", f"# T\n\n## {BLADE}\n\nText.\n\n### Mass\n\n| m | 12.5 |\n\n## Other\n\n7.5 kg\n", [9]),
        # A table belongs to the paragraph before it; a list item stands alone.
        ("a.md", f"The {BLADE} blade:\n\n| m | 12.5 |\n", [3]),
        ("a.md", f"- The {BLADE} blade.\n- A tube of 12.5 kg.\n", []),
        ("a.md", f"<!-- {SAID} -->\nThe {BLADE} blade weighs 123.4 kg.\n", []),
        ("a.md", f"<!-- {SAID} -->\n\nThe {BLADE} blade weighs 123.4 kg.\n", []),
        ("a.md", f"<!-- {SAID} -->\n\nThe {BLADE} blade.\n\nIts {BLADE} mass is 123.4 kg.\n", [5]),
        ("a.md", f"<!-- blade-numbers: public-inputs, the rotor's report -->\nThe {BLADE} blade: 123.4 kg.\n", []),
        ("a.md", f"<!-- blade-numbers: computed, our run -->\nThe {BLADE} blade: 123.4 kg.\n", [2]),
        ("a.md", f"<!-- blade-numbers: published -->\nThe {BLADE} blade: 123.4 kg.\n", [2]),
        ("t.py", f"def test_{BLADE.lower()}_mass():\n    assert mass() == 123.4\n", [2]),
        ("t.py", f"# {SAID}\ndef test_{BLADE.lower()}_mass():\n    assert mass() == 123.4\n", []),
        ("t.py", f"def test_{BLADE.lower()}():\n    assert abs(x) < 1e-6 * 0.5\n\n\ndef test_tube():\n    assert 123.4\n", []),
        (f"{BLADE.lower()}/r.csv", "z,m\n1,2.5\n", [2]),
        (f"{BLADE.lower()}/span.png", b"\x89PNG\xff", [1]),
        ("span.png", b"\x89PNG\xff", []),
    ],
)
def test_blade_numbers_say_where_they_come_from(tmp_path: Path, name: str, text: str | bytes, lines: list[int]) -> None:
    assert [p.line for p in blade_results.check(repo(tmp_path, {name: text}))] == lines


def test_blade_files_without_comments_are_listed(tmp_path: Path) -> None:
    folder = BLADE.lower()
    repo(tmp_path, {
        f"{folder}/a.csv": "1.5\n", f"{folder}/b.csv": "1.5\n", f"{folder}/in/c.csv": "1.5\n",
        blade_results.LIST: f"# path | origin | source\n{folder}/* | published | Author 2020\ngone.csv | published | Author 2020\n{folder}/in/c.csv | computed | ours\n",
    })
    found = [(p.path, p.line) for p in blade_results.check(tmp_path)]
    assert found == [(blade_results.LIST, 3), (blade_results.LIST, 4), (f"{folder}/in/c.csv", 1)]


def test_blade_report_quotes_no_number(tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    root = repo(tmp_path / "r", {"a.md": f"The {BLADE} blade weighs 98765.4 kg.\n"})
    assert blade_results.main([str(root)]) == 0, "a warning does not fail"
    assert blade_results.main([str(root), "--mode", "block"]) == 1
    out = capsys.readouterr().out + summary.read_text()
    assert "::warning file=a.md,line=1::" in out and "::error file=a.md,line=1::" in out
    assert "98765" not in out


def test_this_repository_says_where_blade_numbers_come_from() -> None:
    assert blade_results.check(ROOT) == []


# Bug log fields --------------------------------------------------------------

FOUND = "**Symptom.** S\n\n**Evidence:** E\n\n**Affected versions.** v0.1.0\n\n**Effect on results.** {effect}\n\nIssue #7.\n\n"
FIXED = "**Root cause.** C\n\n#### Fix\n\nF\n\n**Verification.** `test_x`\n\nPR #8.\n\n"
WRONG = "**Why the tests missed it.** W\n\n**Similar code.** None\n\n**Check that now catches it.** `test_x`\n\n"


def entry(status: str, body: str) -> str:
    return f"# Log\n\n| [AB-001](#ab-001) | area | {status} |\n\n## Area (AB)\n\n### AB-001: a title\n\n{body}"


@pytest.mark.parametrize(
    ("text", "gone"),
    [
        (entry("Open", FOUND.format(effect="not yet known")), None),
        (entry("Open", "**Symptom.** S\n\nIssue #7.\n"), "Evidence, Affected versions, Effect on results"),
        (entry("Open", FOUND.format(effect="").replace("Issue #7.", "")), "Effect on results, the issue"),
        (entry("Fixed", FOUND.format(effect="none, a crash") + FIXED), None),
        (entry("Fixed", FOUND.format(effect="none")), "Root cause, Fix, Verification, the pull request"),
        (entry("Fixed", FOUND.format(effect="2% low") + FIXED), "Why the tests missed it, Similar code, Check that now catches it"),
        (entry("Fixed", FOUND.format(effect="2% low") + FIXED + WRONG), None),
        # A status line in the entry wins over the index.
        (entry("Fixed", "**Status:** Open\n\n" + FOUND.format(effect="none")), None),
        ("| AB-001 | in the index only, #7 | Open |\n", "Symptom, Evidence, Affected versions, Effect on results"),
    ],
)
def test_new_bug_log_entries_carry_the_fields(tmp_path: Path, text: str, gone: str | None) -> None:
    page = "docs/d/D6_bug_log.md"
    base = commit(repo(tmp_path, {page: "# Log\n"}))
    repo(tmp_path, {page: text})
    problems = bug_log_fields.check(tmp_path, base)
    assert [p.text for p in problems] == ([f"new entry AB-001 leaves out: {gone}"] if gone else [])


def test_old_bug_log_entries_are_left_alone_even_when_moved(tmp_path: Path) -> None:
    base = commit(repo(tmp_path, {"docs/d/D6_bug_log.md": entry("Open", "Old.\n")}))
    (tmp_path / "docs/d/D6_bug_log.md").unlink()
    repo(tmp_path, {"docs/d/D6_bug_log/area.md": entry("Fixed", "Old.\n")})
    assert bug_log_fields.check(tmp_path, base) == []


def test_bug_log_fields_are_the_standards() -> None:
    text = (ROOT / "standards/documentation.md").read_text()
    table = text.split("## Bug and feature logs")[1].split("| When | Required fields |")[1].split("\n\n")[0]
    rows = [re.findall(r"\*\*([^*]+)\*\*", line.split("|")[2]) for line in table.splitlines() if line.startswith("| ")]
    found, fix, resolved, wrong = rows
    assert [f for f in found if f != "Open"] == list(bug_log_fields.FOUND)
    # The fix confirms two fields of the first row, and Fixed is the status.
    assert [f for f in fix + resolved if f not in (*bug_log_fields.FOUND, "Fixed")] == list(bug_log_fields.FIXED)
    assert wrong == list(bug_log_fields.WRONG_RESULT)
    title = yaml.safe_load((ROOT / ".github/workflows/reusable-pr-title.yml").read_text())
    assert title[True]["workflow_call"]["inputs"]["bug-log"]["default"] == bug_log_fields.PAGES


# Downstream names ------------------------------------------------------------


def test_downstream_names_are_found_in_src_and_tests(tmp_path: Path) -> None:
    repo(tmp_path, {
        "src/p/a.py": "# upper_tool reads this\n# not my_upper_tools\n",
        "src/p/README.md": "For Upper-Tool.\n",
        "tests/test_import_boundary.py": "FORBIDDEN = {'upper_tool'}\n",
        "docs/u/x.md": "upper_tool uses this.\n",
    })
    found = [(p.path, p.line) for p in downstream_names.check(tmp_path, ["upper-tool", "upper_tool"])]
    assert found == [("src/p/README.md", 1), ("src/p/a.py", 1)]
    assert downstream_names.check(tmp_path, []) == []


def test_downstream_is_the_layers_above_and_the_orchestrators(monkeypatch: pytest.MonkeyPatch) -> None:
    data = {"checks": {}, "orchestrators": ["pipe"], "repos": {
        "low": {"layer": 1, "package": "low"}, "one-a": {"layer": 2, "package": "one_a"},
        "one-b": {"layer": 2, "package": "one_b"}, "top": {"layer": 3, "package": "top_pkg"},
    }}
    monkeypatch.setattr(render, "load_repos", lambda: data)
    assert render.downstream("one-a") == ["pipe", "top", "top_pkg"]
    assert render.downstream("top") == ["pipe"]
    assert render.downstream("pipe") == []


# The caller ------------------------------------------------------------------


def test_caller_passes_the_modes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    data = render.load_repos()
    data["checks"]["bug-log-fields"] = "block"
    monkeypatch.setattr(render, "load_repos", lambda: data)
    render.main(["--repo", "bem", "--target", str(tmp_path)])
    job = yaml.safe_load((tmp_path / ".github/workflows/rules.yml").read_text())["jobs"]["rules"]
    shared = yaml.safe_load((ROOT / ".github/workflows/reusable-rules.yml").read_text())
    assert set(job["with"]) == set(shared[True]["workflow_call"]["inputs"])
    assert set(data["checks"]) == set(shared["jobs"])
    assert job["with"]["bug-log-fields"] == "block" and job["with"]["blade-results"] == "warn"
    data["checks"]["bug-log-fields"] = "maybe"
    with pytest.raises(SystemExit):
        render.main(["--repo", "bem", "--target", str(tmp_path)])
