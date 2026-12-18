---
name: code-review
description: Review a diff, commit, file, or module for correctness, safety, resource handling, concurrency, and API misuse. Use when the user says "review this", "check my code", "посмотри код", or before committing a non-trivial change.
license: MIT
compatibility: opencode
metadata:
  workflow: review
  platform: any
---

## What I do

Review code the way a senior engineer reviews a pull request: findings first, ordered by severity, each with a concrete failure scenario. No style nitpicks unless they hide a bug.

## Procedure

1. **Establish scope.** Get the diff (`git diff`, `git diff --staged`, or the named files). If there is no diff, ask which files matter. Review the change, and read the surrounding code needed to judge it.
2. **Understand intent.** State in one line what the change is supposed to do. If you cannot, that is finding #1.
3. **Check in this order** — earlier categories are more expensive to fix later:

   - **Correctness:** off-by-one, wrong comparison, inverted condition, integer width/sign, truncation, `size_t` underflow, uninitialized members, missing `return`, undefined behavior.
   - **Error handling:** ignored return values (`ReadProcessMemory`, `CreateFile`, `fopen`), swallowed exceptions, partial-failure states, cleanup on the error path.
   - **Resource lifetime:** leaks (handle, `HANDLE`/`VirtualAlloc`/`CreateToolhelp32Snapshot`, `new` without owner), double free, use-after-free, missing `CloseHandle`, RAII gaps.
   - **Concurrency:** shared state without synchronization, TOCTOU, torn reads, callback invoked from the wrong thread, `std::atomic` with non-atomic payload, deadlock ordering.
   - **Memory/UB:** out-of-bounds indexing, `memcpy` size vs destination, dangling `string_view`/reference, `reinterpret_cast` of the wrong layout, strict-aliasing.
   - **API/contract:** misuse of a Win32 or library call (wrong flag, wrong struct size, missing `cbSize`), signature mismatch, violated precondition, silent type coercion.
   - **Security:** untrusted input reaching a buffer or a path, format strings, injection, predictable temp files, secrets in source or logs.
   - **Clarity:** misleading names, dead branches, duplicated logic that will drift.

4. **Verify each finding.** Before writing it, construct the concrete input or interleaving that triggers it. If you cannot, downgrade it to a question, not a finding.

## Output format

```
[Blocker] file:line — one-line problem
  Why: the mechanism and the input that triggers it.
  Fix: the specific change.

[Minor] ...
```

Then: one paragraph on what the change does well, if anything is worth saying. Then the shortest path to mergeable.

## Rules

- Severity is about consequence, not taste. Style goes last and gets at most two lines.
- Do not rewrite the code unless asked. Findings + minimal patch suggestions.
- If the code is fine, say it is fine and stop. Do not manufacture findings to look thorough.
- Never claim a bug you did not reason through to a trigger condition.

## When to use me

"review", "проверь", "что тут не так", pre-commit check, reading an unfamiliar module for risk.

Not for: repairing a known failure (`fix-error`), or restructuring (`safe-refactor`).
