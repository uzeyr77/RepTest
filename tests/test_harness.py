"""Tests for the harness: every outcome in the decision note's table, the base setup,
and every test file checked against a known-correct solution."""

import json
from pathlib import Path

import pytest

from harness import run as runner
from harness.base_setup import BASE_SETUP
from harness.compare import matches
from harness.structures import build_tree, tree_to_list

REPO = Path(__file__).resolve().parents[1]
PROBLEMS = REPO / "problems"
REFERENCE = Path(__file__).resolve().parent / "reference"


def submit(tmp_path: Path, slug: str, code: str, problems: Path = PROBLEMS, **kw) -> dict:
    """Lay a submission out as NeetCode commits it, <slug>/submission-1.py, and run it."""
    path = tmp_path / "sync" / slug / "submission-1.py"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(code, encoding="utf-8")
    return runner.run(path, problems, **kw)


def problem(tmp_path: Path, slug: str, spec) -> Path:
    """A throwaway problems directory holding one test file."""
    d = tmp_path / "problems"
    d.mkdir(exist_ok=True)
    text = spec if isinstance(spec, str) else json.dumps(spec)
    (d / f"{slug}.json").write_text(text, encoding="utf-8")
    return d


GROUP_ANAGRAMS = """
class Solution:
    def groupAnagrams(self, strs: List[str]) -> List[List[str]]:
        res = defaultdict(list)
        for s in strs:
            res[tuple(sorted(s))].append(s)
        return list(res.values())
"""


# --- every test file passes with a known-correct solution ---------------------------

@pytest.mark.parametrize("slug", sorted(p.stem for p in PROBLEMS.glob("*.json")))
def test_reference_solution_passes(tmp_path, slug):
    reference = REFERENCE / f"{slug}.py"
    assert reference.exists(), f"add tests/reference/{slug}.py"
    result = submit(tmp_path, slug, reference.read_text(encoding="utf-8"))
    assert result["status"] == "passed", result


# --- the base setup matches NeetCode ---------------------------------------------------

# Measured on NeetCode 2026-12-13, minus NeetCode's own judge names.
NEETCODE_NAMES = {
    "ChainMap", "Counter", "Dict", "List", "Optional", "OrderedDict", "Protocol", "Set",
    "UserDict", "UserList", "UserString", "accumulate", "ast", "batched", "chain",
    "collections", "combinations", "combinations_with_replacement", "compress", "count",
    "cycle", "deepcopy", "defaultdict", "deque", "dropwhile", "filterfalse", "groupby",
    "heapq", "islice", "math", "namedtuple", "pairwise", "permutations", "product", "re",
    "repeat", "starmap", "sys", "takewhile", "tee", "traceback", "zip_longest",
}


def test_base_setup_provides_exactly_neetcodes_names():
    ns: dict = {}
    exec(BASE_SETUP, ns)
    assert {k for k in ns if not k.startswith("_")} == NEETCODE_NAMES


def test_name_neetcode_does_not_provide_is_a_real_fail(tmp_path):
    code = """
class Solution:
    def groupAnagrams(self, strs):
        @lru_cache
        def key(s):
            return tuple(sorted(s))
        return []
"""
    result = submit(tmp_path, "anagram-groups", code)
    assert result["status"] == "failed" and result["reason"] == "crashed"
    assert "NameError" in result["detail"] and "lru_cache" in result["detail"]


def test_own_imports_still_work(tmp_path):
    code = "from functools import lru_cache\nimport bisect\n" + GROUP_ANAGRAMS
    assert submit(tmp_path, "anagram-groups", code)["status"] == "passed"


# --- the submission's own faults are "failed" -------------------------------------------

def test_wrong_answer_reports_the_case(tmp_path):
    code = """
class Solution:
    def groupAnagrams(self, strs):
        return [strs]
"""
    result = submit(tmp_path, "anagram-groups", code)
    assert result["status"] == "failed" and result["reason"] == "wrong_answer"
    assert result["case"] == 0 and "act" in result["got"]


