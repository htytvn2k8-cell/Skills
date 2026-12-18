---
name: game-cheating-detection-agent
description: Full game anti-cheat / exploit-detection agent project (Python engine + router + specialised sub-agents + JSON schemas + knowledge brain + tests). Use for building or running detection tooling — aimbot/wallhack/macro/memory-tamper telemetry analysis, evidence review, false-positive triage. For building cheats use cheat-development; for AC architecture use anti-cheat.
---
# SKILL.md - Skill Registry & Execution Contract

> **Skill:** `game-cheating-exploit-detection`
> **Version:** 1.2.0
> **Domain:** Game Anti-Cheat & Exploit Detection

This document is the canonical **skill registry** documentation. It explains how
skills are *registered, resolved, executed, and validated* in this project, the
input/output JSON schemas they expose, and how the flexible agent architecture
(router + specialised sub-agents + hooks + tools) wires together. It is the
machine-contract companion to the human-readable `skills/*.md` harness files.

---

## 1. Architecture at a glance

```
User query
   |
   v
Router (chain-of-thought) -- resolves --> SkillRegistry
   |                                           |
   |  emits lifecycle hooks --> HookManager     | execute(skill, inputs)
   v                                           v
Specialised sub-agents <--- wrap ---> deterministic engine stages
   |
   v
Quality gates (U1-U6 + G1-G4 + ADV) -> HarnessReport
```

* **SkillRegistry** (`src/gamecheat/skills/`) - declarative skill definitions
  with JSON schemas + handlers. Mirrors `skills/sub-*.md`.
* **Router** (`src/gamecheat/router.py`) - chain-of-thought planner that
  resolves which skills to run and in what order, with context passing.
* **Sub-agents** (`src/gamecheat/agents/`) - lifecycle-instrumented wrappers
  with token budgeting and hook emission.
* **Hooks** (`src/gamecheat/hooks.py`) - lifecycle event bus
  (`pre_run/post_run/on_error/on_gate_fail/on_degradation/...`).
* **Tools** (`src/gamecheat/tools/`) - rich, schema-validated, failure-isolated
  executable tools agents can invoke dynamically.
* **Engine** (`src/gamecheat/`) - the deterministic detectors, gates, advisor
  and harness that the skills/agents wrap.

---

## 2. Registration

Skills are registered into the module-level registry via
`gamecheat.skills.register_builtin_skills()` (idempotent). Custom skills can be
added with `register(SkillDef(...))` without touching core code.

```python
from gamecheat.skills import SkillDef, register, get_registry

register(SkillDef(
    name="custom-exploit-forensics",
    description="...",
    handler=my_handler,                       # callable(inputs: dict) -> Any
    inputs_schema={"type": "object", "required": ["case_id"], ...},
    outputs_schema={"type": "object", ...},
    tools=["telemetry_loader", "knowledge_brain_reader"],
    gate="core_analysis_gate",
    role="forensics analyst",
    keywords=("forensics", "exploit", "case"),
    step=6,
))
get_registry().names()  # -> [..., "custom-exploit-forensics"]
```

### Built-in skill catalog

| # | name | role | gate | tools | step |
|---|------|------|------|-------|------|
| 1 | `sub-gather-requirements` | intake specialist | requirements_gate | conversation | 1 |
| 2 | `sub-evidence-collector` | data librarian | evidence_gate | websearch, webfetch, read | 2 |
| 3 | `sub-core-analysis` | anti-cheat analyst | core_analysis_gate | telemetry_loader, detectors, knowledge_brain_reader | 3 |
| 4 | `sub-knowledge-updater` | research librarian | knowledge_gate | read, websearch, knowledge_brain_reader | 4 |
| 5 | `sub-advisor` | senior advisor | advisor_gate | reasoning, sub-knowledge-updater | 5 |

Each handler is a pure-Python adapter over a deterministic engine stage, so the
registry runs in CI without a network or an LLM.

---

## 3. Resolution

The router resolves skills by keyword/role overlap (`SkillDef.matches`), then
plans an ordered chain-of-thought. The default planner is deterministic; an
`llm_planner` callable can be injected to swap in a model-based planner.

```python
from gamecheat.router import Router

router = Router()                       # built-in skills registered
plan = router.plan("check player P1 for aimbot")
plan.skill_names()
# -> ['sub-gather-requirements','sub-evidence-collector','sub-core-analysis',
#     'sub-knowledge-updater','sub-advisor']
```

