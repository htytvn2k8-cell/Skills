# references/ - Domain knowledge & RAG grounding for the agent harness

This directory holds the static domain knowledge, prompt base-templates, and
raw context used to ground the Claude Code skill (and the executable agent
harness) in **Game Anti-Cheat & Exploit Detection**. It is the *RAG/grounding*
layer: not the executable detectors (those live in `src/gamecheat/`) and not the
living knowledge base (that is `SECOND-KNOWLEDGE-BRAIN.md`).

## Contents

| Path | Purpose |
|------|---------|
| `domain_glossary.md` | Canonical terminology + definitions used by every agent prompt. |
| `detection_methods.md` | Authoritative detection methods with formulas, thresholds, and false-positive notes. |
| `rag_context.md` | Compressed, retrieval-ready context block injected into agent prompts. |
| `prompt_templates/` | Base prompt templates for each sub-agent (requirements, evidence, analysis, knowledge, advisor, report). |

## How it is used

1. **Markdown skill harness** (`skills/*.md`) references these as the
   authoritative grounding; the agent reads the relevant `references/` entry
   before reasoning.
2. **Executable agent harness** (`src/gamecheat/agents/`) can load these as
   static context via `gamecheat.tools.knowledge_brain_reader`-style loaders.
3. **RAG pipeline**: `rag_context.md` is the default system-preamble fragment;
   `prompt_templates/` provide the structured skeletons that the LLM provider
   fills with engine outputs when `enable_llm` is on.

## Maintenance

- Update `domain_glossary.md` and `detection_methods.md` when the taxonomy or
  calibration changes; keep them in sync with `src/gamecheat/config.py`.
- The living academic knowledge base is **not** here - it is
  `SECOND-KNOWLEDGE-BRAIN.md`, updated by `tools/knowledge_updater.py` and
  `scripts/seed_knowledge.py`.