"""Builds problems/<slug>.json for the 100 NeetCode 250 problems outside the NeetCode 150.

    python tools/build_250.py            # every problem
    python tools/build_250.py sqrtx      # only these

Each test file holds NeetCode's own examples (tools/neetcode250_examples.json, taken from
each problem's page), the edge cases below, and random inputs from a fixed seed, so a
rebuild gives the same file. Expected values come from running the known-correct
solution in tests/reference/<slug>.py; `python -m pytest` then checks every file again
through the harness.

Random inputs stay small: the files check that an answer is right, not how fast it is.
"""

import copy
import json
import random
import string
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from harness import problem as problem_file  # noqa: E402
from harness.base_setup import BASE_SETUP, CLASSES  # noqa: E402
from harness.child import build_args, to_json_side  # noqa: E402
from harness.compare import PREFIX_MODES  # noqa: E402

EXAMPLES = json.loads((REPO / "tools" / "neetcode250_examples.json").read_text(encoding="utf-8"))
RANDOM_CASES = 14


# --- random input helpers -----------------------------------------------------------

def ints(r, n, lo, hi):
    return [r.randint(lo, hi) for _ in range(n)]


def word(r, n, letters=string.ascii_lowercase):
    return "".join(r.choice(letters) for _ in range(n))


def level_order(nodes: dict, root) -> list:
    """nodes: id -> [val, left id, right id]. LeetCode level order, trailing nulls cut."""
    out, queue = [], [root]
    while queue:
        n = queue.pop(0)
        if n is None:
            out.append(None)
            continue
        val, left, right = nodes[n]
        out.append(val)
        queue += [left, right]
    while out and out[-1] is None:
        out.pop()
    return out


def random_tree(r, values: list) -> list:
    """A random shape holding `values` (in level order of insertion)."""
    if not values:
        return []
    nodes = {0: [values[0], None, None]}
    for i, v in enumerate(values[1:], 1):
        while True:
            parent = r.choice(list(nodes))
            side = r.choice((1, 2))
            if nodes[parent][side] is None:
                nodes[parent][side] = i
                nodes[i] = [v, None, None]
                break
    return level_order(nodes, 0)


def bst(values: list) -> list:
    """The binary search tree made by inserting `values` in order."""
    if not values:
        return []
    nodes = {0: [values[0], None, None]}
    for i, v in enumerate(values[1:], 1):
        cur = 0
        while True:
            side = 1 if v < nodes[cur][0] else 2
            if nodes[cur][side] is None:
                nodes[cur][side] = i
                nodes[i] = [v, None, None]
                break
            cur = nodes[cur][side]
    return level_order(nodes, 0)


def design_ops(r, cls, ctor_args, steps, pick):
    """[operations, arguments] for a design class; pick(r, state) -> (op, args)."""
    ops, args, state = [cls], [ctor_args], {}
    for _ in range(steps):
        op, a = pick(r, state)
        ops.append(op)
        args.append(a)
    return [ops, args]


def connected_edges(r, n, extra, weight=None):
    """Edges of a random connected graph on 0..n-1, no repeats."""
    edges, seen = [], set()
    for v in range(1, n):
        u = r.randrange(v)
        seen.add((u, v))
        edges.append([u, v])
    tries = 0
    while len(edges) < n - 1 + extra and tries < 200:
        tries += 1
        u, v = sorted(r.sample(range(n), 2))
        if (u, v) not in seen:
            seen.add((u, v))
            edges.append([u, v])
    r.shuffle(edges)
    return [e + [weight(r)] for e in edges] if weight else edges


