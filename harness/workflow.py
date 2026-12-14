"""What the GitHub workflow runs: test every submission a push added, then report.

Usage (from .github/workflows/test.yml):
  python -m harness.workflow --repo <sync repo checkout> --before <sha> --after <sha>
                             [--results-url URL] [--audience repcount]

- Changed files come from git, one commit at a time, because the push payload Actions
  receives has no added/modified lists. Each result is reported against the commit
  that added the file.
- With --results-url, each passed/failed result is POSTed as
  {"commit_sha", "passed", "reason"} with a GitHub OIDC token proving which repo the
  run came from. no_result and error send nothing.
- Exit code 1 if anything was our fault (a harness error, or a result that couldn't be
  sent), so the run shows ✗. A submission that failed its tests is not an error.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from harness import run as runner

ZERO_SHA = re.compile(r"^0+$")
SUBMISSION = re.compile(r"(?:^|/)[^/]+/submission-\d+\.[A-Za-z0-9]+$")
POST_ATTEMPTS = 3


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True,
                          capture_output=True, text=True).stdout


def commits(repo: Path, before: str, after: str) -> list[str]:
    """The pushed commits, oldest first. Just `after` on a branch's first push, or
    when `before` is unknown (a force push that rewrote history)."""
    if not before or ZERO_SHA.match(before):
        return [after]
    try:
        out = git(repo, "rev-list", "--reverse", f"{before}..{after}")
    except subprocess.CalledProcessError:
        return [after]
    return out.split() or [after]


def added_submissions(repo: Path, sha: str) -> list[str]:
    """Submission files this commit added (NeetCode only ever adds them)."""
    out = git(repo, "diff-tree", "--root", "--no-commit-id", "--name-only", "-r",
              "--diff-filter=A", "-z", sha)
    return [p for p in out.split("\0") if p and SUBMISSION.search(p)]


def collect(repo: Path, before: str, after: str) -> list[tuple[str, str]]:
    return [(sha, path) for sha in commits(repo, before, after)
            for path in added_submissions(repo, sha)]


def oidc_token(audience: str) -> str:
    """Ask GitHub for a signed token saying which repo this run belongs to. Needs
    `id-token: write` in the caller's permissions."""
    url = os.environ.get("ACTIONS_ID_TOKEN_REQUEST_URL")
    bearer = os.environ.get("ACTIONS_ID_TOKEN_REQUEST_TOKEN")
    if not url or not bearer:
        raise RuntimeError("no OIDC token available: the caller must grant id-token: write")
    req = urllib.request.Request(f"{url}&audience={audience}",
                                 headers={"Authorization": f"Bearer {bearer}"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.load(resp)["value"]


def post(url: str, token: str, payload: dict, attempts: int = POST_ATTEMPTS,
         wait: float = 2.0) -> bool:
    body = json.dumps(payload).encode()
    for attempt in range(attempts):
        req = urllib.request.Request(url, data=body, method="POST", headers={
            "Authorization": f"Bearer {token}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10):
                return True
        except urllib.error.HTTPError as e:
            if e.code < 500:  # our request is wrong; retrying won't help
                print(f"  results endpoint refused: HTTP {e.code}")
                return False
        except (urllib.error.URLError, TimeoutError):
            pass
        if attempt + 1 < attempts:
            time.sleep(wait * (attempt + 1))
    print("  results endpoint unreachable")
    return False


def summary_line(sha: str, path: str, result: dict) -> str:
    slug = Path(path).parent.name
    status = result["status"]
    reason = result.get("reason", "")
    if status == "failed" and result.get("case") is not None:
        reason += f" (case {result['case']})"
    return f"| `{sha[:7]}` | {slug}/{Path(path).name} | {status} | {reason} |"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--before", default="")
    parser.add_argument("--after", required=True)
    parser.add_argument("--results-url", default="")
    parser.add_argument("--audience", default="repcount")
    args = parser.parse_args(argv)

    found = collect(args.repo, args.before, args.after)
    if not found:
        print("No new submissions in this push.")
        return 0

    token = None
    if args.results_url:
        try:
            token = oidc_token(args.audience)
        except Exception as e:
            print(f"Can't report results: {e}")
            return 1

    ok = True
    lines = ["| Commit | Submission | Result | Reason |", "|---|---|---|---|"]
    for sha, path in found:
        result = runner.run(args.repo / path)
        print(f"{sha[:7]} {path}: {json.dumps(result)}")
        lines.append(summary_line(sha, path, result))
        if result["status"] == "error":
            ok = False
        elif result["status"] in ("passed", "failed") and token:
            payload = {"commit_sha": sha, "passed": result["status"] == "passed",
                       "reason": result.get("reason")}
            ok = post(args.results_url, token, payload) and ok

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write("### RepCount tests\n\n" + "\n".join(lines) + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
