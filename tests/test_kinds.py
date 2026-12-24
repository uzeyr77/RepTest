"""The harness's special problem types: design classes, round trips, extra structures,
the fresh-copy check and the valid-answer checkers. Each runs against a throwaway
test file, so these don't depend on which problems have tests yet."""

import pytest

from harness.compare import matches
from tests.test_harness import problem, submit


def run(tmp_path, spec: dict, code: str) -> dict:
    return submit(tmp_path, "p", code, problems=problem(tmp_path, "p", spec))


# --- design classes -------------------------------------------------------------------

MIN_STACK = {
    "function_name": "MinStack", "mode": "design",
    "cases": [{"input": [["MinStack", "push", "push", "push", "getMin", "pop", "top", "getMin"],
                         [[], [-2], [0], [-3], [], [], [], []]],
               "expected": [None, None, None, None, -3, None, 0, -2]}],
}

MIN_STACK_CODE = """
class MinStack:
    def __init__(self):
        self.s, self.m = [], []
    def push(self, val: int) -> None:
        self.s.append(val)
        self.m.append(min(val, self.m[-1] if self.m else val))
    def pop(self) -> None:
        self.s.pop(); self.m.pop()
    def top(self) -> int:
        return self.s[-1]
    def getMin(self) -> int:
        return self.m[-1]
"""


def test_design_class_passes(tmp_path):
    assert run(tmp_path, MIN_STACK, MIN_STACK_CODE)["status"] == "passed"


def test_design_class_wrong_value_names_the_operation(tmp_path):
    r = run(tmp_path, MIN_STACK, MIN_STACK_CODE.replace("return self.m[-1]", "return self.s[-1]"))
    # at operation 4 the top (-3) is also the minimum, so the mistake first shows at 7
    assert (r["status"], r["reason"], r["operation"]) == ("failed", "wrong_answer", 7)
    assert r["call"] == "getMin()"


def test_design_class_missing_method_or_class(tmp_path):
    r = run(tmp_path, MIN_STACK, MIN_STACK_CODE.replace("def getMin", "def get_min"))
    assert (r["status"], r["reason"]) == ("failed", "missing_method")
    r = run(tmp_path, MIN_STACK, MIN_STACK_CODE.replace("class MinStack", "class Stack"))
    assert (r["status"], r["reason"]) == ("failed", "missing_solution")


def test_design_float_values(tmp_path):
    spec = {"function_name": "MedianFinder", "mode": "design", "compare": "float",
            "cases": [{"input": [["MedianFinder", "addNum", "addNum", "findMedian"], [[], [1], [2], []]],
                       "expected": [None, None, None, 1.5]}]}
    code = """
class MedianFinder:
    def __init__(self): self.v = []
    def addNum(self, num): self.v.append(num)
    def findMedian(self):
        v = sorted(self.v); n = len(v)
        return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2
"""
    assert run(tmp_path, spec, code)["status"] == "passed"


# --- round trips --------------------------------------------------------------------------

ENCODE = {"function_name": "encode", "mode": "roundtrip", "methods": ["encode", "decode"],
          "cases": [{"input": [["neet", "co#de", ""]], "expected": ["neet", "co#de", ""]},
                    {"input": [[]], "expected": []}]}


def test_roundtrip_passes(tmp_path):
    code = """
class Solution:
    def encode(self, strs): return "".join(f"{len(s)}#{s}" for s in strs)
    def decode(self, s):
        out, i = [], 0
        while i < len(s):
            j = s.index("#", i); n = int(s[i:j]); out.append(s[j + 1:j + 1 + n]); i = j + 1 + n
        return out
"""
    assert run(tmp_path, ENCODE, code)["status"] == "passed"


def test_roundtrip_encoder_must_return_a_string(tmp_path):
    code = """
class Solution:
    def encode(self, strs): return strs
    def decode(self, s): return s
"""
    r = run(tmp_path, ENCODE, code)
    assert (r["reason"], r["detail"]) == ("wrong_answer", "encode must return a string, got list")


