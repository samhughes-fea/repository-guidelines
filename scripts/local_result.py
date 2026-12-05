"""Post the `tests / result` check from a local pytest run, when Actions cannot.

    GH_TOKEN=... python scripts/local_result.py --repo-dir ../shell-fem --pr 123

The fallback for a pull request whose `tests` workflow cannot run (GitHub
Actions is down, or the account is out of minutes). In a clean checkout of the
pull request's head commit it runs the repository's whole test suite, slow
tests included, and, if every test passes and you confirm, posts a commit
status named `tests / result` with state success on that commit, so the `main`
ruleset's required check is met.

It refuses when the checkout is not exactly the head commit or has local
changes, when the pull request is not open, and when Actions has already
reported `tests / result` as failed on that commit. It never posts a failure.
`--dry-run` stops before posting; `--yes` skips the question.

The token needs, on the tool repository: Commit statuses read and write, Pull
requests read, Checks read, Contents read.

Rules: standards/ci.md#when-actions-cannot-run.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from pathlib import Path

API = "https://api.github.com"
CONTEXT = "tests / result"

# Request: (method, path, body) -> (status, json). Injected so tests need no network.
Request = Callable[[str, str, "dict | None"], tuple[int, object]]


class Refused(Exception):
    """A reason not to run the tests or not to post the status."""


def http_request(token: str | None) -> Request:
    def call(method: str, path: str, body: dict | None = None) -> tuple[int, object]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "standard-local-result",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(API + path, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.status, json.loads(resp.read() or b"null")
        except urllib.error.HTTPError as err:
            return err.code, None

    return call


def parse_remote(url: str) -> tuple[str, str]:
    """owner and name of a github.com remote, in HTTPS or SSH form."""
    m = re.search(r"github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?/?$", url.strip())
    if not m:
        raise Refused(f"origin is not a GitHub repository: {url.strip()}")
    return m.group(1), m.group(2)


def git_output(repo_dir: Path, *args: str) -> str:
    """Standard output of a git command run in the tool repository's checkout."""
    return subprocess.run(
        ["git", "-C", str(repo_dir), *args], check=True, capture_output=True, text=True
    ).stdout


def check_checkout(head: str, local: str, porcelain: str, pr: int) -> None:
    """The checkout must be the pull request's head commit with nothing changed."""
    if local != head:
        raise Refused(
            f"the checkout is at {local[:12]}, not the pull request's head {head[:12]}. Run:\n"
            f"  git fetch origin pull/{pr}/head && git checkout --detach FETCH_HEAD"
        )
    if porcelain.strip():
        raise Refused(
            "the checkout has local changes or untracked files, which the tests would see "
            "but the commit does not carry:\n" + porcelain.rstrip()
        )


def existing_result(check_runs: list[dict], statuses: list[dict]) -> str | None:
    """'passed' when the commit already has a passing `tests / result`, None when
    it has none yet or one still running. Refuses when Actions reported a failure:
    the fallback is for a run that cannot happen, not for overruling one that failed."""
    for run in check_runs:
        if run.get("name") != CONTEXT or run.get("status") != "completed":
            continue
        if run.get("conclusion") in ("success", "neutral", "skipped"):
            return "passed"
        raise Refused(
            f"Actions reported `{CONTEXT}` as {run.get('conclusion')} on this commit "
            f"({run.get('html_url', 'see the pull request')}). Fix the failure; "
            "a local run does not overrule it."
        )
    # The combined-status listing is newest first; the newest one per context counts.
    for status in statuses:
        if status.get("context") == CONTEXT:
            return "passed" if status.get("state") == "success" else None
    return None


def pytest_command(python: str, repo_dir: Path, extra: list[str]) -> list[str]:
    cmd = [python, "-m", "pytest", "-q"]
    has_xdist = subprocess.run(
        [python, "-c", "import xdist"], cwd=repo_dir, capture_output=True
    ).returncode == 0
    if has_xdist:
        cmd += ["-n", "auto"]
    return cmd + extra


def get_json(request: Request, path: str) -> object:
    """The JSON body of a GET that must succeed; refuses on any other status."""
    status, data = request("GET", path, None)
    if status != 200:
        raise Refused(f"GitHub answered HTTP {status} for {path}; check the token and its permissions")
    return data


