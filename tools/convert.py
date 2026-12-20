"""Convert the NeetCode 150 pytest suite into RepTest's problems/<slug>.json files.

Usage: python tools/convert.py <path to the suite's tests/ folder> [--slug SLUG ...]

The suite (one pytest file per problem, cases in a @pytest.mark.parametrize list)
is read with `ast` and never imported or run: only literal values are taken from it.
How each problem's cases map onto RepTest (argument kinds, compare mode, design
classes, round trips) is written out below, from reading each file's run_* and
assert_* helpers. Its own prelude is not used: RepTest keeps NeetCode's measured
base setup (harness/base_setup.py).
"""

import argparse
import ast
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PROBLEMS = REPO / "problems"

# --- how each problem's results are compared (from its assert_* helper) -----------------

COMPARE = {
    # any order of groups, any order inside each group
    "anagram-groups": "unordered_nested", "three-integer-sum": "unordered_nested",
    "combination-target-sum": "unordered_nested", "combination-target-sum-ii": "unordered_nested",
    "subsets": "unordered_nested", "subsets-ii": "unordered_nested",
    # any order of items (each item's own order matters)
    "top-k-elements-in-list": "unordered", "permutations": "unordered", "n-queens": "unordered",
    "palindrome-partitioning": "unordered", "combinations-of-a-phone-number": "unordered",
    "generate-parentheses": "unordered", "search-for-word-ii": "unordered",
    "k-closest-points-to-origin": "unordered", "pacific-atlantic-water-flow": "unordered",
    # numbers within 1e-5
    "median-of-two-sorted-arrays": "float", "pow-x-n": "float", "find-median-in-a-data-stream": "float",
    # the method changes its first argument and returns nothing
    "islands-and-treasure": "in_place", "surrounded-regions": "in_place", "rotate-matrix": "in_place",
    "set-zeroes-in-matrix": "in_place", "reorder-linked-list": "in_place",
    # more than one right answer: checked against the input
    "course-schedule-ii": "course_order", "foreign-dictionary": "alien_order",
    "longest-palindromic-substring": "palindrome",
}

# --- argument and return kinds (from each run_* helper's conversions) ------------------------

ARGS = {
    "add-two-numbers": ["linked_list", "linked_list"],
    "merge-two-sorted-linked-lists": ["linked_list", "linked_list"],
    "reverse-a-linked-list": ["linked_list"], "reverse-nodes-in-k-group": ["linked_list", None],
    "remove-node-from-end-of-linked-list": ["linked_list", None], "reorder-linked-list": ["linked_list"],
    "merge-k-sorted-linked-lists": ["linked_lists"], "linked-list-cycle-detection": ["linked_list_cycle"],
    "copy-linked-list-with-random-pointer": ["random_list"], "clone-graph": ["graph"],
    "meeting-schedule": ["intervals"], "meeting-schedule-ii": ["intervals"],
    "lowest-common-ancestor-in-binary-search-tree": ["tree", "node_in_tree", "node_in_tree"],
    "same-binary-tree": ["tree", "tree"], "subtree-of-a-binary-tree": ["tree", "tree"],
    "kth-smallest-integer-in-bst": ["tree", None],
    **{slug: ["tree"] for slug in (
        "balanced-binary-tree", "binary-tree-diameter", "binary-tree-maximum-path-sum",
        "binary-tree-right-side-view", "count-good-nodes-in-binary-tree", "depth-of-binary-tree",
        "invert-a-binary-tree", "level-order-traversal-of-binary-tree", "valid-binary-search-tree",
        "serialize-and-deserialize-binary-tree")},
}
RETURNS = {
    "add-two-numbers": "linked_list", "merge-two-sorted-linked-lists": "linked_list",
    "reverse-a-linked-list": "linked_list", "reverse-nodes-in-k-group": "linked_list",
    "remove-node-from-end-of-linked-list": "linked_list", "merge-k-sorted-linked-lists": "linked_list",
    "copy-linked-list-with-random-pointer": "random_list", "clone-graph": "graph",
    "invert-a-binary-tree": "tree", "binary-tree-from-preorder-and-inorder-traversal": "tree",
    "serialize-and-deserialize-binary-tree": "tree",
    "lowest-common-ancestor-in-binary-search-tree": "node_val",
}
FRESH_COPY = {"copy-linked-list-with-random-pointer", "clone-graph"}

