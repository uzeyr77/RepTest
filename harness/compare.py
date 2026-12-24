"""How a returned value is compared with the expected one, per problem.

A test file names one mode in "compare":

- exact:            equal, after tuples become lists
- unordered:        the same items in any order (Top K Frequent)
- unordered_nested: any order inside each group, and groups in any order (Group Anagrams)
- float:            numbers within 1e-5 (Find Median), also inside lists
- in_place:         the method returns nothing; the first argument after the call
                    must equal expected (Rotate Image)

Problems with more than one right answer are checked against their input instead:

- course_order:     any order that takes every course after its prerequisites, or []
                    exactly when expected is [] (Course Schedule II)
- alien_order:      any letter order consistent with the sorted words, using every
                    letter once, or "" exactly when expected is "" (Foreign Dictionary)
- palindrome:       a palindromic substring of s as long as expected (Longest
                    Palindromic Substring)
- reorganized:      a rearrangement of s with no two equal letters side by side, or ""
                    exactly when expected is "" (Reorganize String)
- happy_string:     as long as expected, at most a, b and c of each letter, and no
                    letter three times in a row (Longest Happy String)
- matrix_conditions: a k x k matrix holding 1..k once each, zeros elsewhere, that meets
                    every row and column condition, or [] exactly when expected is []
                    (Build a Matrix With Conditions)
- bst:              a valid binary search tree holding the same values as expected, in
                    level order (Insert into a BST, Delete Node in a BST)

Two more modes:

- each_unordered:   groups in order, any order inside each group (Critical and
                    Pseudo-Critical Edges)
- k_prefix, k_prefix_unordered: the method returns k and leaves the answer in the first
                    k slots of argument 0. got and expected are [k, those k values];
                    the second mode takes the k values in any order (Remove Element)
"""

import json
from collections import Counter, defaultdict, deque
from typing import Any

FLOAT_TOLERANCE = 1e-5
CHECKERS = ("course_order", "alien_order", "palindrome", "reorganized", "happy_string",
            "matrix_conditions", "bst")
PREFIX_MODES = ("k_prefix", "k_prefix_unordered")
MODES = ("exact", "unordered", "unordered_nested", "each_unordered", "float", "in_place",
         *PREFIX_MODES, *CHECKERS)


def normalise(value: Any) -> Any:
    """Tuples become lists, recursively, so (1, 2) matches the JSON [1, 2]."""
    if isinstance(value, (list, tuple)):
        return [normalise(v) for v in value]
    if isinstance(value, dict):
        return {k: normalise(v) for k, v in value.items()}
    return value


def _key(value: Any) -> str:
    return json.dumps(value, sort_keys=True, default=repr)


def _sorted(items: Any) -> Any:
    return sorted(items, key=_key) if isinstance(items, list) else items


def _close(a: Any, b: Any) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b  # True must not match 1
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= FLOAT_TOLERANCE
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_close(x, y) for x, y in zip(a, b))
    return a == b


def course_order(got: Any, expected: Any, inputs: list) -> bool:
    num_courses, prerequisites = inputs[0], inputs[1]
    if expected == []:
        return got == []
    if not isinstance(got, list) or sorted(got) != list(range(num_courses)):
        return False
    position = {course: i for i, course in enumerate(got)}
    return all(position[before] < position[course] for course, before in prerequisites)


def alien_order(got: Any, expected: Any, inputs: list) -> bool:
    words = inputs[0]
    if expected == "":
        return got == ""
    letters = {c for w in words for c in w}
    if not isinstance(got, str) or len(got) != len(letters) or set(got) != letters:
        return False
    rank = {c: i for i, c in enumerate(got)}
    for a, b in zip(words, words[1:]):
        for x, y in zip(a, b):
            if x != y:
                if rank[x] > rank[y]:
                    return False
                break
    return True


def palindrome(got: Any, expected: Any, inputs: list) -> bool:
    s = inputs[0]
    return (isinstance(got, str) and len(got) == len(expected) and got == got[::-1]
            and got in s)