def test_syntax_error(tmp_path):
    result = submit(tmp_path, "anagram-groups", "class Solution:\n    def groupAnagrams(self, strs)\n        return []\n")
    assert result["status"] == "failed" and result["reason"] == "syntax_error"
    assert result["detail"].startswith("line 2")


def test_indentation_error_is_a_syntax_error(tmp_path):
    result = submit(tmp_path, "anagram-groups", "class Solution:\ndef groupAnagrams(self, strs):\n    return []\n")
    assert result["reason"] == "syntax_error"


def test_crash_in_a_case(tmp_path):
    code = GROUP_ANAGRAMS.replace("res = defaultdict(list)",
                                  "if len(strs) == 1:\n            return [[strs[1]]]\n        res = defaultdict(list)")
    result = submit(tmp_path, "anagram-groups", code)
    assert result["status"] == "failed" and result["reason"] == "crashed"
    assert result["case"] == 1 and "IndexError" in result["detail"]


def test_endless_loop_times_out(tmp_path):
    code = """
class Solution:
    def groupAnagrams(self, strs):
        while True:
            pass
"""
    result = submit(tmp_path, "anagram-groups", code, seconds_per_case=0.1)
    assert result["status"] == "failed" and result["reason"] == "timeout"


def test_exit_counts_as_a_crash(tmp_path):
    code = "import sys\nclass Solution:\n    def groupAnagrams(self, strs):\n        sys.exit(0)\n"
    assert submit(tmp_path, "anagram-groups", code)["reason"] == "crashed"


def test_process_killed_without_reporting_is_a_crash(tmp_path):
    code = "import os\nclass Solution:\n    def groupAnagrams(self, strs):\n        os._exit(3)\n"
    result = submit(tmp_path, "anagram-groups", code)
    assert result["status"] == "failed" and result["reason"] == "crashed"
    assert "code 3" in result["detail"]


def test_missing_method(tmp_path):
    code = "class Solution:\n    def somethingElse(self):\n        return 1\n"
    assert submit(tmp_path, "anagram-groups", code)["reason"] == "missing_method"


def test_missing_solution_class(tmp_path):
    assert submit(tmp_path, "anagram-groups", "x = 1\n")["reason"] == "missing_solution"


def test_deep_recursion_is_allowed(tmp_path):
    code = """
class Solution:
    def hasDuplicate(self, nums):
        def depth(n):
            return 0 if n == 0 else 1 + depth(n - 1)
        depth(5000)
        return len(set(nums)) < len(nums)
"""
    assert submit(tmp_path, "duplicate-integer", code)["status"] == "passed"


def test_prints_are_ignored(tmp_path):
    code = GROUP_ANAGRAMS.replace("res = defaultdict(list)", "print('debug' * 1000)\n        res = defaultdict(list)")
    assert submit(tmp_path, "anagram-groups", code)["status"] == "passed"


def test_mutating_the_input_does_not_change_expected(tmp_path):
    code = """
class Solution:
    def productExceptSelf(self, nums):
        out = [1] * len(nums)
        for i in range(len(nums)):
            for j in range(len(nums)):
                if i != j:
                    out[i] *= nums[j]
        nums.clear()
        return out
"""
    assert submit(tmp_path, "products-of-array-discluding-self", code)["status"] == "passed"


def test_returned_linked_list_with_a_cycle_is_a_wrong_answer(tmp_path):
    code = """
class Solution:
    def reverseList(self, head):
        if head:
            head.next = head
        return head
"""
    result = submit(tmp_path, "reverse-a-linked-list", code)
    assert result["status"] == "failed" and result["reason"] == "wrong_answer"
    assert "cycle" in result["detail"]


def test_returning_the_wrong_type_is_a_wrong_answer(tmp_path):
    code = "class Solution:\n    def invertTree(self, root):\n        return [1, 2, 3]\n"
    assert submit(tmp_path, "invert-a-binary-tree", code)["reason"] == "wrong_answer"


def test_node_classes_only_where_needed(tmp_path):
    code = "class Solution:\n    def groupAnagrams(self, strs):\n        TreeNode\n        return []\n"
    assert "NameError" in submit(tmp_path, "anagram-groups", code)["detail"]