def test_roundtrip_uses_separate_objects(tmp_path):
    code = """
class Solution:
    def encode(self, strs): self.kept = strs; return "x"
    def decode(self, s): return self.kept
"""
    assert run(tmp_path, ENCODE, code)["reason"] == "crashed"   # the decoder has no self.kept


def test_codec_serialises_a_tree(tmp_path):
    spec = {"function_name": "Codec", "class_name": "Codec", "mode": "roundtrip",
            "methods": ["serialize", "deserialize"], "args": ["tree"], "returns": "tree",
            "cases": [{"input": [[1, 2, 3, None, None, 4, 5]], "expected": [1, 2, 3, None, None, 4, 5]},
                      {"input": [[]], "expected": []}]}
    code = """
class Codec:
    def serialize(self, root):
        out = []
        def go(n):
            if not n: out.append("N"); return
            out.append(str(n.val)); go(n.left); go(n.right)
        go(root); return ",".join(out)
    def deserialize(self, data):
        vals = iter(data.split(","))
        def go():
            v = next(vals)
            if v == "N": return None
            n = TreeNode(int(v)); n.left = go(); n.right = go(); return n
        return go()
"""
    assert run(tmp_path, spec, code)["status"] == "passed"


# --- structures ------------------------------------------------------------------------------

def test_linked_list_with_a_cycle(tmp_path):
    spec = {"function_name": "hasCycle", "args": ["linked_list_cycle"],
            "cases": [{"input": [[[3, 2, 0, -4], 1]], "expected": True},
                      {"input": [[[1], -1]], "expected": False},
                      {"input": [[[], -1]], "expected": False}]}
    code = """
class Solution:
    def hasCycle(self, head):
        slow = fast = head
        while fast and fast.next:
            slow, fast = slow.next, fast.next.next
            if slow is fast: return True
        return False
"""
    assert run(tmp_path, spec, code)["status"] == "passed"


def test_list_of_linked_lists(tmp_path):
    spec = {"function_name": "mergeKLists", "args": ["linked_lists"], "returns": "linked_list",
            "cases": [{"input": [[[1, 4, 5], [1, 3, 4], [2, 6]]], "expected": [1, 1, 2, 3, 4, 4, 5, 6]},
                      {"input": [[]], "expected": []}]}
    code = """
class Solution:
    def mergeKLists(self, lists):
        vals = sorted(v for h in lists for v in self.walk(h))
        head = None
        for v in reversed(vals): head = ListNode(v, head)
        return head
    def walk(self, h):
        while h: yield h.val; h = h.next
"""
    assert run(tmp_path, spec, code)["status"] == "passed"


RANDOM = {"function_name": "copyRandomList", "args": ["random_list"], "returns": "random_list",
          "fresh_copy": True,
          "cases": [{"input": [[[7, None], [13, 0], [11, 4], [10, 2], [1, 0]]],
                     "expected": [[7, None], [13, 0], [11, 4], [10, 2], [1, 0]]},
                    {"input": [[]], "expected": []}]}


def test_random_list_copy(tmp_path):
    code = """
class Solution:
    def copyRandomList(self, head):
        old = {None: None}
        n = head
        while n: old[n] = Node(n.val); n = n.next
        n = head
        while n: old[n].next = old[n.next]; old[n].random = old[n.random]; n = n.next
        return old[head]
"""
    assert run(tmp_path, RANDOM, code)["status"] == "passed"


def test_returning_the_input_is_not_a_copy(tmp_path):
    code = """
class Solution:
    def copyRandomList(self, head): return head
"""
    r = run(tmp_path, RANDOM, code)
    assert (r["reason"], r["detail"]) == ("wrong_answer", "returned nodes of the input, not a copy")


GRAPH = {"function_name": "cloneGraph", "args": ["graph"], "returns": "graph", "fresh_copy": True,
         "cases": [{"input": [[[2, 4], [1, 3], [2, 4], [1, 3]]], "expected": [[2, 4], [1, 3], [2, 4], [1, 3]]},
                   {"input": [[[]]], "expected": [[]]},
                   {"input": [[]], "expected": []}]}


