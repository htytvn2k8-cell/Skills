# prompt_templates/ - Base prompt templates for the sub-agents

These are the **structured skeletons** the agent harness fills with engine
outputs. Each template has placeholder slots (`{{...}}`) that the runtime
substitutes with the typed stage outputs. Templates are intentionally
deterministic and section-stable so quality gate U5 (mandatory sections) is
satisfiable regardless of which provider (local fallback or external LLM)
renders the final report.

## Slot convention

Slots are written `{{slot_name}}`. A slot may be:
- a scalar (`{{verdict}}`),
- a JSON fragment (`{{evidence_bundle}}`), or
- a repeated block (`{{#findings}}...{{/findings}}`).

The local fallback provider renders slots by simple `str.format`-style
substitution with the engine's JSON output; external providers receive the
filled template as the prompt body.

## Files

| File | Used by |
|------|---------|
| `requirements.md` | `RequirementsGathererAgent` |
| `evidence.md` | `EvidenceCollectorAgent` |
| `core_analysis.md` | `CoreAnalysisAgent` |
| `knowledge.md` | `KnowledgeUpdaterAgent` |
| `advisor.md` | `AdvisorAgent` |
| `report.md` | final report assembly |

## Usage in code

```python
from pathlib import Path
from string import Template

tpl = Template(Path("references/prompt_templates/advisor.md").read_text(encoding="utf-8"))
text = tpl.safe_substitute(verdict="Suspicious (needs review)", ...)
```