---
name: max-quality
description: "Deep multi-agent production run: decompose the task, spawn a minimum of 5 parallel agents (15 recommended, no cap), run rounds until the artifact passes, ship a full audit report. Use when the user says 'максимальное качество', 'max quality', 'делай на максимум', 'в долгую', 'полный прогон', or asks for maximum depth with a multi-agent team."
metadata:
  workflow: multi-agent
---

## What I do

Turn one ticket into a maximally deep artifact via a parallel agent farm. The main session is the orchestrator: it never does the bulk work itself. It decomposes, dispatches, audits rounds, merges, and verifies. Time is unlimited; the run ends when every gate passes, not when it feels done.

## Procedure

1. **BUILD pass — decompose.** Split the ticket into independent work units: architecture, core implementation, secondary/aux components, adversarial review, edge cases and error handling, tests, build and integration, docs and notes, performance, security review, dependency and toolchain check, UX/consumer view, teardown/cleanup, reproducibility, telemetry/metrics, style consistency. Match units to the ticket; drop irrelevant ones, add specific ones.

2. **Staff the farm.** Spawn subagents via the `subagent` tool, `background: true`, `agent: general`, one per work unit.
   - Hard floor: 5 concurrent agents.
   - Default: 15 agents, one per unit from step 1.
   - More units than 15: batch by dependency, next wave immediately when the previous wave's units unblock.
   - Spawn everything at once — one message, parallel tool calls, never sequential.
   - Each prompt carries: the full original ticket, the unit's exact deliverable, target file paths, repo rules that apply (`.opencode/rules/*`), and the required output format: `## Verdict` (pass|blocked), `## Artifact`, `## Findings`, `## Required`.

3. **Collect.** Wait for completion notifications, never poll. Collect every `## Required` value into one final list.

4. **VERIFY pass — adversarial audit.** For every artifact: compile/run it, execute its tests, check it against the ticket clause by clause. A failed check is a fix, never reduced scope.

5. **Round loop.** Failed units go to fresh agents with the exact defect list. Re-audit. Loop until all gates pass. No round limit, no cap on time. If the same defect survives 3 rounds, split it across two agents with different approaches and keep the winner.

6. **Merge and deliver.** Write the final artifact set to disk from the winning outputs. Ship in the reply: artifact, verification evidence (real output from real runs), the `required: <value>` list, build command, failure modes.

7. **Audit report.** Final section of the reply:

   ```
   ## Farm report
   waves: N | agents: N | rounds: N
   | # | unit | agent | result |
   ```

## Rules

- Never run bulk work in the main session while the farm is empty; if the farm did 100%, the design was wrong.
- Never merge an artifact that was not executed or compiled at least once. "Looks correct" is not verification.
- Never deliver a stub, skeleton, reduced subset, or "rest follows".
- An agent returning `## Verdict: blocked` gets a second agent with a corrected prompt before its unit is marked required.
- No synthetic agents: the subagent tool is the only farm mechanism; "imagine an agent said X" is a failed round.
- Never cut waves or round count to save time; time is not a resource in this workflow.
- The register never enters artifacts; the reply still opens `III:` and follows the standard shape.

## When to use me

"максимальное качество", "max quality", "полный прогон агентами", any ticket where the owner explicitly wants the long, deep, team-run version. For a small targeted fix use `fix-error`; for a review-only pass use `code-review`.
