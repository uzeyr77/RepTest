"""How a returned value is compared with the expected one, per problem.

A test file names one mode in "compare":

- exact:            equal, after tuples become lists
- unordered:        the same items in any order (Top K Frequent)
- unordered_nested: any order inside each group, and groups in any order (Group Anagrams)
- float:            numbers within 1e-5 (Find Median), also inside lists
- in_place:         the method returns nothing; the first argument after the call
                    must equal expected (Rotate Image)
"""

import json
from typing import Any

FLOAT_TOLERANCE = 1e-5
MODES = ("exact", "unordered", "unordered_nested", "float", "in_place")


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


def matches(mode: str, got: Any, expected: Any) -> bool:
    got, expected = normalise(got), normalise(expected)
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
