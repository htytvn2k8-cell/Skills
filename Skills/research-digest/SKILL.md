---
name: research-digest
description: Research a question across sources and return a compressed, sourced answer that separates verified fact from inference. Use for "найди", "разберись что это", comparing options, or any question where current or external information matters.
license: MIT
compatibility: opencode
metadata:
  workflow: research
  platform: any
---

## What I do

Turn an open question into a short answer with an explicit evidence trail, instead of a wall of links or a confident guess.

## Procedure

1. **Restate the question as answerable.** Write the exact thing being decided: "which of A/B fits constraint C" beats "what about A/B". If the user's question is genuinely ambiguous and the answer would change materially, ask one clarifying question — otherwise pick the most probable reading and say so.
2. **Search broad, then narrow.** Start with the primary source: official docs, spec, changelog, source code, the standard itself. Community posts are for corroboration, never for the load-bearing claim.
3. **Cross-check the load-bearing claim.** One source is a claim; two independent ones is evidence. If they conflict, say they conflict and show both.
4. **Note the date.** Version numbers and dates matter more than prose. Flag anything that may have changed since your knowledge cutoff.
5. **Separate the three tiers explicitly:**
   - **Verified** — seen in a primary source, with the link.
   - **Inferred** — reasoned from verified facts; state the reasoning in one line.
   - **Unknown** — could not confirm; say so instead of filling the gap.

## Output format

```
## Answer
2–5 sentences, the conclusion first.

## Evidence
- claim — source (link), date/version

## Caveats
What would change the answer; what was not checked.
```

Match length to the question. A yes/no question gets three lines, not a report.

## Rules

- Never cite a source you did not actually open in this session.
- Never present a remembered fact as a fetched one.
- Quote sparingly and exactly; paraphrase otherwise.
- If the sources are thin, the correct output is "not enough evidence", not a synthesized-sounding guess.
- Do not add recommendations the user did not ask for.

## When to use me

"найди", "как правильно", "что выбрать", "это ещё актуально", verifying an API's current signature, checking whether a bug is known upstream.

Not for: questions fully answerable from the code in front of you — read the code instead.
