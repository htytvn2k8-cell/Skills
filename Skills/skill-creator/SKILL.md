---
name: skill-creator
description: Author, audit, or fix an OpenCode SKILL.md — naming, frontmatter, description engineering, body structure, and placement. Use when the user wants to create a new skill, improve one that is not triggering, or review a skills directory.
license: MIT
compatibility: opencode
metadata:
  workflow: authoring
  platform: any
---

## What I do

Build skills that actually get loaded and actually change behavior. Most skills fail for one of two reasons: the description does not describe a trigger, or the body is a generic essay instead of a procedure.

## Placement

| Scope | Path |
|---|---|
| Global, all projects | `~/.config/opencode/skills/<name>/SKILL.md` |
| Project only | `<repo>/.opencode/skills/<name>/SKILL.md` |
| Claude/agent-compatible | `~/.claude/skills/` or `.agents/skills/` |

One folder per skill, file name exactly `SKILL.md`, folder name must equal `name`.

## Frontmatter rules

```yaml
---
name: lowercase-hyphenated        # ^[a-z0-9]+(-[a-z0-9]+)*$, 1–64 chars, no leading/trailing/double hyphen
description: <1–1024 chars>       # the only thing the model sees before loading
license: MIT                      # optional
compatibility: opencode           # optional
metadata:                         # optional, string-to-string map
  workflow: debug
---
```

`name` and `description` are required. Unknown fields are ignored. A mismatch between folder and `name` means the skill silently never loads — this is the most common failure.

## Description engineering

The description is the entire routing decision. Write it as: **what it does** + **concrete triggers**.

- Good: `Diagnose and fix a build error, crash, or failing test. Use when the user reports something broken — "не компилится", stack trace, access violation.`
- Bad: `A comprehensive skill that helps you write better, more reliable code.`
- Include the user's actual words, including Russian phrasing if that is how they ask.
- Name the boundary when a sibling skill is close: "Not for review — use code-review."
- Under 300 chars is usually enough; the 1024 limit is a ceiling, not a target.

## Body structure

```
## What I do        — one paragraph, the outcome
## Procedure        — numbered steps, imperative, ordered by when they run
## Rules            — hard constraints and prohibitions
## Output format    — literal template when the shape matters
## When to use me   — triggers, and what to use instead
```

- One skill = one workflow. If the body needs "and also", split it.
- Aim for 40–150 lines. Beyond that, move detail into `references/<topic>.md` and point at it: `Read references/win32-errors.md when the failure is a Win32 API.`
- Prefer prohibitions over platitudes: "Never cite a source you did not open" beats "be accurate".
- Include the environment's real commands, not generic ones — this machine is Windows/PowerShell with MSVC + CMake.
- No marketing, no "remember to be helpful", no restating the system prompt.

## Workflow for creating one

1. **Name the repeated failure.** What does the agent currently do wrong or waste turns on? If you cannot name it, the skill is not needed yet.
2. **Collect the real triggers.** The phrases the user will type.
3. **Draft the procedure from what actually worked** last time — the concrete commands and checks, not an idealized process.
4. **Write the description last**, once the body is fixed.
5. **Test it:** create the file, confirm it appears in `<available_skills>`, then invoke it with a realistic prompt and check that the output shape matches the spec. A skill that loads but is not followed needs harder rules, not more prose.
6. **Audit after two weeks.** Delete skills never triggered. Dead skills cost context in every session.

## Auditing an existing skill

Check, in order: folder/`name` match → frontmatter parses → description has triggers → body is procedural not descriptive → no duplicated system-prompt content → no stale commands → length under budget.

## When to use me

"сделай скилл", "напиши skill", "почему скилл не подхватывается", converting a repeated instruction into a skill, reviewing `~/.config/opencode/skills`.