def roman(n):
    out = []
    for value, sym in ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
                       (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= value:
            out.append(sym)
            n -= value
    return "".join(out)


# --- design-class operation pickers -----------------------------------------------------

def hashset_op(r, s):
    op = r.choice(["add", "add", "remove", "contains", "contains"])
    return op, [r.randint(0, 12) if r.random() < .9 else r.choice([0, 1000000])]


def hashmap_op(r, s):
    op = r.choice(["put", "put", "get", "get", "remove"])
    key = r.randint(0, 12) if r.random() < .9 else r.choice([0, 1000000])
    return op, ([key, r.randint(0, 100)] if op == "put" else [key])


def stack_or_queue_op(top_name):
    def pick(r, s):
        size = s.setdefault("size", 0)
        ops = ["push", "empty"] + ([top_name, "pop"] if size else [])
        op = r.choice(ops + ["push"])
        if op == "push":
            s["size"] += 1
            return op, [r.randint(1, 9)]
        if op == "pop":
            s["size"] -= 1
        return op, []
    return pick


def circular_op(r, s):
    op = r.choice(["enQueue", "enQueue", "deQueue", "Front", "Rear", "isEmpty", "isFull"])
    return op, ([r.randint(0, 100)] if op == "enQueue" else [])


def lfu_op(r, s):
    op = r.choice(["put", "get", "get"])
    key = r.randint(1, 5)
    return op, ([key, r.randint(0, 50)] if op == "put" else [key])


def freq_op(r, s):
    size = s.setdefault("size", 0)
    if size and r.random() < .4:
        s["size"] -= 1
        return "pop", []
    s["size"] += 1
    return "push", [r.randint(1, 5)]


def spanner_op(r, s):
    return "next", [r.randint(1, 100)]


# --- per-problem random inputs ------------------------------------------------------------
# Each returns one case: {"input": [...]} (and "pick" for the guess api).

def gen_mountain(r):
    up = sorted(r.sample(range(0, 40), r.randint(1, 6)))
    peak = up[-1] + r.randint(1, 5)
    down = sorted(r.sample(range(0, peak), r.randint(1, 6)), reverse=True)
    arr = up + [peak] + down
    target = r.choice(arr) if r.random() < .75 else r.randint(0, 50)
    return [target, arr]


def gen_decode(r, depth=0):
    parts = []
    for _ in range(r.randint(1, 3)):
        if depth < 2 and r.random() < .5:
            parts.append(f"{r.randint(1, 4)}[{gen_decode(r, depth + 1)}]")
        else:
            parts.append(word(r, r.randint(1, 3), "abc"))
    return "".join(parts)


def gen_path(r):
    parts = [r.choice(["a", "b", "home", "..", ".", "...", "_x", "", "neet"]) for _ in range(r.randint(1, 8))]
    path = "/" + "/".join(parts)
    return path + ("/" if r.random() < .3 else "")


def gen_baseball(r):
    stack, ops = [], []
    for _ in range(r.randint(1, 15)):
        choices = ["num", "num"] + (["C", "D"] if stack else []) + (["+"] if len(stack) >= 2 else [])
        c = r.choice(choices)
        if c == "num":
            v = r.randint(-30, 30)
            ops.append(str(v)); stack.append(v)
        elif c == "C":
            ops.append("C"); stack.pop()
        elif c == "D":
            ops.append("D"); stack.append(2 * stack[-1])
        else:
            ops.append("+"); stack.append(stack[-1] + stack[-2])
    return [ops]


def gen_palindrome_ii(r):
    half = word(r, r.randint(0, 6), "abc")
    s = half + (r.choice("abc") if r.random() < .5 else "") + half[::-1]
    for _ in range(r.choice([0, 1, 1, 2])):
        i = r.randint(0, len(s))
        s = s[:i] + r.choice("abcd") + s[i:]
    return [s or "a"]


def gen_merge_sorted(r):
    m, n = r.randint(0, 6), r.randint(0, 6)
    if m + n == 0:
        n = 1
    a, b = sorted(ints(r, m, -10, 10)), sorted(ints(r, n, -10, 10))
    return [a + [0] * n, m, b, n]


def gen_rotated_dups(r):
    nums = sorted(ints(r, r.randint(1, 12), 0, 6))
    k = r.randrange(len(nums))
    nums = nums[k:] + nums[:k]
    return [nums, r.choice(nums) if r.random() < .6 else r.randint(0, 8)]


def gen_island(r):
    rows, cols = r.randint(1, 6), r.randint(1, 6)
    grid = [[0] * cols for _ in range(rows)]
    cr, cc = r.randrange(rows), r.randrange(cols)
    grid[cr][cc] = 1
    for _ in range(r.randint(0, rows * cols)):
        dr, dc = r.choice(((1, 0), (-1, 0), (0, 1), (0, -1)))
        if 0 <= cr + dr < rows and 0 <= cc + dc < cols:
            cr, cc = cr + dr, cc + dc
            grid[cr][cc] = 1
    return [grid]


def gen_alien(r):
    order = list(string.ascii_lowercase)
    r.shuffle(order)
    letters = order[:4]
    words = [word(r, r.randint(1, 4), letters) for _ in range(r.randint(1, 6))]
    if r.random() < .5:
        rank = {c: i for i, c in enumerate(order)}
        words.sort(key=lambda w: [rank[c] for c in w])
    return [words, "".join(order)]


def gen_judge(r):
    n = r.randint(1, 6)
    pairs = set()
    judge = r.randint(1, n) if r.random() < .6 else None
    if judge:
        for p in range(1, n + 1):
            if p != judge and r.random() < .9:
                pairs.add((p, judge))
    for _ in range(r.randint(0, n * 2)):
        a, b = r.randint(1, n), r.randint(1, n)
        if a != b and a != judge:
            pairs.add((a, b))
    trust = [list(p) for p in pairs]
    r.shuffle(trust)
    return [n, trust]


def gen_lock(r):
    def code():
        return "".join(str(r.randint(0, 9)) for _ in range(4))
    target = code()
    dead = list({code() for _ in range(r.randint(0, 8))} - {target})
    if r.random() < .2:
        dead.append("0000")
    return [dead, target]


def gen_prereq(r):
    n = r.randint(2, 7)
    order = list(range(n))
    r.shuffle(order)
    edges = set()
    for _ in range(r.randint(0, n * 2)):
        i, j = sorted(r.sample(range(n), 2))
        edges.add((order[i], order[j]))
    queries = [r.sample(range(n), 2) for _ in range(r.randint(1, 6))]
    return [n, [list(e) for e in edges], queries]


def gen_accounts(r):
    names = ["neet", "alice", "bob"]
    emails = [f"{w}@mail.com" for w in ("a", "b", "c", "d", "e", "f", "g", "h")]
    owner = {e: r.choice(names) for e in emails}
    accounts = []
    for _ in range(r.randint(1, 6)):
        name = r.choice(names)
        own = [e for e in emails if owner[e] == name] or [f"{name}@solo.com"]
        accounts.append([name] + r.sample(own, r.randint(1, len(own))))
    return [accounts]


def gen_division(r):
    names = ["a", "b", "c", "d", "x", "y"]
    value = {v: r.choice([0.5, 1.0, 2.0, 3.0, 4.0, 1.5]) for v in names}
    eqs, vals = [], []
    for _ in range(r.randint(1, 5)):
        a, b = r.sample(names, 2)
        eqs.append([a, b])
        vals.append(value[a] / value[b])
    queries = [[r.choice(names + ["q"]), r.choice(names + ["q"])] for _ in range(r.randint(1, 5))]
    return [eqs, vals, queries]


def gen_mht(r):
    n = r.randint(1, 12)
    return [n, connected_edges(r, n, 0)]


def gen_critical(r):
    n = r.randint(2, 6)
    return [n, connected_edges(r, n, r.randint(0, 5), weight=lambda r: r.randint(1, 4))]


def gen_matrix_conditions(r):
    k = r.randint(2, 5)
    def conds():
        out = []
        for _ in range(r.randint(1, k + 1)):
            a, b = r.sample(range(1, k + 1), 2)
            out.append([a, b])
        return out
    return [k, conds(), conds()]


def gen_stone_game(r):
    n = r.randrange(2, 11, 2)
    piles = ints(r, n, 1, 20)
    if sum(piles) % 2 == 0:
        piles[0] += 1
    return [piles]


def gen_meetings(r):
    n = r.randint(1, 4)
    starts = r.sample(range(0, 30), r.randint(1, 8))
    return [n, [[s, s + r.randint(1, 10)] for s in starts]]


def gen_quad(r):
    size = r.choice([1, 2, 4, 4, 8])
    grid = [[0] * size for _ in range(size)]
    def fill(r0, c0, n):
        if n == 1 or r.random() < .35:
            v = r.randint(0, 1)
            for i in range(r0, r0 + n):
                for j in range(c0, c0 + n):
                    grid[i][j] = v
            return
        h = n // 2
        for dr, dc in ((0, 0), (0, h), (h, 0), (h, h)):
            fill(r0 + dr, c0 + dc, h)
    fill(0, 0, size)
    return [grid]


def gen_word_break_ii(r):
    words = list({word(r, r.randint(1, 4), "abc") for _ in range(r.randint(1, 6))})
    s = "".join(r.choice(words) for _ in range(r.randint(1, 4)))
    if r.random() < .2:
        s += "c"
    return [s, words]


def gen_matchsticks(r):
    if r.random() < .5:
        side = r.randint(1, 8)
        sticks = []
        for _ in range(4):
            left = side
            while left:
                x = r.randint(1, left)
                sticks.append(x)
                left -= x
        sticks = sticks[:15]
        r.shuffle(sticks)
        return [sticks]
    return [ints(r, r.randint(1, 10), 1, 10)]


def gen_k_subsets(r):
    if r.random() < .5:
        k, target = r.randint(1, 4), r.randint(2, 8)
        nums = []
        for _ in range(k):
            left = target
            while left:
                x = r.randint(1, left)
                nums.append(x)
                left -= x
        nums = nums[:16]
        r.shuffle(nums)
        return [nums, min(k, len(nums))]
    nums = ints(r, r.randint(1, 10), 1, 10)
    return [nums, r.randint(1, len(nums))]


def gen_happy(r):
    a, b, c = r.randint(0, 7), r.randint(0, 7), r.randint(0, 7)
    if a + b + c == 0:
        c = 1
    return [a, b, c]


def gen_reorganize(r):
    letters = r.sample("abcde", r.randint(1, 3))
    return ["".join(r.choice(letters) for _ in range(r.randint(1, 10)))]


def gen_cpu(r):
    return [[[r.randint(1, 10), r.randint(1, 10)] for _ in range(r.randint(1, 8))]]


def gen_trips(r):
    trips = []
    for _ in range(r.randint(1, 6)):
        a = r.randint(0, 10)
        trips.append([r.randint(1, 5), a, a + r.randint(1, 6)])
    return [trips, r.randint(1, 12)]


def gen_ipo(r):
    n = r.randint(1, 6)
    return [r.randint(1, n + 1), r.randint(0, 5), ints(r, n, 0, 10), ints(r, n, 0, 8)]


def gen_k_closest(r):
    arr = sorted(ints(r, r.randint(1, 12), -10, 10))
    return [arr, r.randint(1, len(arr)), r.randint(-12, 12)]


def gen_ship(r):
    w = ints(r, r.randint(1, 12), 1, 20)
    return [w, r.randint(1, len(w))]


def gen_split(r):
    nums = ints(r, r.randint(1, 12), 0, 20)
    return [nums, r.randint(1, len(nums))]


def gen_reverse_between(r):
    n = r.randint(1, 8)
    left = r.randint(1, n)
    return [ints(r, n, -10, 10), left, r.randint(left, n)]


def gen_tree(r, lo=-20, hi=20, most=12):
    return [random_tree(r, ints(r, r.randint(0, most), lo, hi))]


def gen_bst_insert(r):
    values = r.sample(range(0, 40), r.randint(0, 10))
    val = r.choice([v for v in range(0, 40) if v not in values])
    return [bst(values), val]


def gen_bst_delete(r):
    values = r.sample(range(0, 40), r.randint(0, 10))
    key = r.choice(values) if values and r.random() < .8 else r.randint(0, 40)
    return [bst(values), key]


def gen_combination_sum4(r):
    return [r.sample(range(1, 11), r.randint(1, 5)), r.randint(1, 25)]


def gen_jump7(r):
    n = r.randint(2, 15)
    s = "0" + "".join(r.choice("0001") for _ in range(n - 1))
    lo = r.randint(1, n - 1)
    return [s, lo, r.randint(lo, n - 1)]


def gen_gcd_strings(r):
    base = word(r, r.randint(1, 3), "ab")
    a = base * r.randint(1, 4)
    b = base * r.randint(1, 4)
    if r.random() < .3:
        b += r.choice("ab")
    return [a, b]


def gen_add_binary(r):
    def binary():
        n = r.randint(0, 40)
        return bin(n)[2:] if r.random() < .7 else bin(r.randint(0, 2**40))[2:]
    return [binary(), binary()]


def gen_range_and(r):
    left = r.randint(0, 2**20)
    return [left, left + r.choice([0, 1, 3, 17, 1000, 2**10])]


def gen_paths_grid(r):
    rows, cols = r.randint(1, 5), r.randint(1, 5)
    return [[[1 if r.random() < .25 else 0 for _ in range(cols)] for _ in range(rows)]]


def gen_min_path(r):
    rows, cols = r.randint(1, 5), r.randint(1, 5)
    return [[ints(r, cols, 0, 9) for _ in range(rows)]]


def gen_effort(r):
    rows, cols = r.randint(1, 5), r.randint(1, 5)
    return [[ints(r, cols, 1, 20) for _ in range(rows)]]


def gen_gcd_traversal(r):
    return [ints(r, r.randint(1, 8), 1, 40)]


def gen_num_matrix(r):
    rows, cols = r.randint(1, 4), r.randint(1, 4)
    matrix = [ints(r, cols, -5, 9) for _ in range(rows)]
    ops, args = ["NumMatrix"], [[matrix]]
    for _ in range(r.randint(1, 6)):
        r1, r2 = sorted(r.choices(range(rows), k=2))
        c1, c2 = sorted(r.choices(range(cols), k=2))
        ops.append("sumRegion")
        args.append([r1, c1, r2, c2])
    return [ops, args]


def gen_majority(r):
    n = r.randint(1, 15)
    m = r.randint(-5, 5)
    nums = [m] * (n // 2 + 1) + ints(r, n - n // 2 - 1, -5, 5)
    r.shuffle(nums)
    return [nums]


def gen_dups_sorted(r):
    return [sorted(ints(r, r.randint(1, 15), -5, 5))]


def gen_prefix(r):
    p = word(r, r.randint(0, 3), "ab")
    return [[p + word(r, r.randint(0, 3), "ab") for _ in range(r.randint(1, 5))]]


# --- the specs ----------------------------------------------------------------------------
# slug: (fields for the test file, edge cases, random generator)

def calls(fn, **fields):
    return {"function_name": fn, **fields}


def design(cls, ctor_args=(), steps=(8, 30), pick=None, ctor=None):
    def gen(r):
        a = ctor(r) if ctor else list(ctor_args)
        return design_ops(r, cls, a, r.randint(*steps), pick)
    return gen


SPECS = {
    # Arrays & Hashing
    "concatenation-of-array": (calls("getConcatenation"), [[[1]], [[1, 1]]],
                               lambda r: [ints(r, r.randint(1, 12), 1, 1000)]),
    "longest-common-prefix": (calls("longestCommonPrefix"),
                              [[[""]], [["a"]], [["ab", "a"]], [["", "b"]], [["abc", "abc"]], [["ab", "cd"]]],
                              gen_prefix),
    "remove-element": (calls("removeElement", compare="k_prefix_unordered"),
                       [[[], 0], [[1], 1], [[2], 3], [[4, 4, 4], 4]],
                       lambda r: [ints(r, r.randint(0, 12), 0, 4), r.randint(0, 4)]),
    "majority-element": (calls("majorityElement"), [[[7]], [[1, 2, 1]], [[-1, -1, 2]]], gen_majority),
    "design-hashset": (calls("MyHashSet", mode="design"), [], design("MyHashSet", pick=hashset_op)),
    "design-hashmap": (calls("MyHashMap", mode="design"), [], design("MyHashMap", pick=hashmap_op)),
    "sort-an-array": (calls("sortArray"), [[[1]], [[2, 1]], [[3, 3, 3]], [[-5, 0, 5, -5]]],
                      lambda r: [ints(r, r.randint(1, 30), -50, 50)]),
    "sort-colors": (calls("sortColors", compare="in_place", args=[None]),
                    [[[0]], [[2, 0]], [[2, 2, 1, 1, 0, 0]], [[1, 1, 1]]],
                    lambda r: [ints(r, r.randint(1, 15), 0, 2)]),
    "range-sum-query-2d-immutable": (calls("NumMatrix", mode="design"), [], gen_num_matrix),
    "best-time-to-buy-and-sell-stock-ii": (calls("maxProfit"), [[[5]], [[5, 4, 3]], [[1, 5]]],
                                           lambda r: [ints(r, r.randint(1, 15), 0, 20)]),
    "majority-element-ii": (calls("majorityElement", compare="unordered"),
                            [[[1]], [[1, 2]], [[1, 2, 3]], [[3, 3, 4]]],
                            lambda r: [ints(r, r.randint(1, 12), -3, 3)]),
    "subarray-sum-equals-k": (calls("subarraySum"), [[[1], 0], [[0, 0, 0], 0], [[1, -1, 1], 1]],
                              lambda r: [ints(r, r.randint(1, 15), -4, 4), r.randint(-4, 6)]),
    "first-missing-positive": (calls("firstMissingPositive"),
                               [[[1]], [[2]], [[-1, -2]], [[1, 1]], [[1, 2, 3]], [[2147483647]]],
                               lambda r: [ints(r, r.randint(1, 12), -3, 12)]),
    # Two Pointers
    "reverse-string": (calls("reverseString", compare="in_place", args=[None]),
                       [[["a"]], [["a", "b"]], [["H", "a", "n", "n", "a", "h"]]],
                       lambda r: [list(word(r, r.randint(1, 12), string.ascii_letters))]),
    "valid-palindrome-ii": (calls("validPalindrome"), [["a"], ["ab"], ["abc"], ["abca"], ["deeee"], ["eedede"]],
                            gen_palindrome_ii),
    "merge-strings-alternately": (calls("mergeAlternately"), [["a", "b"], ["abc", "x"], ["x", "abc"]],
                                  lambda r: [word(r, r.randint(1, 6)), word(r, r.randint(1, 6))]),
    "merge-sorted-array": (calls("merge", compare="in_place", args=[None]),
                           [[[1], 1, [], 0], [[0], 0, [1], 1], [[2, 0], 1, [1], 1], [[4, 5, 6, 0, 0, 0], 3, [1, 2, 3], 3]],
                           gen_merge_sorted),
    "remove-duplicates-from-sorted-array": (calls("removeDuplicates", compare="k_prefix"),
                                            [[[1]], [[1, 1]], [[1, 2]], [[-3, -3, 0, 0, 0, 5]]], gen_dups_sorted),
    "4sum": (calls("fourSum", compare="unordered_nested"),
             [[[1], 1], [[2, 2, 2, 2, 2], 8], [[0, 0, 0, 0], 1], [[1000000000, 1000000000, 1000000000, 1000000000], -294967296]],
             lambda r: [ints(r, r.randint(1, 12), -5, 5), r.randint(-6, 6)]),
    "rotate-array": (calls("rotate", compare="in_place", args=[None]),
                     [[[1], 0], [[1], 5], [[1, 2], 3], [[1, 2, 3], 3]],
                     lambda r: [ints(r, r.randint(1, 10), -9, 9), r.randint(0, 20)]),
    "boats-to-save-people": (calls("numRescueBoats"), [[[1], 1], [[3, 3], 3], [[1, 1], 2]],
                             lambda r: (lambda lim: [ints(r, r.randint(1, 12), 1, lim), lim])(r.randint(1, 10))),
    # Sliding Window
    "contains-duplicate-ii": (calls("containsNearbyDuplicate"), [[[1], 0], [[1, 1], 0], [[1, 1], 1], [[1, 2, 1], 1]],
                              lambda r: [ints(r, r.randint(1, 12), 0, 6), r.randint(0, 5)]),
    "minimum-size-subarray-sum": (calls("minSubArrayLen"), [[1, [1]], [5, [1]], [3, [1, 1, 1]], [4, [1, 4, 4]]],
                                  lambda r: [r.randint(1, 30), ints(r, r.randint(1, 12), 1, 10)]),
    "find-k-closest-elements": (calls("findClosestElements"),
                                [[[1], 1, 5], [[1, 2], 1, 0], [[1, 1, 2, 2], 2, 1], [[1, 3], 1, 2]], gen_k_closest),
    # Stack
    "baseball-game": (calls("calPoints"), [[["1"]], [["1", "C"]], [["-2", "D", "+"]]], gen_baseball),
    "implement-stack-using-queues": (calls("MyStack", mode="design"), [],
                                     design("MyStack", pick=stack_or_queue_op("top"))),
    "implement-queue-using-stacks": (calls("MyQueue", mode="design"), [],
                                     design("MyQueue", pick=stack_or_queue_op("peek"))),
    "asteroid-collision": (calls("asteroidCollision"), [[[5]], [[1, -1]], [[-1, 1]], [[10, 2, -5]], [[-2, -1, 1, 2]]],
                           lambda r: [[r.choice([-1, 1]) * r.randint(1, 8) for _ in range(r.randint(2, 12))]]),
    "online-stock-span": (calls("StockSpanner", mode="design"), [], design("StockSpanner", pick=spanner_op)),
    "simplify-path": (calls("simplifyPath"), [["/"], ["/../"], ["/home/"], ["/a/./b/../../c/"], ["/.../a/../b"]],
                      lambda r: [gen_path(r)]),
    "decode-string": (calls("decodeString"), [["a"], ["10[a]"], ["2[a2[bc]]"], ["abc3[d]ef"]],
                      lambda r: [gen_decode(r)]),
    "maximum-frequency-stack": (calls("FreqStack", mode="design"), [], design("FreqStack", pick=freq_op)),
    # Binary Search
    "search-insert-position": (calls("searchInsert"), [[[1], 0], [[1], 1], [[1], 2], [[1, 3], 2]],
                               lambda r: [sorted(r.sample(range(-20, 20), r.randint(1, 12))), r.randint(-22, 22)]),
    "guess-number-higher-or-lower": (calls("guessNumber", api="guess"),
                                     [{"input": [1], "pick": 1}, {"input": [2], "pick": 2},
                                      {"input": [2147483647], "pick": 2147483647},
                                      {"input": [2147483647], "pick": 1}],
                                     lambda r: (lambda n: {"input": [n], "pick": r.randint(1, n)})(
                                         r.choice([r.randint(1, 100), r.randint(1, 2**31 - 1)]))),
    "sqrtx": (calls("mySqrt"), [[0], [1], [2], [3], [4], [8], [2147395599], [2147483647]],
              lambda r: [r.choice([r.randint(0, 200), r.randint(0, 2**31 - 1)])]),
    "capacity-to-ship-packages-within-d-days": (calls("shipWithinDays"), [[[5], 1], [[1, 1, 1], 3], [[3, 2, 2, 4, 1, 4], 3]],
                                                gen_ship),
    "search-in-rotated-sorted-array-ii": (calls("search"), [[[1], 1], [[1], 0], [[1, 0, 1, 1, 1], 0], [[1, 1, 1, 1], 2]],
                                          gen_rotated_dups),
    "split-array-largest-sum": (calls("splitArray"), [[[0], 1], [[1, 4, 4], 3], [[7, 2, 5, 10, 8], 2]], gen_split),
    "find-in-mountain-array": (calls("findInMountainArray", args=[None, "mountain_array"]),
                               [[1, [1, 5, 2]], [2, [1, 5, 2]], [5, [1, 5, 2]], [3, [1, 2, 3, 4, 5, 3, 1]],
                                [0, [0, 5, 3, 1]]], gen_mountain),
    # Linked List
    "reverse-linked-list-ii": (calls("reverseBetween", args=["linked_list"], returns="linked_list"),
                               [[[5], 1, 1], [[3, 5], 1, 2], [[1, 2, 3], 2, 2]], gen_reverse_between),
    "design-circular-queue": (calls("MyCircularQueue", mode="design"), [],
                              design("MyCircularQueue", pick=circular_op, ctor=lambda r: [r.randint(1, 4)])),
    "lfu-cache": (calls("LFUCache", mode="design"), [],
                  design("LFUCache", pick=lfu_op, ctor=lambda r: [r.randint(1, 3)], steps=(10, 35))),
    # Trees
    "binary-tree-inorder-traversal": (calls("inorderTraversal", args=["tree"]), [[[]], [[1]], [[1, None, 2, 3]]], gen_tree),
    "binary-tree-preorder-traversal": (calls("preorderTraversal", args=["tree"]), [[[]], [[1]], [[1, None, 2, 3]]], gen_tree),
    "binary-tree-postorder-traversal": (calls("postorderTraversal", args=["tree"]), [[[]], [[1]], [[1, None, 2, 3]]], gen_tree),
    "insert-into-a-binary-search-tree": (calls("insertIntoBST", args=["tree"], returns="tree", compare="bst"),
                                         [[[], 5], [[4], 2], [[4], 7]], gen_bst_insert),
    "delete-node-in-a-bst": (calls("deleteNode", args=["tree"], returns="tree", compare="bst"),
                             [[[], 0], [[5], 5], [[5], 4], [[5, 3, 6, 2, 4, None, 7], 5], [[5, 3, 6, 2, 4, None, 7], 0]],
                             gen_bst_delete),
    "construct-quad-tree": (calls("construct", returns="quad_tree"), [[[[1]]], [[[0]]], [[[1, 1], [1, 1]]]], gen_quad),
    "house-robber-iii": (calls("rob", args=["tree"]), [[[5]], [[3, 2, 3, None, 3, None, 1]], [[4, 1, None, 2, None, 3]]],
                         lambda r: gen_tree(r, 0, 20)),
    "delete-leaves-with-a-given-value": (calls("removeLeafNodes", args=["tree"], returns="tree"),
                                         [[[1], 1], [[1], 2], [[1, 1, 1], 1], [[1, 2, None, 2, None, 2], 2]],
                                         lambda r: [random_tree(r, ints(r, r.randint(1, 12), 1, 3)), r.randint(1, 3)]),
    # Heap / Priority Queue
    "single-threaded-cpu": (calls("getOrder"), [[[[1, 1]]], [[[5, 2], [5, 2], [5, 1]]], [[[1, 2], [100, 1]]]], gen_cpu),
    "reorganize-string": (calls("reorganizeString", compare="reorganized"), [["a"], ["aa"], ["aab"], ["aaab"], ["abab"]],
                          gen_reorganize),
    "longest-happy-string": (calls("longestDiverseString", compare="happy_string"),
                             [[0, 0, 1], [0, 0, 7], [7, 1, 0], [2, 2, 1]], gen_happy),
    "car-pooling": (calls("carPooling"), [[[[2, 1, 5], [3, 3, 7]], 4], [[[2, 1, 5], [3, 5, 7]], 3], [[[3, 0, 1]], 2]],
                    gen_trips),
    "ipo": (calls("findMaximizedCapital"), [[1, 0, [1], [1]], [1, 2, [1], [1]], [3, 0, [1, 2, 3], [0, 1, 2]]], gen_ipo),
    # Backtracking
    "sum-of-all-subset-xor-totals": (calls("subsetXORSum"), [[[1]], [[20]], [[5, 5]], [[1, 2, 4]]],
                                     lambda r: [ints(r, r.randint(1, 12), 1, 20)]),
    "combinations": (calls("combine", compare="unordered_nested"), [[1, 1], [4, 4], [4, 1], [5, 2]],
                     lambda r: (lambda n: [n, r.randint(1, n)])(r.randint(1, 8))),
    "permutations-ii": (calls("permuteUnique", compare="unordered"), [[[1]], [[1, 1]], [[2, 2, 2]], [[-1, 0, 1]]],
                        lambda r: [ints(r, r.randint(1, 6), -2, 2)]),
    "matchsticks-to-square": (calls("makesquare"), [[[1]], [[1, 1, 1, 1]], [[2, 2, 2, 2, 4]], [[5, 5, 5, 5, 4, 4, 4, 4, 3, 3, 3, 3]]],
                              gen_matchsticks),
    "partition-to-k-equal-sum-subsets": (calls("canPartitionKSubsets"), [[[5], 1], [[1, 2], 2], [[2, 2, 2, 2, 3, 4, 5], 4]],
                                         gen_k_subsets),
    "n-queens-ii": (calls("totalNQueens"), [[n] for n in range(1, 10)], None),
    "word-break-ii": (calls("wordBreak", compare="unordered"), [["a", ["a"]], ["a", ["b"]], ["aaaa", ["a", "aa"]]],
                      gen_word_break_ii),
    # Tries
    "extra-characters-in-a-string": (calls("minExtraChar"), [["a", ["a"]], ["a", ["b"]], ["abc", ["ab", "bc"]]],
                                     lambda r: [word(r, r.randint(1, 12), "abc"),
                                                list({word(r, r.randint(1, 3), "abc") for _ in range(r.randint(1, 6))})]),
    # Graphs
    "island-perimeter": (calls("islandPerimeter"), [[[[1]]], [[[1, 0]]], [[[1, 1], [1, 1]]]], gen_island),
    "verifying-an-alien-dictionary": (calls("isAlienSorted"),
                                      [[["a"], string.ascii_lowercase], [["apple", "app"], string.ascii_lowercase],
                                       [["app", "apple"], string.ascii_lowercase]], gen_alien),
    "find-the-town-judge": (calls("findJudge"), [[1, []], [2, []], [2, [[1, 2]]], [3, [[1, 2], [2, 3]]]], gen_judge),
    "open-the-lock": (calls("openLock"), [[[], "0000"], [["0000"], "8888"], [[], "0009"], [[], "5555"]], gen_lock),
    "course-schedule-iv": (calls("checkIfPrerequisite"), [[2, [], [[1, 0], [0, 1]]], [3, [[0, 1], [1, 2]], [[0, 2], [2, 0]]]],
                           gen_prereq),
    "accounts-merge": (calls("accountsMerge", compare="unordered"),
                       [[[["a", "x@m.com"]]], [[["a", "x@m.com"], ["a", "x@m.com", "y@m.com"]]]], gen_accounts),
    "evaluate-division": (calls("calcEquation", compare="float"),
                          [[[["a", "b"]], [2.0], [["a", "b"], ["b", "a"], ["a", "a"], ["x", "x"], ["a", "x"]]]],
                          gen_division),
    "minimum-height-trees": (calls("findMinHeightTrees", compare="unordered"),
                             [[1, []], [2, [[0, 1]]], [3, [[0, 1], [1, 2]]]], gen_mht),
    # Advanced Graphs
    "path-with-minimum-effort": (calls("minimumEffortPath"), [[[[1]]], [[[1, 10]]], [[[1, 2, 3], [3, 8, 4], [5, 3, 5]]]],
                                 gen_effort),
    "find-critical-and-pseudo-critical-edges-in-minimum-spanning-tree": (
        calls("findCriticalAndPseudoCriticalEdges", compare="each_unordered"),
        [[2, [[0, 1, 1]]], [3, [[0, 1, 1], [1, 2, 1], [0, 2, 1]]]], gen_critical),
    "build-a-matrix-with-conditions": (calls("buildMatrix", compare="matrix_conditions"),
                                       [[2, [[1, 2]], [[2, 1]]], [2, [[1, 2], [2, 1]], [[1, 2]]]], gen_matrix_conditions),
    "greatest-common-divisor-traversal": (calls("canTraverseAllPairs"), [[[1]], [[1, 1]], [[5]], [[2, 3]], [[4, 6, 9]]],
                                          gen_gcd_traversal),
    # 1-D Dynamic Programming
    "n-th-tribonacci-number": (calls("tribonacci"), [[0], [1], [2], [3], [37]], lambda r: [r.randint(0, 37)]),
    "combination-sum-iv": (calls("combinationSum4"), [[[1], 1], [[2], 1], [[9], 3], [[1, 2, 3], 4]],
                           gen_combination_sum4),
    "perfect-squares": (calls("numSquares"), [[1], [2], [3], [4], [12], [13], [7927]], lambda r: [r.randint(1, 2000)]),
    "integer-break": (calls("integerBreak"), [[2], [3], [4], [10], [58]], lambda r: [r.randint(2, 58)]),
    "stone-game-iii": (calls("stoneGameIII"), [[[1]], [[-1]], [[0]], [[1, 2, 3, 7]], [[1, 2, 3, -9]], [[1, 2, 3, 6]]],
                       lambda r: [ints(r, r.randint(1, 12), -10, 10)]),
    # 2-D Dynamic Programming
    "unique-paths-ii": (calls("uniquePathsWithObstacles"), [[[[0]]], [[[1]]], [[[0, 1]]], [[[0], [0]]], [[[0, 0], [0, 1]]]],
                        gen_paths_grid),
    "minimum-path-sum": (calls("minPathSum"), [[[[0]]], [[[5]]], [[[1, 2, 3]]], [[[1], [2], [3]]]], gen_min_path),
    "last-stone-weight-ii": (calls("lastStoneWeightII"), [[[1]], [[2, 2]], [[31, 26, 33, 21, 40]]],
                             lambda r: [ints(r, r.randint(1, 12), 1, 40)]),
    "stone-game": (calls("stoneGame"), [[[1, 2]], [[5, 3, 4, 5]], [[3, 7, 2, 3]]], gen_stone_game),
    "stone-game-ii": (calls("stoneGameII"), [[[1]], [[1, 2]], [[2, 7, 9, 4, 4]], [[1, 2, 3, 4, 5, 100]]],
                      lambda r: [ints(r, r.randint(1, 14), 1, 20)]),
    # Greedy
    "lemonade-change": (calls("lemonadeChange"), [[[5]], [[10]], [[5, 20]], [[5, 5, 10, 10, 20]], [[5, 5, 5, 20]]],
                        lambda r: [[r.choice([5, 5, 10, 20]) for _ in range(r.randint(1, 12))]]),
    "maximum-sum-circular-subarray": (calls("maxSubarraySumCircular"), [[[1]], [[-3]], [[-3, -2, -3]], [[5, -3, 5]]],
                                      lambda r: [ints(r, r.randint(1, 12), -10, 10)]),
    "longest-turbulent-subarray": (calls("maxTurbulenceSize"), [[[1]], [[1, 1]], [[1, 2]], [[9, 4, 2, 10, 7, 8, 8, 1, 9]]],
                                   lambda r: [ints(r, r.randint(1, 15), 0, 5)]),
    "jump-game-vii": (calls("canReach"), [["00", 1, 1], ["01", 1, 1], ["011010", 2, 3], ["01101110", 2, 3]], gen_jump7),
    "dota2-senate": (calls("predictPartyVictory"), [["R"], ["D"], ["RD"], ["DR"], ["RDD"], ["DDRRR"]],
                     lambda r: ["".join(r.choice("RD") for _ in range(r.randint(1, 12)))]),
    "candy": (calls("candy"), [[[1]], [[1, 1]], [[1, 2]], [[2, 1]], [[1, 0, 2]], [[1, 3, 2, 2, 1]]],
              lambda r: [ints(r, r.randint(1, 15), 0, 6)]),
    # Intervals
    "meeting-rooms-iii": (calls("mostBooked"), [[1, [[0, 1]]], [2, [[0, 10], [1, 5], [2, 7], [3, 4]]],
                                                 [3, [[1, 20], [2, 10], [3, 5], [4, 9], [6, 8]]]], gen_meetings),
    # Math & Geometry
    "excel-sheet-column-title": (calls("convertToTitle"), [[1], [26], [27], [28], [52], [701], [702], [2147483647]],
                                 lambda r: [r.randint(1, 20000)]),
    "greatest-common-divisor-of-strings": (calls("gcdOfStrings"), [["A", "A"], ["A", "B"], ["ABAB", "AB"], ["ABAB", "ABA"]],
                                           gen_gcd_strings),
    "insert-greatest-common-divisors-in-linked-list": (
        calls("insertGreatestCommonDivisors", args=["linked_list"], returns="linked_list"),
        [[[7]], [[18, 6, 10, 3]], [[1, 1]]], lambda r: [ints(r, r.randint(1, 8), 1, 60)]),
    "transpose-matrix": (calls("transpose"), [[[[1]]], [[[1, 2, 3]]], [[[1], [2]]]],
                         lambda r: (lambda rows, cols: [[ints(r, cols, -9, 9) for _ in range(rows)]])(
                             r.randint(1, 4), r.randint(1, 4))),
    "roman-to-integer": (calls("romanToInt"), [["I"], ["IV"], ["IX"], ["XL"], ["MCMXCIV"], ["MMMCMXCIX"]],
                         lambda r: [roman(r.randint(1, 3999))]),
    # Bit Manipulation
    "add-binary": (calls("addBinary"), [["0", "0"], ["1", "0"], ["1", "1"], ["1111", "1"]], gen_add_binary),
    "bitwise-and-of-numbers-range": (calls("rangeBitwiseAnd"), [[0, 0], [1, 1], [0, 2147483647], [2147483646, 2147483647]],
                                     gen_range_and),
    "minimum-array-end": (calls("minEnd"), [[1, 1], [1, 7], [2, 7], [3, 4], [100000000, 100000000]],
                          lambda r: [r.randint(1, 60), r.randint(1, 60)]),
}


# --- running the reference ---------------------------------------------------------------

def namespace(spec: dict, code: str) -> dict:
    ns: dict = {"__name__": "solution"}
    exec(compile(BASE_SETUP, "<base setup>", "exec"), ns)
    for key in problem_file.classes_needed(spec):
        exec(compile(CLASSES[key], f"<{key}>", "exec"), ns)
    exec(compile(code, "<reference>", "exec"), ns)
    return ns


def expected(spec: dict, case: dict, code: str):
    ns = namespace(spec, code)
    Cls = ns[spec["class_name"]]
    if spec["mode"] == "design":
        ops, op_args = copy.deepcopy(case["input"])
        obj = Cls(*op_args[0])
        return [None] + [getattr(obj, op)(*a) for op, a in zip(ops[1:], op_args[1:])]
    if spec["api"] == "guess":
        from harness.child import guess_api
        ns["guess"] = guess_api(case["pick"])
    args = build_args(spec, case, ns, 0)
    out = getattr(Cls(), spec["function_name"])(*args)
    if spec["compare"] in PREFIX_MODES:
        return [out, list(args[0][:out])]
    if spec["compare"] == "in_place":
        return to_json_side(spec["args"][0] if spec["args"] else None, args[0])
    return to_json_side(spec["returns"], out)


def build(slug: str) -> dict:
    fields, edges, gen = SPECS[slug]
    info = EXAMPLES[slug]
    spec = {"title": info["title"], **fields}
    for k, v in (("mode", "call"), ("compare", "exact"), ("args", []), ("returns", None), ("api", None)):
        spec.setdefault(k, v)
    spec.setdefault("class_name", spec["function_name"] if spec["mode"] == "design" else "Solution")

    r = random.Random(slug)
    raw = [dict(c) for c in info["examples"]]
    raw += [e if isinstance(e, dict) else {"input": e} for e in edges]
    if gen:
        for _ in range(RANDOM_CASES):
            g = gen(r)
            raw.append(g if isinstance(g, dict) else {"input": g})

    code = (REPO / "tests" / "reference" / f"{slug}.py").read_text(encoding="utf-8")
    cases, seen = [], set()
    for c in raw:
        key = json.dumps([c["input"], c.get("pick")], sort_keys=True)
        if key in seen:
            continue
        seen.add(key)
        value = json.loads(json.dumps(expected(spec, c, code)))
        case = {"input": c["input"], "expected": value}
        if "pick" in c:
            case["pick"] = c["pick"]
        cases.append(case)

    out = {"title": info["title"], **fields, "cases": cases}
    problem_file.check(copy.deepcopy(out), slug)
    return out


def main(argv: list[str]) -> int:
    slugs = argv[1:] or sorted(SPECS)
    missing = set(EXAMPLES) ^ set(SPECS)
    if missing:
        raise SystemExit(f"examples and specs differ: {sorted(missing)}")
    for slug in slugs:
        data = build(slug)
        path = REPO / "problems" / f"{slug}.json"
        path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{slug}: {len(data['cases'])} cases")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
