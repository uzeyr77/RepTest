"""Load and check one problem's test file: problems/<neetcode-slug>.json.

{
  "title": "Group Anagrams",
  "function_name": "groupAnagrams",       # method on class Solution
  "compare": "unordered_nested",          # see compare.py; default "exact"
  "args": [null],                         # optional: per argument, null or a kind (structures.py)
  "returns": null,                        # optional: a kind to turn the return value back into JSON
  "fresh_copy": false,                    # optional: the return must share no node with argument 0
  "cases": [ {"input": [["eat", "tea"]], "expected": [["eat", "tea"]]} ]
}

"input" is the list of positional arguments. Two other modes, set by "mode":

- "design": function_name is the class to build (LRUCache). Each case's input is
  [operations, arguments], as on LeetCode: [["LRUCache", "put", "get"], [[2], [1, 1], [1]]],
  and expected holds one value per operation (null for the constructor and for
  methods that return nothing). "compare" applies to each value.
- "roundtrip": "methods" names an encoder and its decoder ["encode", "decode"] on
  "class_name" (default "Solution"). The encoder must return a string, and decoding
  it must give back expected (Encode and Decode Strings, Serialize and Deserialize).

"api": "guess" defines the guess(num) function NeetCode provides (Guess Number Higher
or Lower), answering for each case's "pick".

A file that breaks these rules is our fault, never the submission's, so it raises
BadTestFile and no result is sent.
"""

import json
from pathlib import Path
from typing import Any

from harness.compare import MODES, PREFIX_MODES
from harness.structures import ARG_KINDS, KINDS, RETURN_KINDS

CALL_MODES = ("call", "design", "roundtrip")
APIS = ("guess",)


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
    mode = data.setdefault("mode", "call")
    if mode not in CALL_MODES:
        fail(f"mode must be one of {', '.join(CALL_MODES)}")
    data.setdefault("class_name", data["function_name"] if mode == "design" else "Solution")
    data.setdefault("compare", "exact")
    if data["compare"] not in MODES:
        fail(f"compare must be one of {', '.join(MODES)}")
    args = data.setdefault("args", [])
    if not isinstance(args, list) or any(a is not None and a not in ARG_KINDS for a in args):
        fail(f"args must be a list of null or {', '.join(sorted(ARG_KINDS))}")
    if "node_in_tree" in args and args[0] != "tree":
        fail("node_in_tree needs a tree as the first argument")
    returns = data.setdefault("returns", None)
    if returns is not None and returns not in RETURN_KINDS:
        fail(f"returns must be null or one of {', '.join(sorted(RETURN_KINDS))}")
    if data.setdefault("fresh_copy", False):
        if not (args and args[0] and KINDS[args[0]].nodes and returns and KINDS[returns].nodes):
            fail("fresh_copy needs node kinds for argument 0 and the return")
    if mode == "roundtrip":
        methods = data.get("methods")
        if not (isinstance(methods, list) and len(methods) == 2 and all(isinstance(m, str) and m for m in methods)):
            fail("roundtrip needs methods: [encoder, decoder]")
    api = data.setdefault("api", None)
    if api is not None and (api not in APIS or mode != "call"):
        fail(f"api must be null or one of {', '.join(APIS)}, with mode call")
    if data["compare"] in PREFIX_MODES and mode != "call":
        fail(f"{data['compare']} needs mode call")
    cases = data.get("cases")
    if not isinstance(cases, list) or not cases:
        fail("cases must be a non-empty list")
    for i, case in enumerate(cases):
        if not isinstance(case, dict) or not isinstance(case.get("input"), list) or "expected" not in case:
            fail(f"case {i} needs an input list and an expected value")
        if mode == "design":
            ops = case["input"]
            if (len(ops) != 2 or not all(isinstance(x, list) for x in ops) or len(ops[0]) != len(ops[1])
                    or not ops[0] or ops[0][0] != data["class_name"]
                    or not isinstance(case["expected"], list) or len(case["expected"]) != len(ops[0])):
                fail(f"case {i} needs [operations, arguments] of equal length, starting with "
                     f"the constructor, and one expected value per operation")
        elif len(args) > len(case["input"]):
            fail(f"case {i} has fewer inputs than args lists")
        if api == "guess" and (not isinstance(case.get("pick"), int) or isinstance(case["pick"], bool)):
            fail(f"case {i} needs a whole-number pick for the guess api")
        if data["compare"] in PREFIX_MODES and not (
                isinstance(case["expected"], list) and len(case["expected"]) == 2
                and isinstance(case["expected"][1], list)):
            fail(f"case {i} needs expected [k, first k values]")


def classes_needed(data: dict[str, Any]) -> list[str]:
    """Node and Interval classes, only for problems that use them (as NeetCode does)."""
    kinds = [k for k in [*data["args"], data["returns"]] if k]
    return sorted({KINDS[k].class_key for k in kinds})