`Router.resolve_skills(query, limit)` returns the top-N matching skill names by
keyword overlap. `Router.execute(query, context)` runs the full plan, streaming
each step's output into the next step's inputs, and returns a `RouterOutcome`
with per-skill `SkillResult`s.

---

## 4. Execution

```python
from gamecheat.router import Router
from gamecheat.models import Telemetry, ShotSample

tele = Telemetry(player_id="P1", game_id="FPS", session_start_ms=0,
                 shots=[ShotSample(...), ...])
outcome = Router().execute("check player P1 for aimbot", context={"telemetry": tele})
print(outcome.ok)                       # True if every step succeeded
print(outcome.result_for("sub-advisor").outputs["conclusion"])  # declared verdict
```

Each skill's inputs are validated against `inputs_schema` before the handler
runs, and outputs are validated against `outputs_schema` afterwards. Failures
are isolated into `SkillResult(ok=False, error=...)` and never raise to the
caller - the router records the failure and continues with whatever context it
has (graceful degradation, mirrors engine levels 0-4).

---

## 5. Validation

* **Schema validation** - `SkillDef.validate_inputs` / `validate_outputs` use
  the built-in lightweight validator (`gamecheat.skills.validate_against_schema`).
  It supports `type`, `required`, `properties`, `items`, `enum`. Dataclass
  instances are accepted as JSON `object` values so typed engine objects
  (`Telemetry`, `DetectionResult`, ...) flow through without flattening.
* **Markdown parity** - `SkillRegistry.validate_against_markdown(skills_dir)`
  checks every `skills/sub-*.md` has a registered skill of matching name.
* **Quality gates** - the harness runs `run_gates(report)` (U1-U6 + G1-G4 +
  ADV) after the final step; the `gate_runner` tool exposes this to agents.

---

## 6. Input/Output JSON schemas (declarative contract)

The full-fidelity JSON-Schema contracts live in `assets/schemas/`:

| Schema file | Covers |
|-------------|--------|
| `telemetry.schema.json` | telemetry input files |
| `report.schema.json` | `HarnessReport` output (Requirements, EvidenceBundle, DetectionResult, KnowledgeResult, Verdict, GateResult) |
| `tools.schema.json` | built-in tool parameter + result schemas |

The in-code declarative schemas used by the registry (excerpt):

### sub-gather-requirements
```json
inputs:  { "type":"object", "required":["request_text"],
           "properties":{ "request_text":{"type":"string"},
                          "hints":{"type":"object"},
                          "language":{"type":"string","enum":["en","vi"]} } }
outputs: { "type":"object", "required":["object_of_analysis","language"],
           "properties":{ "object_of_analysis":{"type":"string"},
                         "scope":{"type":"string"},
                         "timeframe":{"type":"string"},
                         "language":{"type":"string"},
                         "analysis_type":{"type":"string"} } }
```

### sub-evidence-collector
```json
inputs:  { "type":"object", "required":["telemetry"],
           "properties":{ "telemetry":{"type":"object"},
                         "knowledge_available":{"type":"boolean"} } }
outputs: { "type":"object", "required":["current_data","authoritative_docs"],
           "properties":{ "current_data":{"type":"array"},
                         "authoritative_docs":{"type":"array"},
                         "degradation_level":{"type":"integer"} } }
```

### sub-core-analysis
```json
inputs:  { "type":"object", "required":["telemetry"],
           "properties":{ "telemetry":{"type":"object"},
                         "scope":{"type":"array","items":{"type":"string"}} } }
outputs: { "type":"object", "required":["player_id","categories_detected","overall_confidence"],
           "properties":{ "player_id":{"type":"string"},
                         "categories_detected":{"type":"array","items":{"type":"string"}},
                         "overall_confidence":{"type":"number"},
                         "evidence_chain":{"type":"array","items":{"type":"string"}} } }
```

### sub-knowledge-updater
```json
inputs:  { "type":"object", "properties":{ "keywords":{"type":"array","items":{"type":"string"}} } }
outputs: { "type":"object", "required":["coverage"],
           "properties":{ "citations":{"type":"array"},
                         "gaps":{"type":"array","items":{"type":"string"}},
                         "coverage":{"type":"string","enum":["Strong","Moderate","Weak"]} } }
```

### sub-advisor
```json
inputs:  { "type":"object", "properties":{ "detection":{"type":"object"},
                                           "knowledge":{"type":"object"},
                                           "evidence":{"type":"object"} } }
outputs: { "type":"object", "required":["conclusion","disclosure"],
           "properties":{ "conclusion":{"type":"string","enum":[
                            "Confirmed Cheat/Exploit","Suspicious (needs review)",
                            "No Evidence","Inconclusive"]},
                         "disclosure":{"type":"string"},
                         "scenarios":{"type":"object"},
                         "limitations":{"type":"array","items":{"type":"string"}} } }
```