# Design classes: the cases are (operations, inputs, expected).
DESIGN = {"minimum-stack", "time-based-key-value-store", "lru-cache", "kth-largest-integer-in-a-stream",
          "design-twitter-feed", "find-median-in-a-data-stream", "implement-prefix-tree",
          "design-word-search-data-structure", "count-squares"}
# Round trips: (class, encoder, decoder); the case's input is also what must come back.
ROUNDTRIP = {"string-encode-and-decode": ("Solution", "encode", "decode"),
             "serialize-and-deserialize-binary-tree": ("Codec", "serialize", "deserialize")}
# The test function to take when a file has more than one (N-Queens also counts
# solutions, which RepTest can't express; the board test covers the same n).
TEST_FUNCTION = {"n-queens": "test_solveNQueens"}


# --- reading literals out of the suite -------------------------------------------------------

class NotLiteral(Exception):
    pass


def literal(node: ast.AST):
    """A Python value from a literal node, sets and pytest.param included. Anything
    else (a name, a call) is refused rather than evaluated."""
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, (ast.List, ast.Tuple)):
        return [literal(e) for e in node.elts]
    if isinstance(node, ast.Set):
        return {"__set__": [literal(e) for e in node.elts]}
    if isinstance(node, ast.Dict):
        return {literal(k): literal(v) for k, v in zip(node.keys, node.values)}
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -literal(node.operand)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return literal(node.left) + literal(node.right)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult):
        left, right = literal(node.left), literal(node.right)   # [0] * 5, "a" * 3
        return left * right
    if isinstance(node, ast.Call) and ast.unparse(node.func) == "pytest.param":
        return {"__param__": [literal(a) for a in node.args],
                "id": next((literal(k.value) for k in node.keywords if k.arg == "id"), None)}
    if isinstance(node, ast.Call) and ast.unparse(node.func) == "float" and len(node.args) == 1:
        return float(literal(node.args[0]))
    if isinstance(node, ast.Name) and node.id == "Solution":
        return {"__solution__": True}
    if isinstance(node, ast.ListComp | ast.GeneratorExp):
        raise NotLiteral(f"comprehension at line {node.lineno}")
    raise NotLiteral(f"{type(node).__name__} at line {getattr(node, 'lineno', '?')}: {ast.unparse(node)[:80]}")


def read_suite_file(path: Path, slug: str) -> dict:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    tests = [m for c in tree.body if isinstance(c, ast.ClassDef) for m in c.body
             if isinstance(m, ast.FunctionDef) and m.name.startswith("test")]
    if slug in TEST_FUNCTION:
        tests = [t for t in tests if t.name == TEST_FUNCTION[slug]]
    if len(tests) != 1:
        raise ValueError(f"expected one test function, found {[t.name for t in tests]}")
    marks = [d for d in tests[0].decorator_list
             if isinstance(d, ast.Call) and ast.unparse(d.func).endswith("parametrize")]
    argnames = [a.strip() for a in literal(marks[0].args[0]).split(",")]
    rows = literal(marks[0].args[1])
    run = next(f for name, f in funcs.items() if name.startswith("run_"))
    # The method the run helper calls: implementation.<name>(…) on a plain problem.
    called = [n.func.attr for n in ast.walk(run) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
              and isinstance(n.func.value, ast.Name) and n.func.value.id == "implementation"]
    title = (ast.get_docstring(tree) or "").split("|")[0].strip()
    cases = []
    for row in rows:
        ident = None
        if isinstance(row, dict) and "__param__" in row:
            ident, row = row["id"], row["__param__"]
        elif len(argnames) == 1 or not isinstance(row, list):
            row = [row]                     # one argument name: each case is the bare value
        if row and isinstance(row[0], dict) and row[0].get("__solution__"):
            row = row[1:]                                  # ("solution_class", …) files
        cases.append({"values": row, "id": ident})
    names = [n for n in argnames if n != "solution_class"]
    return {"title": title, "argnames": names, "cases": cases, "called": called}


# --- building a RepTest test file ------------------------------------------------------------------

def plain(value):
    """Sets (Longest Palindromic Substring's accepted answers) become one answer:
    the palindrome checker only needs its length."""
    if isinstance(value, dict) and "__set__" in value:
        return sorted(value["__set__"])[0]
    return value