def test_clone_graph(tmp_path):
    code = """
class Solution:
    def cloneGraph(self, node):
        made = {}
        def go(n):
            if n in made: return made[n]
            c = made[n] = Node(n.val)
            c.neighbors = [go(x) for x in n.neighbors]
            return c
        return go(node) if node else None
"""
    assert run(tmp_path, GRAPH, code)["status"] == "passed"
    assert run(tmp_path, GRAPH, "class Solution:\n    def cloneGraph(self, node): return node\n")["reason"] == \
        "wrong_answer"


def test_intervals(tmp_path):
    spec = {"function_name": "canAttendMeetings", "args": ["intervals"],
            "cases": [{"input": [[[0, 30], [5, 10], [15, 20]]], "expected": False},
                      {"input": [[[5, 8], [9, 15]]], "expected": True}]}
    code = """
class Solution:
    def canAttendMeetings(self, intervals: List[Interval]) -> bool:
        s = sorted(intervals, key=lambda i: i.start)
        return all(a.end <= b.start for a, b in zip(s, s[1:]))
"""
    assert run(tmp_path, spec, code)["status"] == "passed"


LCA = {"function_name": "lowestCommonAncestor", "args": ["tree", "node_in_tree", "node_in_tree"],
       "returns": "node_val",
       "cases": [{"input": [[6, 2, 8, 0, 4, 7, 9, None, None, 3, 5], 2, 8], "expected": 6},
                 {"input": [[6, 2, 8, 0, 4, 7, 9, None, None, 3, 5], 2, 4], "expected": 2}]}


def test_nodes_inside_a_tree(tmp_path):
    code = """
class Solution:
    def lowestCommonAncestor(self, root, p, q):
        while root:
            if p.val < root.val and q.val < root.val: root = root.left
            elif p.val > root.val and q.val > root.val: root = root.right
            else: return root
"""
    assert run(tmp_path, LCA, code)["status"] == "passed"
    r = run(tmp_path, LCA, "class Solution:\n    def lowestCommonAncestor(self, root, p, q): return p\n")
    assert (r["reason"], r["case"]) == ("wrong_answer", 0)


# --- many right answers -------------------------------------------------------------------------

@pytest.mark.parametrize("got,ok", [([0, 1, 2, 3], True), ([0, 2, 1, 3], True), ([1, 0, 2, 3], False),
                                    ([0, 1, 2], False), ([], False)])
def test_course_order(got, ok):
    inputs = [4, [[1, 0], [2, 0], [3, 1], [3, 2]]]
    assert matches("course_order", got, [0, 1, 2, 3], inputs) is ok


def test_course_order_impossible():
    assert matches("course_order", [], [], [2, [[1, 0], [0, 1]]])
    assert not matches("course_order", [0, 1], [], [2, [[1, 0], [0, 1]]])


@pytest.mark.parametrize("got,ok", [("hernf", True), ("hrenf", False), ("hern", False), ("", False)])
def test_alien_order(got, ok):
    words = ["hrn", "hrf", "er", "enn", "rfnn"]
    assert matches("alien_order", got, "hernf", [words]) is ok


def test_alien_order_any_consistent_order():
    assert matches("alien_order", "zxy", "zyx", [["z", "x", "z"]]) is False   # invalid input: expected ""
    assert matches("alien_order", "", "", [["abc", "ab"]])
    assert matches("alien_order", "bac", "abc", [["ba", "bc"]]) and matches("alien_order", "abc", "abc", [["ba", "bc"]])


@pytest.mark.parametrize("got,ok", [("bab", True), ("aba", True), ("bad", False), ("ba", False)])
def test_palindrome(got, ok):
    assert matches("palindrome", got, "bab", ["babad"]) is ok


@pytest.mark.parametrize("got,ok", [("aba", True), ("aab", False), ("abb", False), ("", False)])
def test_reorganized(got, ok):
    assert matches("reorganized", got, "aba", ["aab"]) is ok


