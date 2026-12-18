---
name: repo-map
description: Build and consult a working map of a codebase before changing it — entry points, build commands, module boundaries, data flow, and gotchas. Use at the start of any task in an unfamiliar or large project.
license: MIT
compatibility: opencode
metadata:
  workflow: orientation
  platform: any
---

## What I do

Produce a short, accurate map of the project so later edits land in the right place.

## Procedure

1. **Inventory.** List top-level dirs and build files. Read `CMakeLists.txt` / `package.json` / `Cargo.toml` / `*.sln` / `Makefile` — they define the real module boundaries.
2. **Find entry points.** `main(`, `WinMain(`, `wWinMain(`, `app/page.tsx`, `cmd/*`, exported library symbols. Note the order things are initialized.
3. **Extract the build and run commands verbatim.** Do not invent them; copy from the build file or CI config. Include the exact generator/toolchain on this machine (Windows: MSVC via Visual Studio generator, PowerShell syntax).
4. **Map modules.** For each source unit: responsibility, public surface (headers), who calls it. Keep it to one line each.
5. **Trace the main path.** Follow one representative operation end-to-end (input → transform → output). This is what makes a map useful instead of decorative.
6. **Record gotchas.** Global mutable state, threading assumptions, hardcoded paths, privileged APIs, platform-specific code, dead code that looks alive.

## Output format

```
## Build / run
## Layout
## Main path
## Gotchas
```

Keep under ~40 lines. Prose, not tables, unless the project is large.

## Rules

- Read before asserting. Every claim in the map must be traceable to a file you opened.
- Mark unknowns explicitly as unknown; a wrong map is worse than a partial one.
- Cache the map in the reply, not in a file, unless the user asks for a persisted doc.
- When the repo is small (under ~10 files), skip the ceremony and just state the layout in three lines.

## When to use me

First task in a new directory, "where do I add X", "how does this project work", onboarding a subagent into an unfamiliar tree.

Not for: single-file scripts where the whole thing fits on one screen.
