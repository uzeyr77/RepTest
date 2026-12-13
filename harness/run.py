"""Test one NeetCode submission. The entry point the workflow calls, once per file.

Usage: python -m harness.run <path/to/<slug>/submission-N.py> [--problems DIR] [--slug SLUG]

Prints one JSON object. "status" is one of:
  passed     every test case matched                       -> send passed = true
  failed     the submission's fault ("reason" says which)  -> send passed = false
  no_result  nothing to test against (no test file, not Python) -> send nothing
  error      our fault (bad test file, harness bug)        -> send nothing, mark the run ✗

Exit code 0, or 2 for "error", so a broken test file shows up as a failed run.
"""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from harness import problem as problem_file

REPO = Path(__file__).resolve().parents[1]
PROBLEMS = REPO / "problems"
CHILD = REPO / "harness" / "child.py"
SECONDS_PER_CASE = 2.0
STARTUP_SECONDS = 3.0


def run(submission: Path, problems_dir: Path = PROBLEMS, slug: str | None = None,
        seconds_per_case: float = SECONDS_PER_CASE) -> dict:
    submission = submission.resolve()
    if submission.suffix != ".py":
        return {"status": "no_result", "reason": "not_python"}
    slug = slug or submission.parent.name
    problem_path = problems_dir / f"{slug}.json"
    if not problem_path.exists():
        return {"status": "no_result", "reason": "no_tests", "slug": slug}
    try:
        spec = problem_file.load(problem_path)
    except problem_file.BadTestFile as e:
        return {"status": "error", "reason": "bad_test_file", "detail": str(e)}

    time_limit = STARTUP_SECONDS + seconds_per_case * len(spec["cases"])
    with tempfile.TemporaryDirectory() as tmp:
        result_path = Path(tmp) / "result.json"
        try:
            proc = subprocess.run(
                [sys.executable, "-I", str(CHILD), str(submission), str(problem_path), str(result_path)],
                cwd=tmp, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE, timeout=time_limit,
            )
        except subprocess.TimeoutExpired:
            return {"status": "failed", "reason": "timeout",
                    "detail": f"no answer within {time_limit:.0f}s for {len(spec['cases'])} cases"}
        if not result_path.exists():  # died before reporting: os._exit, hard crash
            tail = proc.stderr.decode("utf-8", "replace")[-300:]
            return {"status": "failed", "reason": "crashed",
                    "detail": f"process exited with code {proc.returncode}. {tail}".strip()}
        result = json.loads(result_path.read_text(encoding="utf-8"))
    result["slug"] = slug
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("submission", type=Path)
    parser.add_argument("--problems", type=Path, default=PROBLEMS)
    parser.add_argument("--slug")
    args = parser.parse_args(argv)
    result = run(args.submission, args.problems, args.slug)
    print(json.dumps(result))
    return 2 if result["status"] == "error" else 0


if __name__ == "__main__":
    sys.exit(main())