---

## 7. Hooks (lifecycle events)

`HookManager` emits named events; hooks are isolated (one failing hook never
breaks the harness). Canonical events:

| Event | Emitted by | Payload |
|------|-----------|---------|
| `harness.pre_run` / `harness.post_run` | Harness | run metadata |
| `harness.on_step` | Harness | step name + result |
| `harness.on_gate_fail` | Harness | gate_id + message |
| `harness.on_degradation` | Harness | level + reason |
| `router.plan` / `router.complete` | Router | plan + outcome |
| `router.pre_step` / `router.post_step` | Router | skill + duration |
| `router.on_error` | Router | skill + error |
| `agent.pre_run` / `agent.post_run` / `agent.on_error` | Agents | agent + tokens |

```python
from gamecheat.hooks import HookManager
from gamecheat.router import Router

hooks = HookManager()
hooks.on("router.post_step", lambda ev, p: print(ev, p["skill"], p["duration_ms"]))
Router(hooks=hooks).execute("check player P1 for aimbot", context={"telemetry": tele})
```

---

## 8. Tools (schema-validated, dynamic invocation)

`ToolRegistry` exposes tools that agents invoke dynamically. Each tool has a
`parameters_schema`, a `result_schema`, and an isolated handler; failures are
returned as `ToolResult(ok=False)` rather than raised.

| Tool | Purpose | dangerous |
|------|---------|-----------|
| `telemetry_loader` | load + validate a telemetry JSON file | no |
| `knowledge_brain_reader` | query SECOND-KNOWLEDGE-BRAIN.md | no |
| `gate_runner` | run U1-U6 + G1-G4 + ADV over a report | no |
| `report_writer` | write a JSON report to a path | yes |

```python
from gamecheat.tools import register_builtin_tools
reg = register_builtin_tools()
res = reg.invoke("telemetry_loader", {"path": "tests/fixtures/aimbot.json"})
print(res.ok, res.result["player_id"])
```

---

## 9. Configuration & feature flags

Runtime config (`config/`) merges `config/settings.yaml` defaults with
environment overrides and exposes typed `Settings` (logging, LLM, feature flags).
Domain detection thresholds remain in `src/gamecheat/config.py`.

| Env var | Effect |
|--------|--------|
| `GAMECHEAT_LOG_LEVEL` | logging level |
| `GAMECHEAT_FF_ENABLE_LLM` | toggle LLM provider |
| `GAMECHEAT_LLM_PROVIDER` | local \| openai \| anthropic \| http |
| `GAMECHEAT_LLM_API_KEY` / `GAMECHEAT_LLM_BASE_URL` | provider creds |
| `GAMECHEAT_FF_ENABLE_ROUTER/HOOKS/TOOLS/AGENT_TEAM/...` | feature toggles |

---

## 10. Error handling & graceful degradation

* Every skill/tool/agent run is isolated; failures become structured
  `SkillResult`/`ToolResult`/`AgentResult` with an `error` string, never raised.
* The router continues after a step failure, carrying partial context and
  recording the error in `RouterOutcome.errors`.
* The LLM client (`gamecheat.llm.LLMClient`) retries with exponential backoff
  per provider and always falls back to the deterministic `LocalProvider` so the
  harness never hard-fails when an LLM is unavailable (degradation levels 0-4,
  explicit LIMITATION banners, never silent).

---

## 11. Mapping: markdown <-> registry <-> engine

| Markdown skill | Registry skill | Engine stage | Agent |
|----------------|----------------|--------------|-------|
| `skills/main.md` | (harness entry) | `Harness` | (router) |
| `skills/sub-gather-requirements.md` | `sub-gather-requirements` | `RequirementsGatherer` | `RequirementsGathererAgent` |
| `skills/sub-evidence-collector.md` | `sub-evidence-collector` | `EvidenceCollector` | `EvidenceCollectorAgent` |
| `skills/sub-core-analysis.md` | `sub-core-analysis` | `CoreAnalysis` + `detectors` | `CoreAnalysisAgent` |
| `skills/sub-knowledge-updater.md` | `sub-knowledge-updater` | `KnowledgeBrain` | `KnowledgeUpdaterAgent` |
| `skills/sub-advisor.md` | `sub-advisor` | `Advisor` | `AdvisorAgent` |

Keeping all three columns in sync is enforced by
`SkillRegistry.validate_against_markdown` and the project validators.