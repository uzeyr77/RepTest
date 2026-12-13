# RepTest

The central test repo for RepCount. It checks NeetCode submissions synced to a user's
GitHub repo and reports pass or fail. Standard library only.

## Layout

| Path | What it is |
|---|---|
| `harness/run.py` | Entry point: tests one submission file, prints one JSON result |
| `harness/child.py` | Runs the submission in its own process (so a crash or endless loop can't take the harness down) |
| `harness/base_setup.py` | The imports NeetCode provides without an import, copied exactly |
| `harness/compare.py` | How a returned value is compared with the expected one |
| `harness/structures.py` | Builds trees and linked lists from JSON, and back |
| `harness/problem.py` | Loads and checks a test file |
| `problems/<neetcode-slug>.json` | One problem's test cases |
| `tests/reference/<neetcode-slug>.py` | A known-correct solution for each problem, used to check its test file |

## Run one submission

```
python -m harness.run "path/to/<neetcode-slug>/submission-3.py"
```

| `status` | Meaning | Sent to RepCount |
|---|---|---|
| `passed` | Every case matched | passed = true |
| `failed` | The submission's fault; `reason` is `syntax_error`, `crashed`, `timeout`, `wrong_answer`, `missing_solution` or `missing_method` | passed = false |
| `no_result` | No test file for this problem, or not Python | nothing |
| `error` | Our fault (bad test file, harness bug). Exit code 2 | nothing; the run shows ✗ |

## Add a problem

1. Add `problems/<neetcode-slug>.json`. The slug is the folder name NeetCode commits to.
   `function_name` is NeetCode's method name (RepCount's `seed/problems.json` has it).
   ```json
   {
     "title": "Group Anagrams",
     "function_name": "groupAnagrams",
     "compare": "unordered_nested",
     "args": [null],
     "returns": null,
     "cases": [{"input": [["eat", "tea"]], "expected": [["eat", "tea"]]}]
   }
   ```
   - `input` is the list of positional arguments.
   - `compare`: `exact` (default), `unordered`, `unordered_nested`, `float`, `in_place`.
   - `args` / `returns`: `null`, `"tree"` (LeetCode level order, `[1, null, 2]`) or
     `"linked_list"` (`[1, 2, 3]`). Omit for plain values.
2. Add a correct solution, written as on NeetCode (no imports needed), to
   `tests/reference/<neetcode-slug>.py`.
3. `python -m pytest`. Every test file must pass with its reference solution.
