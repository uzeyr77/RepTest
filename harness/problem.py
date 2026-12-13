"""Load and check one problem's test file: problems/<neetcode-slug>.json.

{
  "title": "Group Anagrams",
  "function_name": "groupAnagrams",       # method on class Solution
  "compare": "unordered_nested",          # see compare.py; default "exact"
  "args": [null],                         # optional: per argument, null or "tree" / "linked_list"
  "returns": null,                        # optional: "tree" / "linked_list"
  "cases": [ {"input": [["eat", "tea"]], "expected": [["eat", "tea"]]} ]
}

"input" is the list of positional arguments. A file that breaks these rules is our
fault, never the submission's, so it raises BadTestFile and no result is sent.
"""

import json
from pathlib import Path
from typing import Any

from harness.compare import MODES
from harness.structures import KINDS


class BadTestFile(Exception):
    pass


def load(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise BadTestFile(f"{path.name}: {e}") from e
    check(data, path.name)
    return data


def check(data: Any, name: str = "test file") -> None:
    def fail(why: str) -> None:
        raise BadTestFile(f"{name}: {why}")

    if not isinstance(data, dict):
        fail("must be a JSON object")
    if not isinstance(data.get("function_name"), str) or not data["function_name"]:
        fail("function_name must be a non-empty string")
    data.setdefault("compare", "exact")
    if data["compare"] not in MODES:
        fail(f"compare must be one of {', '.join(MODES)}")
    args = data.setdefault("args", [])
    if not isinstance(args, list) or any(a is not None and a not in KINDS for a in args):
        fail(f"args must be a list of null or {', '.join(KINDS)}")
    returns = data.setdefault("returns", None)
    if returns is not None and returns not in KINDS:
        fail(f"returns must be null or one of {', '.join(KINDS)}")
    cases = data.get("cases")
    if not isinstance(cases, list) or not cases:
        fail("cases must be a non-empty list")
    for i, case in enumerate(cases):
        if not isinstance(case, dict) or not isinstance(case.get("input"), list) or "expected" not in case:
            fail(f"case {i} needs an input list and an expected value")
        if len(args) > len(case["input"]):
            fail(f"case {i} has fewer inputs than args lists")


def classes_needed(data: dict[str, Any]) -> list[str]:
    """TreeNode / ListNode, only for problems that use them (as NeetCode does)."""
    kinds = [k for k in [*data["args"], data["returns"]] if k]
    return sorted({KINDS[k][0] for k in kinds})