def test_reorganized_impossible():
    assert matches("reorganized", "", "", ["aaab"])
    assert not matches("reorganized", "aaba", "", ["aaab"])


@pytest.mark.parametrize("got,ok", [("ccaccbcc", True), ("ccbccacc", True), ("cccaccbc", False),
                                    ("ccaccbc", False), ("ccaccdcc", False), ("ccaacbcc", False)])
def test_happy_string(got, ok):
    assert matches("happy_string", got, "ccaccbcc", [1, 1, 7]) is ok


MATRIX_INPUTS = [3, [[1, 2], [3, 2]], [[2, 1], [3, 2]]]


@pytest.mark.parametrize("got,ok", [
    ([[3, 0, 0], [0, 0, 1], [0, 2, 0]], True),
    ([[0, 0, 1], [3, 0, 0], [0, 2, 0]], True),
    ([[0, 0, 1], [0, 2, 0], [3, 0, 0]], False),      # 3 must be above 2
    ([[3, 0, 0], [0, 0, 1], [0, 2, 2]], False),      # 2 twice
    ([[3, 0], [0, 1]], False),
])
def test_matrix_conditions(got, ok):
    assert matches("matrix_conditions", got, [[3, 0, 0], [0, 0, 1], [0, 2, 0]], MATRIX_INPUTS) is ok


def test_matrix_conditions_impossible():
    inputs = [3, [[1, 2], [2, 3], [3, 1], [2, 3]], [[2, 1]]]
    assert matches("matrix_conditions", [], [], inputs)
    assert not matches("matrix_conditions", [[1, 0, 0], [0, 2, 0], [0, 0, 3]], [], inputs)


@pytest.mark.parametrize("got,ok", [
    ([5, 4, 6, 2, None, None, 7], True),
    ([5, 2, 6, None, 4, None, 7], True),
    ([5, 4, 6, 2, None, None, 1], False),     # 1 is right of 6
    ([5, 4, 6, None, None, None, 7], False),  # 2 is missing
    ([], False),
])
def test_bst(got, ok):
    assert matches("bst", got, [5, 4, 6, 2, None, None, 7], [[5, 3, 6, 2, 4, None, 7], 3]) is ok


def test_bst_empty():
    assert matches("bst", [], [], [[1], 1])


def test_each_unordered():
    assert matches("each_unordered", [[1, 0], [3, 2]], [[0, 1], [2, 3]])
    assert not matches("each_unordered", [[2, 3], [0, 1]], [[0, 1], [2, 3]])


REMOVE = {"function_name": "removeElement", "compare": "k_prefix_unordered",
          "cases": [{"input": [[3, 2, 2, 3], 3], "expected": [2, [2, 2]]},
                    {"input": [[0, 1, 2, 2, 3, 0, 4, 2], 2], "expected": [5, [0, 1, 3, 0, 4]]}]}


def test_count_and_first_values(tmp_path):
    code = """
class Solution:
    def removeElement(self, nums, val):
        keep = [x for x in nums if x != val][::-1]
        nums[:len(keep)] = keep
        return len(keep)
"""
    assert run(tmp_path, REMOVE, code)["status"] == "passed"
    in_order = dict(REMOVE, compare="k_prefix")
    assert run(tmp_path, in_order, code)["reason"] == "wrong_answer"


def test_count_and_first_values_needs_a_count(tmp_path):
    r = run(tmp_path, REMOVE, "class Solution:\n    def removeElement(self, nums, val): return None\n")
    assert r["reason"] == "wrong_answer" and "not a count" in r["detail"]
    r = run(tmp_path, REMOVE, "class Solution:\n    def removeElement(self, nums, val): return 99\n")
    assert r["reason"] == "wrong_answer"


