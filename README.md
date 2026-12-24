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
| `tools/convert.py` | Builds `problems/` from the NeetCode 150 pytest suite |
| `tools/build_250.py` | Builds the test files for the NeetCode 250 problems outside the 150 |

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

## Where the test cases come from

All 250 NeetCode 250 problems have a test file (the NeetCode 150 and the Blind 75 are
inside it). For the NeetCode 150, the cases come from a pytest suite of
the NeetCode 150 (leetcode-py's cases plus neetcode.io's worked examples), converted by
`tools/convert.py`:

```
python tools/convert.py <suite>/tests --seed <RepCount>/seed/problems.json
```

It reads the suite's literal values with `ast`; it never imports or runs it. How each
problem maps onto RepTest (argument kinds, compare mode, design classes, round trips)
is a table at the top of the script. Cases already in a test file that the suite lacks
are kept, so it is safe to rerun. The suite's own prelude is not used: submissions run
with NeetCode's base setup (`harness/base_setup.py`).

The other 100 NeetCode 250 problems are built by `tools/build_250.py`: NeetCode's own
examples for each problem (`tools/neetcode250_examples.json`), hand-picked edge cases and
random inputs from a fixed seed. Expected values come from the reference solution in
`tests/reference/`; each file was also checked against NeetCode's published solution.

```
python tools/build_250.py [slug ...]
```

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
   - `compare`: `exact` (default), `unordered`, `unordered_nested`, `float`, `in_place`, or a
     checker for problems with more than one right answer: `course_order`, `alien_order`,
     `palindrome` (`harness/compare.py`).
   - `args` / `returns`: `null` for plain values, or a kind (`harness/structures.py`): `tree`,
     `linked_list`, `linked_list_cycle` (`[values, pos]`), `linked_lists`, `random_list`
     (`[[val, random_index], ...]`), `graph` (adjacency list), `intervals`, `node_in_tree`
     (argument only: a value in the first argument's tree), `node_val` (return only),
     `quad_tree` (return only) and `mountain_array` (argument only).
   - `api: "guess"` gives the submission NeetCode's `guess(num)`, answering for each case's
     `"pick"` (Guess Number Higher or Lower).
   - `fresh_copy: true`: the return must share no node with the first argument (Clone Graph,
     Copy List with Random Pointer).
   - `mode: "design"` for classes (LRU Cache): `function_name` is the class, each `input` is
     `[operations, arguments]` as on LeetCode, `expected` has one value per operation (`null`
     is not compared).
   - `mode: "roundtrip"` with `methods: [encoder, decoder]` (and `class_name` if it isn't
     `Solution`): the encoder must return a string, decoding it must give back `expected`.
2. Add a correct solution, written as on NeetCode (no imports needed), to
   `tests/reference/<neetcode-slug>.py`.
3. `python -m pytest`. Every test file must pass with its reference solution.

## Use it from a sync repo

Add this file to the sync repo as `.github/workflows/repcount.yml`:

```yaml
name: RepCount tests

on:
  push:
    branches: [main]

jobs:
  test:
    uses: uzeyr77/RepTest/.github/workflows/test.yml@main
    permissions:
      contents: read
      id-token: write
    with:
      results_url: ""   # RepCount's results endpoint; empty runs the tests without reporting
```

Each push then runs `harness/workflow.py`. It tests every submission the push added,
one commit at a time, and writes a summary table on the run. With `results_url` set,
it POSTs `{"commit_sha", "passed", "reason"}` for each passed or failed submission,
with a GitHub OIDC token (audience `repcount`) that proves which repo it came from.
The run shows ✗ only when something was our fault, not when a submission failed.

If the sync repo is ever recreated with NeetCode's "start fresh" option, add the file again.
