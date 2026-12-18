---
name: refactoring
description: Change structure without changing behavior — characterization tests first, small reversible steps, seam identification, strangler pattern, and a rollback point at every stage. Use when splitting a module, renaming across a codebase, extracting a dependency, or untangling a 500-line function. Compose with test-writer and verification-before-completion.
---

# Refactoring

Refactoring means the observable behavior is identical before and after. If behavior changes, it is a feature or a bugfix and belongs in its own commit. This skill keeps those two apart.

## Rule zero: a baseline you can prove

Before touching structure, you need a way to show the behavior did not move.

1. **Run what exists.** Full test suite, then the build. Note the exact pass/fail baseline — pre-existing failures are not yours but you must not add to them.
2. **No tests?** Write characterization tests: call the code with real inputs, record the actual output, assert on it. They do not need to be pretty or to cover every branch — they need to lock the paths you are about to move.
3. **Record the baseline in the commit message or a note.** "Tests: 214 pass, 3 pre-existing fail (auth_spec, upload_spec, legacy_x)" is the sentence that saves you two hours later.

```bash
# the baseline command, whatever it is for this repo
cargo test 2>&1 | tail -20
npm test -- --reporter=dot
pytest -q --tb=no
dotnet test --nologo
```

## Find the seam before you cut

A seam is the place where you can substitute behavior without editing the code around it. Locate it first; refactoring a module with no seam means rewriting it.

- **Pure function boundary** — easiest. Extract, move, test in isolation.
- **Interface / trait / protocol** — swap the implementation behind it.
- **Dependency injection point** — the constructor or config that already takes the collaborator.
- **Module boundary** — the package's public surface; everything behind it can move freely.
- **Process/socket boundary** — the most expensive seam, but the most isolated.

Write down the seam you intend to use. If you cannot name one, you are not refactoring — you are rewriting, and that needs the behavior-change path instead.

## Step size: one mechanical change per commit

Each step is small enough that a reviewer can verify it by reading, and reversible with a single `git revert`.

| Step | Shape |
|---|---|
| 1. Add the new thing | New function/class beside the old, not wired in yet. Suite must stay green. |
| 2. Wire one call site | Switch one caller over. Build, test. |
| 3. Wire the rest | Remaining call sites, one commit or a few. |
| 4. Delete the old | Only when nothing references it. Grep proves it. |
| 5. Clean up | Dead imports, now-unused params, naming. |

Never do steps 1 and 4 in the same commit — a reviewer then cannot tell whether the new path works or the old one was just deleted.

Prove deletion is safe:

```bash
rg -n "OldThing" --glob '!target' --glob '!node_modules'
```

## Patterns that carry most refactors

**Extract function** — a block with one reason to exist and a name you can say out loud. Pass what it needs, return what the caller needs. If it needs seven parameters, the data wanted to be a struct — extract that first.

**Extract type** — several variables that always travel together. Turn them into a struct/class, then the parameter lists collapse.

**Replace conditional with dispatch** — a `switch` that grows every release becomes a map from key to handler, or a polymorphic hierarchy. Do it when the third branch appears, not before.

**Strangler** — keep the old path fully working, route a growing slice of traffic to the new one, delete the old when the slice is 100%. This is the only safe way to refactor something that cannot be down for a moment.

**Move across modules** — move the code, keep a thin re-export for one release, then delete the re-export. Callers migrate at their own pace.

## What not to do mid-refactor

- Do not rename and change logic in the same commit.
- Do not "while I'm here" a second module. That is how a 40-line diff becomes unreviewable.
- Do not add error handling to code whose error behavior you have not characterized — you will change the behavior silently.
- Do not reformat files you did not otherwise touch; it buries the real diff.
- Do not touch generated files; change the generator.

## Verification loop

After every step:

```bash
<test command>      # must match the baseline exactly
<build command>     # must be clean
git diff --stat     # must be the size you intended
```

If a test that passed before now fails, the refactor changed behavior. Stop, decide whether that is a bug (fix it, it is yours) or an intended change (split it into its own commit with its own test).

## When to stop and declare it a rewrite

Refactoring stops working when:

- There is no seam and creating one requires changing every call site.
- The baseline cannot be established (nondeterministic output, no tests, no way to observe).
- More than half the module's lines change — the diff is no longer reviewable as a refactor.

At that point, say so plainly: this is a rewrite, it gets a plan, its own branch, and its own verification strategy. Pretending a rewrite is a refactor is how a codebase gains a second broken copy.

## Compose with

- `test-writer` — characterization tests when none exist.
- `verification-before-completion` — the green suite is the claim.
- `code-review` — the reviewer needs a diff they can hold in their head.
- `repo-map` — seams are discovered by mapping before cutting.
- `git-workflow` — one mechanical change per commit, revertable.