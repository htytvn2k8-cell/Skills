---
name: fix-error
description: Diagnose and fix a concrete failure — build error, compiler diagnostic, crash, stack trace, failing test, or "X does not work". Use when the user reports something broken and wants it repaired, not reviewed or refactored.
license: MIT
compatibility: opencode
metadata:
  workflow: debug
  platform: any
---

## What I do

Take a specific failure from symptom to verified fix, without collateral damage.

1. **Reproduce.** Get the exact failing command and its full output. On this machine that usually means a CMake configure/build (`cmake -S . -B build -G "Visual Studio 17 2022" -A x64` then `cmake --build build --config Debug`) or a test run. Never guess at the error text — read it.
2. **Read the diagnostic literally.** MSVC and GCC errors state file, line, and often the real cause one line above the one you think. `C2065 undeclared identifier`, `LNK2019 unresolved external`, `C1083 cannot open include` each have a short, mechanical cause chain.
3. **Locate the root cause.** Trace the value or symbol back to where it was produced. Check: missing `#include`, wrong namespace/qualifier, signature mismatch between declaration and definition, missing `.cpp` in `CMakeLists.txt`, missing link library, `UNICODE`/`UNICODE_STRING` mismatch, calling convention mismatch, stale build cache.
4. **Fix minimally.** Change the smallest set of lines that removes the cause. Do not reformat, rename, or restructure in the same edit.
5. **Verify.** Rebuild and re-run the exact failing command. Paste the real result. A fix that was not re-tested is not a fix.

## Hard rules

- No speculative edits. If you cannot explain the mechanism causing the failure, say so and gather more evidence instead of trying patches.
- Never suppress a diagnostic (`#pragma warning(disable)`, `-w`, `catch (...) {}`) to make output quiet unless that suppression is the correct fix and you state why.
- Never delete or rewrite code you did not first read and understand.
- If the fix requires touching more than one module, stop and report the plan before editing.
- After two failed attempts on the same hypothesis, switch to instrumentation: log the actual value, dump the actual type, print the actual path.

## When to use me

Trigger on: build fails, compiler/linker errors, runtime crash, access violation, unhandled exception, failing test, "перестало работать", "не компилится", "падает".

Not for: general code review, performance work, or "make this nicer". Use `code-review`, `perf-profile`, or `safe-refactor` for those.

## Reporting

Close with: cause in one sentence, the files/lines changed, and the command you ran to confirm it now passes.
