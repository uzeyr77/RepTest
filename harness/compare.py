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
"""

import json
from collections import defaultdict
from typing import Any

FLOAT_TOLERANCE = 1e-5
CHECKERS = ("course_order", "alien_order", "palindrome")
MODES = ("exact", "unordered", "unordered_nested", "float", "in_place", *CHECKERS)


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


_CHECK = {"course_order": course_order, "alien_order": alien_order, "palindrome": palindrome}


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
    if mode == "float":
        return _close(got, expected)
    raise ValueError(f"unknown compare mode {mode!r}")