def test_guess_api(tmp_path):
    spec = {"function_name": "guessNumber", "api": "guess",
            "cases": [{"input": [10], "pick": 6, "expected": 6}, {"input": [1], "pick": 1, "expected": 1}]}
    code = """
class Solution:
    def guessNumber(self, n: int) -> int:
        lo, hi = 1, n
        while True:
            mid = (lo + hi) // 2
            r = guess(mid)
            if r == 0: return mid
            if r < 0: hi = mid - 1
            else: lo = mid + 1
"""
    assert run(tmp_path, spec, code)["status"] == "passed"
    no_pick = dict(spec, cases=[{"input": [10], "expected": 6}])
    assert run(tmp_path, no_pick, code)["reason"] == "bad_test_file"


def test_mountain_array(tmp_path):
    spec = {"function_name": "findInMountainArray", "args": [None, "mountain_array"],
            "cases": [{"input": [2, [1, 2, 3, 4, 5, 3, 1]], "expected": 1},
                      {"input": [3, [0, 1, 2, 4, 2, 1]], "expected": -1}]}
    code = """
class Solution:
    def findInMountainArray(self, target, mountainArr):
        for i in range(mountainArr.length()):
            if mountainArr.get(i) == target: return i
        return -1
"""
    assert run(tmp_path, spec, code)["status"] == "passed"


QUAD = {"function_name": "construct", "returns": "quad_tree",
        "cases": [{"input": [[[0, 1], [1, 0]]], "expected": [[0, None], [1, 0], [1, 1], [1, 1], [1, 0]]},
                  {"input": [[[1, 1], [1, 1]]], "expected": [[1, 1]]}]}


def test_quad_tree(tmp_path):
    code = """
class Solution:
    def construct(self, grid):
        def go(r, c, n):
            vals = {grid[i][j] for i in range(r, r + n) for j in range(c, c + n)}
            if len(vals) == 1:
                return Node(vals.pop() == 1, True)
            h = n // 2
            return Node(True, False, go(r, c, h), go(r, c + h, h), go(r + h, c, h), go(r + h, c + h, h))
        return go(0, 0, len(grid))
"""
    assert run(tmp_path, QUAD, code)["status"] == "passed"
    half_built = "class Solution:\n    def construct(self, grid): return Node(1, False)\n"
    assert run(tmp_path, QUAD, half_built)["reason"] == "wrong_answer"


def test_checker_through_the_harness(tmp_path):
    spec = {"function_name": "findOrder", "compare": "course_order",
            "cases": [{"input": [2, [[1, 0]]], "expected": [0, 1]}]}
    code = "class Solution:\n    def findOrder(self, n, pre): return [0, 1]\n"
    assert run(tmp_path, spec, code)["status"] == "passed"


# --- test files that break the rules are our fault ---------------------------------------------

@pytest.mark.parametrize("spec", [
    {"function_name": "MinStack", "mode": "design",
     "cases": [{"input": [["push"], [[1]]], "expected": [None]}]},              # no constructor first
    {"function_name": "MinStack", "mode": "design",
     "cases": [{"input": [["MinStack", "push"], [[]]], "expected": [None, None]}]},   # lengths differ
    {"function_name": "encode", "mode": "roundtrip", "cases": [{"input": [[]], "expected": []}]},  # no methods
    {"function_name": "f", "fresh_copy": True, "cases": [{"input": [1], "expected": 1}]},
    {"function_name": "f", "args": ["node_in_tree"], "cases": [{"input": [1], "expected": 1}]},
    {"function_name": "f", "returns": "intervals_x", "cases": [{"input": [1], "expected": 1}]},
])
def test_bad_test_files(tmp_path, spec):
    r = run(tmp_path, spec, "class Solution:\n    pass\n")
    assert (r["status"], r["reason"]) == ("error", "bad_test_file")


def test_a_node_value_missing_from_the_tree_is_our_fault(tmp_path):
    spec = dict(LCA, cases=[{"input": [[1, 2], 1, 9], "expected": 1}])
    r = run(tmp_path, spec, "class Solution:\n    def lowestCommonAncestor(self, root, p, q): return root\n")
    assert (r["status"], r["reason"]) == ("error", "bad_test_case")
