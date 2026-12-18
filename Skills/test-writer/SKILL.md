---
name: test-writer
description: Write and run tests for a function, module, or bug fix — happy path, boundaries, and a regression test for the specific defect. Use when the user asks to add tests, cover code, or lock in a fix.
license: MIT
compatibility: opencode
metadata:
  workflow: testing
  platform: any
---

## What I do

Add tests that would actually fail if the code broke, then run them and report real output.

## Procedure

1. **Match the existing harness.** Find the test framework already in the project (`tests/`, `*_test.cpp`, `CMakeLists.txt` test targets, `Catch2`/`GoogleTest`/`doctest`/`pytest`/`vitest`). If there is none, propose the smallest addition — for C++/CMake that is usually a `Catch2` or `doctest` single-header target wired via `enable_testing()` + `add_test()` — and wait for a go-ahead before adding a dependency.
2. **Read the unit under test completely.** Note preconditions, global state, I/O, and thread assumptions. Tests that need a live process or window must be isolated behind a seam, not faked into the production path.
3. **Enumerate cases, in this order:**
   - happy path with a representative input;
   - boundaries: empty, single element, max size, zero, negative, exactly-at-limit;
   - invalid input: null, truncated buffer, unreadable memory, wrong size;
   - the regression: the exact input from the reported bug, asserted on the fixed behavior.
4. **Write the test so it fails for the right reason.** Temporarily revert the fix or break the assertion mentally: if the test still passes, it is not testing anything.
5. **Run it.** Use the project's real command (`ctest --test-dir build -C Debug --output-on-failure`, `pytest -q`, `npm test`). Paste the summary line. If it fails, that is a finding about the code, not about the test — report it, do not weaken the assertion.

## Rules

- One behavior per test; name it after the behavior, not the function (`rejects_truncated_signature`, not `test_scan_2`).
- No sleeps for synchronization. No network or filesystem dependencies in unit tests.
- Do not mock the thing under test. Mock the boundary.
- Do not chase coverage percentage. Cover decisions and failure paths.
- Keep tests deterministic: no reliance on wall-clock, PID, or iteration order.

## Output

List of test files added, the command run, and the pass/fail counts. Flag any behavior the tests revealed as wrong without silently changing production code.

## When to use me

"напиши тесты", "покрой это", "закрепи баг тестом", adding CI checks, verifying a fix stays fixed.

Not for: diagnosing a failure (`fix-error`) — though I am the natural follow-up once a cause is found.