def convert(slug: str, src: dict, function_name: str) -> dict:
    spec: dict = {"title": src["title"], "function_name": function_name}
    names = src["argnames"]
    cases = []
    if slug in DESIGN:
        if names != ["operations", "inputs", "expected"]:
            raise ValueError(f"design problem with arguments {names}")
        spec["mode"] = "design"
        spec["compare"] = COMPARE.get(slug, "exact")
        for c in src["cases"]:
            ops, inputs, expected = c["values"]
            cases.append({"input": [ops, inputs], "expected": expected})
        spec["function_name"] = src["cases"][0]["values"][0][0]   # the class, as the operations name it
    elif slug in ROUNDTRIP:
        class_name, encoder, decoder = ROUNDTRIP[slug]
        spec.update(mode="roundtrip", class_name=class_name, methods=[encoder, decoder], function_name=encoder)
        for c in src["cases"]:
            (value,) = c["values"]
            cases.append({"input": [value], "expected": value})
    else:
        expected_inline = slug in ("clone-graph",)        # the input graph is also the expected copy
        for c in src["cases"]:
            values = [plain(v) for v in c["values"]]
            if expected_inline:
                inputs, expected = values, values[0]
            else:
                inputs, expected = values[:-1], values[-1]
            if slug == "linked-list-cycle-detection":     # (values, pos) is one argument
                inputs = [[inputs[0], inputs[1]]]
            if spec_needs_inplace_check(slug) and len(inputs) != 1:
                raise ValueError("in-place problem with more than one argument")
            cases.append({"input": inputs, "expected": expected})
        spec["compare"] = COMPARE.get(slug, "exact")
    if slug in ARGS:
        spec["args"] = ARGS[slug]
    if slug in RETURNS:
        spec["returns"] = RETURNS[slug]
    if slug in FRESH_COPY:
        spec["fresh_copy"] = True
    if spec.get("returns") == "tree":
        for out in cases:                  # LeetCode's form: no trailing nulls
            while out["expected"] and out["expected"][-1] is None:
                out["expected"] = out["expected"][:-1]
    for c, out in zip(src["cases"], cases):
        if c["id"]:
            out["id"] = c["id"]
    spec["cases"] = cases
    spec["source"] = "neetcode-150-tests (leetcode-py cases plus neetcode.io's worked examples)"
    return spec


def spec_needs_inplace_check(slug: str) -> bool:
    return COMPARE.get(slug) == "in_place"


def keep_earlier_cases(spec: dict, path: Path) -> None:
    """Cases already in RepTest that the suite doesn't have stay, after the suite's."""
    if not path.exists():
        return
    earlier = json.loads(path.read_text(encoding="utf-8"))
    have = {json.dumps(c["input"]) for c in spec["cases"]}
    spec["cases"] += [c for c in earlier.get("cases", []) if json.dumps(c["input"]) not in have]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("suite", type=Path, help="the suite's tests/ folder")
    parser.add_argument("--seed", type=Path, help="RepCount's seed/problems.json, to check method names")
    parser.add_argument("--slug", action="append", help="convert only these problems")
    args = parser.parse_args(argv)
    seed = json.loads(args.seed.read_text(encoding="utf-8")) if args.seed else {}
    files = sorted(args.suite.glob("[0-9]*/*.py"))
    problems = 0
    failures = []
    for path in files:
        slug = path.stem
        if args.slug and slug not in args.slug:
            continue
        try:
            src = read_suite_file(path, slug)
            called = src["called"]
            function_name = seed.get(slug, {}).get("function_name") or (called[0] if called else slug)
            if called and slug not in DESIGN | set(ROUNDTRIP) and called[0] != function_name:
                raise ValueError(f"the suite calls {called[0]}, the seed says {function_name}")
            spec = convert(slug, src, function_name)
            if slug in DESIGN and seed.get(slug) and seed[slug]["function_name"] != spec["function_name"]:
                raise ValueError(f"the suite's class is {spec['function_name']}, the seed says "
                                 f"{seed[slug]['function_name']}")
        except Exception as e:
            failures.append(f"{slug}: {e}")
            continue
        keep_earlier_cases(spec, PROBLEMS / f"{slug}.json")
        (PROBLEMS / f"{slug}.json").write_text(json.dumps(spec, indent=1) + "\n", encoding="utf-8")
        problems += 1
    print(f"converted {problems} problems")
    for f in failures:
        print("FAILED", f)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
