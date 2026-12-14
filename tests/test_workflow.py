"""Tests for harness/workflow.py: which files a push added, and reporting."""

import io
import json
import shutil
import subprocess
import urllib.error
from pathlib import Path

import pytest

from harness import workflow

REFERENCE = Path(__file__).resolve().parent / "reference"
FOLDER = "Data Structures & Algorithms"  # NeetCode's real folder name: spaces and &


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


@pytest.fixture
def sync(tmp_path):
    """A sync repo laid out as NeetCode commits it."""
    repo = tmp_path / "sync"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.email", "t@example.com")
    git(repo, "config", "user.name", "t")
    (repo / "README.md").write_text("sync")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "init")
    return repo


def add(repo: Path, slug: str, n: int, code: str) -> str:
    path = repo / FOLDER / slug / f"submission-{n}.py"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(code, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", f"Add: {slug} - submission-{n}")
    return git(repo, "rev-parse", "HEAD")


def reference(slug: str) -> str:
    return (REFERENCE / f"{slug}.py").read_text(encoding="utf-8")


def test_one_result_per_commit_in_a_multi_commit_push(sync):
    before = git(sync, "rev-parse", "HEAD")
    a = add(sync, "anagram-groups", 0, reference("anagram-groups"))
    b = add(sync, "two-integer-sum", 1, reference("two-integer-sum"))
    found = workflow.collect(sync, before, b)
    assert found == [(a, f"{FOLDER}/anagram-groups/submission-0.py"),
                     (b, f"{FOLDER}/two-integer-sum/submission-1.py")]


def test_first_push_uses_the_commit_itself(sync):
    sha = add(sync, "anagram-groups", 0, reference("anagram-groups"))
    assert workflow.collect(sync, "0" * 40, sha) == [(sha, f"{FOLDER}/anagram-groups/submission-0.py")]


def test_unknown_before_falls_back_to_after(sync):
    sha = add(sync, "anagram-groups", 0, reference("anagram-groups"))
    assert workflow.commits(sync, "f" * 40, sha) == [sha]


def test_non_submission_files_are_ignored(sync):
    before = git(sync, "rev-parse", "HEAD")
    (sync / "README.md").write_text("changed")
    (sync / "notes.py").write_text("x = 1")
    git(sync, "add", "-A")
    git(sync, "commit", "-q", "-m", "other")
    assert workflow.collect(sync, before, git(sync, "rev-parse", "HEAD")) == []


def test_main_runs_tests_without_reporting(sync, tmp_path, monkeypatch, capsys):
    before = git(sync, "rev-parse", "HEAD")
    add(sync, "anagram-groups", 0, reference("anagram-groups"))
    after = add(sync, "anagram-groups", 1, "class Solution:\n    def groupAnagrams(self, s):\n        return []\n")
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    assert workflow.main(["--repo", str(sync), "--before", before, "--after", after]) == 0
    text = summary.read_text(encoding="utf-8")
    assert "| anagram-groups/submission-0.py | passed |" in text
    assert "| anagram-groups/submission-1.py | failed | wrong_answer (case 0) |" in text


def test_main_reports_passed_and_failed_only(sync, monkeypatch):
    before = git(sync, "rev-parse", "HEAD")
    a = add(sync, "anagram-groups", 0, reference("anagram-groups"))
    b = add(sync, "anagram-groups", 1, "class Solution:\n    def groupAnagrams(self, s)\n")
    add(sync, "not-covered-yet", 0, "class Solution: pass\n")  # no_result: nothing sent
    after = git(sync, "rev-parse", "HEAD")
    sent = []
    monkeypatch.setattr(workflow, "oidc_token", lambda audience: "tok")
    monkeypatch.setattr(workflow, "post", lambda url, token, payload: sent.append(payload) or True)
    code = workflow.main(["--repo", str(sync), "--before", before, "--after", after,
                          "--results-url", "https://example.test/api/test-results"])
    assert code == 0
    assert sent == [{"commit_sha": a, "passed": True, "reason": None},
                    {"commit_sha": b, "passed": False, "reason": "syntax_error"}]


def test_main_fails_the_run_when_a_result_cant_be_sent(sync, monkeypatch):
    before = git(sync, "rev-parse", "HEAD")
    after = add(sync, "anagram-groups", 0, reference("anagram-groups"))
    monkeypatch.setattr(workflow, "oidc_token", lambda audience: "tok")
    monkeypatch.setattr(workflow, "post", lambda url, token, payload: False)
    assert workflow.main(["--repo", str(sync), "--before", before, "--after", after,
                          "--results-url", "https://example.test"]) == 1


def test_oidc_token_needs_the_permission(monkeypatch):
    monkeypatch.delenv("ACTIONS_ID_TOKEN_REQUEST_URL", raising=False)
    with pytest.raises(RuntimeError, match="id-token: write"):
        workflow.oidc_token("repcount")


def test_oidc_token_request(monkeypatch):
    monkeypatch.setenv("ACTIONS_ID_TOKEN_REQUEST_URL", "https://token.test/?api-version=2.0")
    monkeypatch.setenv("ACTIONS_ID_TOKEN_REQUEST_TOKEN", "runner-secret")
    seen = {}

    def fake_urlopen(req, timeout):
        seen["url"], seen["auth"] = req.full_url, req.get_header("Authorization")
        return io.BytesIO(json.dumps({"value": "signed.jwt"}).encode())

    monkeypatch.setattr(workflow.urllib.request, "urlopen", fake_urlopen)
    assert workflow.oidc_token("repcount") == "signed.jwt"
    assert seen == {"url": "https://token.test/?api-version=2.0&audience=repcount",
                    "auth": "Bearer runner-secret"}


def test_post_retries_server_errors_but_not_refusals(monkeypatch):
    calls = []

    def flaky(req, timeout):
        calls.append(req)
        raise urllib.error.HTTPError(req.full_url, 503 if len(calls) < 3 else 200, "", {}, None)

    monkeypatch.setattr(workflow.urllib.request, "urlopen", flaky)
    assert workflow.post("https://x.test", "t", {}, attempts=2, wait=0) is False
    assert len(calls) == 2

    calls.clear()

    def refuse(req, timeout):
        calls.append(req)
        raise urllib.error.HTTPError(req.full_url, 401, "", {}, None)

    monkeypatch.setattr(workflow.urllib.request, "urlopen", refuse)
    assert workflow.post("https://x.test", "t", {}, attempts=3, wait=0) is False
    assert len(calls) == 1


@pytest.mark.skipif(shutil.which("git") is None, reason="needs git")
def test_paths_with_spaces_and_ampersand_reach_the_harness(sync):
    sha = add(sync, "duplicate-integer", 0, reference("duplicate-integer"))
    ((_, path),) = workflow.collect(sync, "0" * 40, sha)
    assert workflow.runner.run(sync / path)["status"] == "passed"