# --- nothing to test against: "no_result" ----------------------------------------------

def test_no_test_file(tmp_path):
    result = submit(tmp_path, "not-covered-yet", GROUP_ANAGRAMS)
    assert result == {"status": "no_result", "reason": "no_tests", "slug": "not-covered-yet"}


def test_not_python(tmp_path):
    path = tmp_path / "anagram-groups" / "submission-1.java"
    path.parent.mkdir()
    path.write_text("class Solution {}")
    assert runner.run(path)["reason"] == "not_python"


# --- our faults are "error": nothing is sent, the run shows ✗ ----------------------------

def test_bad_json_in_test_file(tmp_path):
    problems = problem(tmp_path, "anagram-groups", "{ not json")
    result = submit(tmp_path, "anagram-groups", GROUP_ANAGRAMS, problems)
    assert result["status"] == "error" and result["reason"] == "bad_test_file"


def test_test_file_missing_fields(tmp_path):
    problems = problem(tmp_path, "anagram-groups", {"function_name": "groupAnagrams", "cases": []})
    assert submit(tmp_path, "anagram-groups", GROUP_ANAGRAMS, problems)["status"] == "error"


def test_bad_tree_data_is_our_fault(tmp_path):
    spec = {"function_name": "f", "args": ["tree"], "cases": [{"input": [5], "expected": 1}]}
    problems = problem(tmp_path, "p", spec)
    result = submit(tmp_path, "p", "class Solution:\n    def f(self, root):\n        return 1\n", problems)
    assert result["status"] == "error" and result["reason"] == "bad_test_case"


def test_cli_exit_code_marks_errors(tmp_path, capsys):
    problems = problem(tmp_path, "anagram-groups", "{ not json")
    path = tmp_path / "sync" / "anagram-groups" / "submission-1.py"
    path.parent.mkdir(parents=True)
    path.write_text(GROUP_ANAGRAMS)
    assert runner.main([str(path), "--problems", str(problems)]) == 2
    assert json.loads(capsys.readouterr().out)["status"] == "error"


# --- compare modes ------------------------------------------------------------------------

def test_in_place_compares_the_first_argument(tmp_path):
    spec = {"function_name": "rotate", "compare": "in_place",
            "cases": [{"input": [[[1, 2], [3, 4]]], "expected": [[3, 1], [4, 2]]}]}
    problems = problem(tmp_path, "rotate-matrix", spec)
    code = """
class Solution:
    def rotate(self, m):
        m[:] = [list(r) for r in zip(*m[::-1])]
"""
    assert submit(tmp_path, "rotate-matrix", code, problems)["status"] == "passed"
    wrong = "class Solution:\n    def rotate(self, m):\n        return [[3, 1], [4, 2]]\n"
    assert submit(tmp_path, "rotate-matrix", wrong, problems)["reason"] == "wrong_answer"


@pytest.mark.parametrize("mode,got,expected,ok", [
    ("exact", (1, 2), [1, 2], True),
    ("exact", [2, 1], [1, 2], False),
    ("unordered", [3, 1, 2], [1, 2, 3], True),
    ("unordered", [1, 1, 2], [1, 2, 2], False),
    ("unordered_nested", [["b", "a"], ["c"]], [["c"], ["a", "b"]], True),
    ("unordered_nested", [["a"], ["b"]], [["a", "b"]], False),
    ("unordered_nested", None, [["a"]], False),
    ("float", 2.500001, 2.5, True),
    ("float", 2.6, 2.5, False),
    ("float", [1.0, 2.0000001], [1, 2], True),
    ("float", True, 1, False),
])
def test_compare_modes(mode, got, expected, ok):
    assert matches(mode, got, expected) is ok


def test_tree_round_trip():
    class TreeNode:
        def __init__(self, val=0, left=None, right=None):
            self.val, self.left, self.right = val, left, right
    for values in ([1, None, 2, 3], [1, 2, 3, 4, 5, 6, 7], [], [5, 4, None, 3]):
        assert tree_to_list(build_tree(values, TreeNode)) == values