def reorganized(got: Any, expected: Any, inputs: list) -> bool:
    s = inputs[0]
    if expected == "":
        return got == ""
    return (isinstance(got, str) and Counter(got) == Counter(s)
            and all(x != y for x, y in zip(got, got[1:])))


def happy_string(got: Any, expected: Any, inputs: list) -> bool:
    limits = dict(zip("abc", inputs[:3]))
    if not isinstance(got, str) or len(got) != len(expected) or set(got) - set("abc"):
        return False
    counts = Counter(got)
    return (all(counts[c] <= limits[c] for c in "abc")
            and not any(c * 3 in got for c in "abc"))


def matrix_conditions(got: Any, expected: Any, inputs: list) -> bool:
    k, row_conditions, col_conditions = inputs[0], inputs[1], inputs[2]
    if expected == []:
        return got == []
    if not (isinstance(got, list) and len(got) == k
            and all(isinstance(r, list) and len(r) == k for r in got)):
        return False
    where = {}
    for i, r in enumerate(got):
        for j, v in enumerate(r):
            if v != 0:
                if not isinstance(v, int) or isinstance(v, bool) or v in where:
                    return False
                where[v] = (i, j)
    if set(where) != set(range(1, k + 1)):
        return False
    return (all(where[a][0] < where[b][0] for a, b in row_conditions)
            and all(where[a][1] < where[b][1] for a, b in col_conditions))


def _tree_from_level_order(values: list) -> tuple[list, dict, dict]:
    """(vals, left, right) by node index, from LeetCode level order."""
    if not values or values[0] is None:
        return [], {}, {}
    vals, left, right = [values[0]], {}, {}
    queue, i = deque([0]), 1
    while queue and i < len(values):
        node = queue.popleft()
        for side in (left, right):
            if i < len(values):
                if values[i] is not None:
                    vals.append(values[i])
                    side[node] = len(vals) - 1
                    queue.append(len(vals) - 1)
                i += 1
    return vals, left, right


def bst(got: Any, expected: Any, inputs: list) -> bool:
    if not isinstance(got, list):
        return False
    vals, left, right = _tree_from_level_order(got)
    if Counter(map(_key, vals)) != Counter(_key(v) for v in expected if v is not None):
        return False
    if not vals:
        return True
    stack = [(0, None, None)]   # every node strictly between its bounds
    while stack:
        node, low, high = stack.pop()
        v = vals[node]
        if (low is not None and v <= low) or (high is not None and v >= high):
            return False
        if node in left:
            stack.append((left[node], low, v))
        if node in right:
            stack.append((right[node], v, high))
    return True


_CHECK = {"course_order": course_order, "alien_order": alien_order, "palindrome": palindrome,
          "reorganized": reorganized, "happy_string": happy_string,
          "matrix_conditions": matrix_conditions, "bst": bst}


def matches(mode: str, got: Any, expected: Any, inputs: list | None = None) -> bool:
    """`inputs`, the case's original arguments, is needed only by the checkers."""
    got, expected = normalise(got), normalise(expected)
    if mode in _CHECK:
        return _CHECK[mode](got, expected, inputs or [])
    if mode in ("exact", "in_place"):
        return got == expected
    if mode == "unordered":
        return _sorted(got) == _sorted(expected)
    if mode == "unordered_nested":
        if not isinstance(got, list):
            return False
        return _sorted([_sorted(g) for g in got]) == _sorted([_sorted(e) for e in expected])
    if mode == "each_unordered":
        return (isinstance(got, list) and len(got) == len(expected)
                and all(_sorted(g) == _sorted(e) for g, e in zip(got, expected)))
    if mode == "k_prefix":
        return got == expected
    if mode == "k_prefix_unordered":
        return got[0] == expected[0] and _sorted(got[1]) == _sorted(expected[1])
    if mode == "float":
        return _close(got, expected)
    raise ValueError(f"unknown compare mode {mode!r}")
