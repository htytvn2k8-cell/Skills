---
name: git-workflow
description: Daily git discipline — staging intent, atomic commits, message shape, branch strategy, conflict resolution, safe revert, and history repair. Use before any commit, branch, rebase, merge, or "undo my last change". Compose with code-review and verification-before-completion.
---

# Git Workflow

The commit is the unit of trust. Everything here serves one rule: a reader who was not in your head must be able to tell what changed and why from `git log` alone.

## Before staging: inspect, never assume

```bash
git status --short --branch
git diff                 # unstaged
git diff --staged        # already staged
git log --oneline -10    # where you actually are
```

Read the diff you are about to commit. A `git add -A` you did not read is a commit you cannot describe — and an accidental `.env`, build artifact, or unrelated refactor rides along.

Check for the classic leaks before every `git add`:

```bash
git status --short | grep -Ei '\.env|\.pem|\.key|id_rsa|secret|credential|token'
git diff --staged --stat
```

## Staging intent

Stage by intent, not by file convenience.

```bash
git add -p                 # hunk-by-hunk, the default for anything non-trivial
git add -N file            # intent-to-add, so a new file shows in git diff
git restore --staged file  # unstage without losing the work
```

One commit = one reason to exist. If the message needs "and", it is two commits. If a file contains two unrelated changes, `git add -p` splits it.

## Message shape

```
<scope>: <imperative summary, ≤ 72 chars>

<why this change exists — the failure it fixes, the constraint it satisfies>

<what a reviewer would otherwise have to infer: trade-off, migration note, follow-up>
```

- Subject: imperative, present tense, no trailing period (`fix: handle empty response in parser`, not `fixed bug`).
- Scope prefixes worth keeping: `feat`, `fix`, `refactor`, `perf`, `test`, `docs`, `build`, `chore`. Pick one scheme per repo and never mix.
- Body answers *why*. The diff already answers *what*.
- Reference the thing that motivated it (issue, trace, failing test) if one exists.
- No `WIP`, no `fixes`, no `asdf` in a commit that will be read by anyone including future you.

Multi-line: `git commit` (opens editor) or heredoc:

```bash
git commit -F - <<'MSG'
fix: reject negative length in frame decoder

A truncated packet yielded a negative remaining length, which the loop
treated as "keep reading" and spun until the socket died. Guard at the
boundary and fail closed.
MSG
```

## Branch strategy — pick one and stay

| Repo shape | Branch rule |
|---|---|
| Solo / single-track | commit to `main`, keep `main` always buildable |
| Team, PR-based | short-lived `feat/*` off `main`, squash on merge, delete after |
| Release trains | `main` + `release/*` cut per version, hotfixes branch from the release |

Non-negotiable in all three: never commit directly to a protected branch, never merge with a red build, and never rebase a branch someone else has pulled.

## Merging and rebasing

```bash
git fetch --prune
git rebase main          # local, unpushed branch → linear history
git merge --no-ff feat   # shared branch → preserves the merge point
git rebase --continue    # after resolving
git rebase --abort       # escape hatch, always available
```

Rule of thumb: **rebase what nobody else has, merge what they do.** Rebasing a pushed shared branch rewrites history other people built on — that is the one git operation that can destroy someone else's day.

Conflict resolution:

```bash
git diff --name-only --diff-filter=U   # what is actually conflicted
git checkout --ours path   # then re-apply the other side by hand, deliberately
git mergetool              # if configured
```

After resolving: build and test before `git rebase --continue`. A conflict resolved without compiling is a conflict resolved wrong.

## Undo, in increasing order of violence

```bash
git restore file              # discard working-tree change
git restore --staged file     # unstage
git commit --amend            # fix the last commit — only if not pushed
git reset --soft HEAD~1       # undo commit, keep changes staged
git reset --mixed HEAD~1      # undo commit, keep changes unstaged
git revert <sha>              # the only safe undo for anything pushed
git stash push -m "why"       # park work
git stash list / pop / drop
```

Never `git reset --hard` or `git push --force` on a shared branch. Force-push your own feature branch only with `--force-with-lease`, which refuses if someone else pushed in the meantime.

Recovering what looks lost:

```bash
git reflog                 # every HEAD move, the first place to look
git fsck --lost-found      # dangling commits
```

## Verifying before you say "committed"

```bash
git log --oneline -3
git show --stat HEAD
git status                 # must be clean, or you know exactly what is left
```

If a hook, CI, or build step runs on commit, confirm it passed — a commit that breaks the build is worse than no commit.

## Compose with

- `code-review` — review the diff before committing, not after.
- `verification-before-completion` — the "it works" claim needs a run behind it.
- `fix-error` — when the build you just committed against fails.

## Never

- `git add -A` without reading `git status`.
- Commit secrets, build output, editor state, or `node_modules`.
- Amend or force-push anything already pushed to a shared branch.
- Write a message that only restates the filenames.
- Leave a stash unnamed for more than a day — it becomes archaeology.