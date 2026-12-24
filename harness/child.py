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
from harness.compare import PREFIX_MODES, matches  # noqa: E402
from harness.structures import KINDS, StructureCycle, find_in_tree  # noqa: E402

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


class Fail(Exception):
    """Stops the run with a result (failed or error) from deep inside a case."""

    def __init__(self, result: dict):
        self.result = result


def to_json_side(kind: str | None, value):
    """Turn a returned structure back into its JSON form; plain values pass through."""
    return KINDS[kind].back(value) if kind else value


def build_args(spec: dict, case: dict, ns: dict, i: int) -> list:
    """The case's arguments as the submission gets them: a deep copy, with every
    structure built from the submission's own classes."""
    try:
        args = copy.deepcopy(case["input"])
        kinds = spec["args"]
        for j, kind in enumerate(kinds):
            if kind and kind != "node_in_tree":
                k = KINDS[kind]
                args[j] = k.build(args[j], ns[k.class_name])
        for j, kind in enumerate(kinds):   # after the tree they point into is built
            if kind == "node_in_tree":
                args[j] = find_in_tree(args[0], args[j])
        return args
    except Exception as e:  # our test data is wrong, not the submission
        raise Fail(error("bad_test_case", f"case {i}: {crash_detail(e)}"))


def node_ids(kind: str, value) -> set[int]:
    return {id(n) for n in KINDS[kind].nodes(value)}


def call(fn, i: int, *args):
    try:
        return fn(*args)
    except BaseException as e:
        raise Fail(failed("crashed", i, detail=crash_detail(e)))


def compare(spec: dict, case: dict, i: int, got, expected=None, **where) -> None:
    expected = case["expected"] if expected is None and not where else expected
    try:
        ok = matches(spec["compare"], got, expected, case["input"])
    except Exception as e:  # returned something of the wrong shape
        raise Fail(failed("wrong_answer", i, detail=f"unexpected return value: {crash_detail(e)}", **where))
    if not ok:
        raise Fail(failed("wrong_answer", i, input=short(case["input"]), expected=short(expected),
                          got=short(got), **where))


def returned(spec: dict, output, i: int):
    """The return value in JSON form; a cycle or a bad shape is a wrong answer."""
    try:
        return to_json_side(spec["returns"], output)
    except StructureCycle as e:
        raise Fail(failed("wrong_answer", i, detail=f"returned {e} has a cycle"))
    except Exception as e:
        raise Fail(failed("wrong_answer", i, detail=f"unexpected return value: {crash_detail(e)}"))


# --- the three modes ---------------------------------------------------------------

def guess_api(pick: int):
    """NeetCode's guess(num): -1 if num is higher than the pick, 1 if lower, else 0."""
    def guess(num: int) -> int:
        return -1 if num > pick else 1 if num < pick else 0
    return guess


def prefix_answer(output, args: list, i: int) -> list:
    """[k, the first k values of argument 0], for the k_prefix modes."""
    if not isinstance(output, int) or isinstance(output, bool) or not 0 <= output <= len(args[0]):
        raise Fail(failed("wrong_answer", i, detail=f"returned {short(output)}, not a count "
                                                   f"between 0 and {len(args[0])}"))
    return [output, list(args[0][:output])]


def run_calls(spec: dict, Cls: type, ns: dict) -> None:
    """One method call per case (most problems)."""
    name = spec["function_name"]
    arg_kinds = spec["args"]
    for i, case in enumerate(spec["cases"]):
        args = build_args(spec, case, ns, i)
        if spec["api"] == "guess":
            ns["guess"] = guess_api(case["pick"])   # the submission's globals are ns
        given = node_ids(arg_kinds[0], args[0]) if spec["fresh_copy"] else set()
        output = call(getattr(Cls(), name), i, *args)
        if spec["compare"] in PREFIX_MODES:
            got = prefix_answer(output, args, i)
        elif spec["compare"] == "in_place":
            try:
                got = to_json_side(arg_kinds[0] if arg_kinds else None, args[0])
            except StructureCycle as e:
                raise Fail(failed("wrong_answer", i, detail=f"left the {e} with a cycle"))
        else:
            got = returned(spec, output, i)
            if given:
                try:
                    shared = node_ids(spec["returns"], output) & given
                except StructureCycle as e:
                    raise Fail(failed("wrong_answer", i, detail=f"returned {e} has a cycle"))
                if shared:
                    raise Fail(failed("wrong_answer", i, detail="returned nodes of the input, not a copy"))
        compare(spec, case, i, got)


def run_design(spec: dict, Cls: type, ns: dict) -> None:
    """A sequence of operations on one object per case (LRU Cache, Min Stack…)."""
    for i, case in enumerate(spec["cases"]):
        ops, op_args = copy.deepcopy(case["input"])
        obj = call(Cls, i, *op_args[0])
        for k in range(1, len(ops)):
            method = getattr(obj, ops[k], None)
            if not callable(method):
                raise Fail(failed("missing_method", detail=f"{spec['class_name']} has no method {ops[k]}"))
            got = call(method, i, *op_args[k])
            expected = case["expected"][k]
            if expected is None:       # a method that returns nothing: not compared
                continue
            compare(spec, case, i, got, expected, operation=k, call=f"{ops[k]}{tuple(op_args[k])!r}")


def run_roundtrip(spec: dict, Cls: type, ns: dict) -> None:
    """Encode then decode, on separate objects, so nothing is carried over in state."""
    encoder, decoder = spec["methods"]
    for i, case in enumerate(spec["cases"]):
        args = build_args(spec, case, ns, i)
        middle = call(getattr(call(Cls, i), encoder), i, *args)
        if not isinstance(middle, str):
            raise Fail(failed("wrong_answer", i, detail=f"{encoder} must return a string, "
                                                       f"got {type(middle).__name__}"))
        output = call(getattr(call(Cls, i), decoder), i, middle)
        compare(spec, case, i, returned(spec, output, i))


MODES = {"call": run_calls, "design": run_design, "roundtrip": run_roundtrip}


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
    for key in problem_file.classes_needed(spec):
        exec(compile(CLASSES[key], f"<{key}>", "exec"), ns)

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

        class_name = spec["class_name"]
        Cls = ns.get(class_name)
        if not isinstance(Cls, type):
            return failed("missing_solution", detail=f"no class {class_name}")
        needed = {"call": [spec["function_name"]], "design": [], "roundtrip": spec.get("methods", [])}[spec["mode"]]
        for name in needed:
            if not callable(getattr(Cls, name, None)):
                return failed("missing_method", detail=f"{class_name} has no method {name}")
        try:
            MODES[spec["mode"]](spec, Cls, ns)
        except Fail as f:
            return f.result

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