def post_local_result(args: argparse.Namespace, request: Request, confirm: Callable[[str], bool]) -> int:
    """Check the pull request and checkout, run pytest, and post the status if it passes."""
    repo_dir = Path(args.repo_dir).resolve()
    owner, name = parse_remote(git_output(repo_dir, "remote", "get-url", args.remote))
    base = f"/repos/{owner}/{name}"

    pr = get_json(request, f"{base}/pulls/{args.pr}")
    assert isinstance(pr, dict)
    if pr.get("state") != "open":
        raise Refused(f"pull request #{args.pr} is {pr.get('state')}, not open")
    head = pr["head"]["sha"]

    check_checkout(head, git_output(repo_dir, "rev-parse", "HEAD").strip(),
                   git_output(repo_dir, "status", "--porcelain", "--untracked-files=all"), args.pr)

    query = urllib.parse.urlencode({"check_name": CONTEXT})
    runs = get_json(request, f"{base}/commits/{head}/check-runs?{query}")
    combined = get_json(request, f"{base}/commits/{head}/status")
    assert isinstance(runs, dict) and isinstance(combined, dict)
    if existing_result(runs.get("check_runs") or [], combined.get("statuses") or []) == "passed":
        print(f"{owner}/{name}@{head[:12]} already has a passing `{CONTEXT}`; nothing to do.")
        return 0

    compare = get_json(request, f"{base}/compare/{pr['base']['ref']}...{head}")
    if isinstance(compare, dict) and compare.get("behind_by"):
        print(f"warning: the branch is {compare['behind_by']} commit(s) behind {pr['base']['ref']}; "
              "the ruleset wants it up to date, and updating it makes a new commit to test.",
              file=sys.stderr)

    cmd = pytest_command(args.python, repo_dir, args.pytest_args)
    print("running:", " ".join(cmd), f"(in {repo_dir})", flush=True)
    code = subprocess.run(cmd, cwd=repo_dir).returncode
    if code != 0:
        print(f"pytest failed (exit {code}); nothing posted.", file=sys.stderr)
        return code

    what = f"`{CONTEXT}` = success on {owner}/{name}@{head[:12]} (pull request #{args.pr})"
    if args.dry_run:
        print(f"pytest passed. Dry run: would post {what}.")
        return 0
    if not args.yes and not confirm(f"pytest passed. Post {what}? [y/N] "):
        print("Nothing posted.")
        return 1

    version = subprocess.run([args.python, "--version"], capture_output=True, text=True).stdout.strip()
    body = {
        "state": "success",
        "context": CONTEXT,
        "description": f"Local pytest passed ({version}); Actions fallback"[:140],
    }
    status, _ = request("POST", f"{base}/statuses/{head}", body)
    if status != 201:
        raise Refused(f"GitHub answered HTTP {status} to the status; the token needs Commit statuses write")
    print(f"Posted {what}.")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Command line entry point; returns the exit code."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--repo-dir", required=True, help="checkout of the tool repository, at the PR head")
    parser.add_argument("--pr", type=int, required=True, help="pull request number")
    parser.add_argument("--remote", default="origin", help="git remote naming the GitHub repository")
    parser.add_argument("--python", default=sys.executable,
                        help="interpreter with the repository and its dev extra installed")
    parser.add_argument("--dry-run", action="store_true", help="run the tests, post nothing")
    parser.add_argument("--yes", action="store_true", help="post without asking")
    parser.add_argument("pytest_args", nargs="*", help="extra pytest arguments, after --")
    args = parser.parse_args(argv)

    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token and not args.dry_run:
        print("Set GH_TOKEN (or GITHUB_TOKEN) to a token that can write commit statuses.", file=sys.stderr)
        return 2
    try:
        return post_local_result(args, http_request(token), lambda q: input(q).strip().lower() in ("y", "yes"))
    except Refused as why:
        print(f"refused: {why}", file=sys.stderr)
        return 2
    except subprocess.CalledProcessError as err:
        print(f"git failed: {' '.join(err.cmd)}\n{err.stderr}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
