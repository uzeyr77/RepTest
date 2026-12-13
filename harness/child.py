"""Runs one submission against its test cases. Started by run.py in its own process.

Usage: python -I harness/child.py <submission.py> <problem.json> <result.json>

Writes one JSON object to result.json:
  {"status": "passed"}                                   every case matched
  {"status": "failed", "reason": ..., "case": i, ...}    the submission's own fault
  {"status": "error",  "reason": ..., "detail": ...}     our fault: no result is sent

If the process dies without writing it (os._exit, a hard crash), run.py reports
the submission as crashed. A timeout is enforced by run.py, which kills this process.
"""

import contextlib
import copy
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # -I leaves the repo off sys.path

from harness import problem as problem_file  # noqa: E402
from harness.base_setup import BASE_SETUP, CLASSES  # noqa: E402
from harness.compare import matches  # noqa: E402
from harness.structures import KINDS, StructureCycle  # noqa: E402

RECURSION_LIMIT = 100_000  # deep recursion on trees and DFS is normal in solutions
SHOW = 300  # longest repr kept in a result


def short(value) -> str:
    text = repr(value)
    return text if len(text) <= SHOW else text[:SHOW] + "…"


def failed(reason: str, case: int | None = None, **detail) -> dict:
    return {"status": "failed", "reason": reason, "case": case, **detail}


def error(reason: str, detail: str) -> dict:
    return {"status": "error", "reason": reason, "detail": detail}


def crash_detail(e: BaseException) -> str:
    return f"{type(e).__name__}: {e}"[:SHOW]


def to_json_side(kind: str | None, value):
    """Turn a tree or linked list back into its JSON form; plain values pass through."""
    return KINDS[kind][2](value) if kind else value


def run_submission(submission: Path, problem_path: Path) -> dict:
    try:
        spec = problem_file.load(problem_path)
    except problem_file.BadTestFile as e:
        return error("bad_test_file", str(e))
    try:
        source = submission.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return error("unreadable_submission", str(e))

    # The submission's own namespace: the base setup, then any node classes, then the code.
    ns: dict = {"__name__": "solution"}
    exec(compile(BASE_SETUP, "<base setup>", "exec"), ns)
    for name in problem_file.classes_needed(spec):
        exec(compile(CLASSES[name], f"<{name}>", "exec"), ns)

    try:
        code = compile(source, submission.name, "exec")
    except SyntaxError as e:  # includes IndentationError
        return failed("syntax_error", detail=f"line {e.lineno}: {e.msg}")

    sys.setrecursionlimit(RECURSION_LIMIT)
    quiet = io.StringIO()  # the submission's prints are thrown away
    with contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
        try:
            exec(code, ns)
        except BaseException as e:  # SystemExit from exit() counts too
            return failed("crashed", detail=crash_detail(e))

        Solution = ns.get("Solution")
        if not isinstance(Solution, type):
            return failed("missing_solution", detail="no class Solution")
        name = spec["function_name"]
        if not callable(getattr(Solution, name, None)):
            return failed("missing_method", detail=f"Solution has no method {name}")

        arg_kinds = spec["args"]
        for i, case in enumerate(spec["cases"]):
            try:
                args = copy.deepcopy(case["input"])
                for j, kind in enumerate(arg_kinds):
                    if kind:
                        cls_name, build, _ = KINDS[kind]
                        args[j] = build(args[j], ns[cls_name])
            except Exception as e:  # our test data is wrong, not the submission
                return error("bad_test_case", f"case {i}: {crash_detail(e)}")

            try:
                output = getattr(Solution(), name)(*args)
            except BaseException as e:
                return failed("crashed", i, detail=crash_detail(e))

            try:
                if spec["compare"] == "in_place":
                    got = to_json_side(arg_kinds[0] if arg_kinds else None, args[0])
                else:
                    got = to_json_side(spec["returns"], output)
                ok = matches(spec["compare"], got, case["expected"])
            except StructureCycle as e:
                return failed("wrong_answer", i, detail=f"returned {e} has a cycle")
            except Exception as e:  # returned something of the wrong shape
                return failed("wrong_answer", i, detail=f"unexpected return value: {crash_detail(e)}")
            if not ok:
                return failed("wrong_answer", i, input=short(case["input"]),
                              expected=short(case["expected"]), got=short(got))

    return {"status": "passed", "cases": len(spec["cases"])}


def main(argv: list[str]) -> int:
    submission, problem_path, result_path = map(Path, argv[1:4])
    try:
        result = run_submission(submission, problem_path)
    except Exception as e:  # a bug in the harness itself
        result = error("harness_bug", crash_detail(e))
    result_path.write_text(json.dumps(result), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
