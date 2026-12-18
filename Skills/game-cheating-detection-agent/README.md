# game-cheating-exploit-detection

**Cheating & Exploiting Detection & Alert in Games** - a production-grade
Claude Code skill **plus** an executable anti-cheat / exploit-detection engine.

[![Claude Skill](https://img.shields.io/badge/Claude-Skill-blue)](https://claude.ai/claude-code)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![CI](https://img.shields.io/badge/CI-passing-brightgreen)](.github/workflows/ci.yml)

A professional-grade harness for **Game Anti-Cheat & Exploit Detection**. It
gathers real-time authoritative data, applies recognised domain methods,
integrates academic research, and delivers evidence-backed, risk-disclosed
outputs - with a self-improving knowledge crawl pipeline and a fully
deterministic, testable Python detection engine.

## Features

- **Executable detection engine** (`src/gamecheat/`) - statistical + invariant-based
  detectors for aimbot, wallhack, macros, memory tamper and exploits, with
  confidence scoring, evidence chains and false-positive control.
- **Real-time data aggregation** from authoritative anti-cheat sources.
- **Systematic domain methods** - server-authoritative validation, behavioural
  / statistical anomaly detection, memory integrity, replay corroboration.
- **Academic research integration** with an auto-updating knowledge base.
- **Risk / limitation-disclosed outputs** with best/base/worst scenario coverage.
- **Self-improving knowledge pipeline** (weekly academic + daily news crawl).
- **Quality gates** - universal U1-U6 plus domain G1-G4, enforced by the harness.
- **Graceful degradation** - 5 levels with explicit LIMITATION banners, never silent.

## Project Layout

```
.
+- CLAUDE.md                          # skill identity + harness flow
+- PROJECT-detail.md                  # full technical spec
+- PROJECT-DEVELOPMENT-PHASE-TRACKING.md
+- SECOND-KNOWLEDGE-BRAIN.md          # living knowledge base
+- skills/                            # Claude Code skill (markdown harness)
|  +- main.md                         # 6-step harness + quality gates
|  +- sub-gather-requirements.md
|  +- sub-evidence-collector.md
|  +- sub-core-analysis.md
|  +- sub-knowledge-updater.md
|  +- sub-advisor.md
+- src/gamecheat/                      # executable detection engine
|  +- harness.py                      # 6-step orchestrator (deterministic path)
|  +- orchestrator.py                 # flexible agent architecture entry point
|  +- router.py                       # chain-of-thought skill router
|  +- hooks.py                        # lifecycle hook manager
|  +- context.py                      # token budgeting + rolling context window
|  +- llm.py                          # LLM client w/ retry + local fallback
|  +- logging_utils.py                # structured JSON logging
|  +- analysis.py                     # detector orchestration
|  +- detectors/                      # aim, wallhack, macro, memory, exploit
|  +- skills/                         # modular skill registry (JSON schemas)
|  +- agents/                         # specialised sub-agents (lifecycle)
|  +- tools/                          # rich tool registry (schema-validated)
|  +- quality_gates.py                # U1-U6 + G1-G4
|  +- advisor.py                      # verdict synthesis
|  +- knowledge.py                    # knowledge-brain reader
|  +- config.py / models.py / utils.py
+- config/                            # type-safe runtime settings (env + YAML + flags)
+- scripts/                           # automation: setup, seed, ingest, cron
+- references/                        # domain knowledge + RAG context + prompt templates
+- assets/                            # JSON schemas + Mermaid diagrams
+- SKILL.md                           # skill-registry documentation
+- tools/                             # crawl pipeline + validators
|  +- knowledge_updater.py
|  +- validate_project.py
|  +- run_test_scenarios.py
|  +- generate_fixtures.py
+- tests/                             # pytest suite + JSON fixtures
+- .github/workflows/ci.yml
```

## Installation

```bash
pip install -r requirements.txt
pip install -e .
```

Install the skill files to `~/.claude/skills/` or use via the project `CLAUDE.md`.

## Usage

### As a Claude Code skill
```
/game-cheating-exploit-detection [your query]
```

### As a standalone engine (CLI)
```bash
# Self-check: detectors import + knowledge brain parses
python -m gamecheat selfcheck

# Run a full analysis on a telemetry JSON file
python -m gamecheat detect --telemetry tests/fixtures/aimbot.json

# Write the JSON report to a file
python -m gamecheat detect --telemetry tests/fixtures/dupe.json --output report.json

# Flexible agent architecture (router + agents + hooks + budget)
python -m gamecheat orchestrate --telemetry tests/fixtures/aimbot.json --output report.json

# List registered skills and tools
python -m gamecheat list-skills
```

Telemetry JSON schema (see `tests/fixtures/*.json` for examples):
`player_id`, `game_id`, `session_start_ms`, and optional arrays
`shots`, `aim_events`, `inputs`, `memory_snapshots`, `inventory_snapshots`,
`positions`, `economy_events`, plus `level_bounds` and `economy_earn_cap_per_min`.

### Programmatic API
```python
from gamecheat.harness import Harness
from gamecheat.models import Telemetry, ShotSample

telemetry = Telemetry(player_id="P1", game_id="FPS", session_start_ms=0, shots=[...])
report = Harness().run(telemetry, request_text="check player P1 for aimbot")
print(report.verdict.conclusion)      # one of 4 declared categories
print(report.detection.findings)      # actionable findings with evidence
print(report.all_gates_passed())      # U1-U6 + G1-G4 + ADV
```

## Architecture

Harness flow: requirements -> evidence -> core analysis -> knowledge -> advisor
-> quality gate. See `PROJECT-detail.md` for the full architecture diagram and
`skills/main.md` for the 6-step execution protocol.

## Flexible Agent Architecture (v1.2)

Beyond the deterministic `Harness`, the project ships a modular agent
architecture (documented in `SKILL.md`):

- **SkillRegistry** - declarative skills with input/output JSON schemas + handlers
  (`src/gamecheat/skills/`), mirroring `skills/sub-*.md`.
- **Router** - chain-of-thought planner that resolves and orders skills
  (`src/gamecheat/router.py`).
- **Sub-agents** - lifecycle-instrumented wrappers per stage
  (`src/gamecheat/agents/`), with token budgeting (`gamecheat.context`).
- **Hooks** - lifecycle event bus (`gamecheat.hooks`).
- **Tools** - schema-validated, failure-isolated executable tools
  (`gamecheat.tools`): `telemetry_loader`, `knowledge_brain_reader`,
  `gate_runner`, `report_writer`.
- **Orchestrator** - runs the full flexible architecture into the same typed
  `HarnessReport` + quality gates (`gamecheat.orchestrator`).
- **LLM client** - retry + exponential backoff + deterministic local fallback
  so the harness never hard-fails (`gamecheat.llm`).
- **Runtime config** - type-safe `Settings` merging `config/settings.yaml`
  with environment overrides + feature flags (`config/`).

```python
from gamecheat.orchestrator import Orchestrator
report = Orchestrator().run(telemetry, request_text="check player P1 for aimbot")
print(report.verdict.conclusion, report.all_gates_passed())
```

## Quality Gates

Universal gates U1-U6 plus domain gates G1-G4 (defined in `skills/main.md` and
implemented in `src/gamecheat/quality_gates.py`):

| Gate | Check |
|------|-------|
| U1 | >=3 sources cited, >=1 Tier 1-2 academic |
| U2 | Disclosure before recommendation |
| U3 | Every source tier-labelled |
| U4 | Output language matches user |
| U5 | Mandatory output sections present |
| U6 | Every claim traceable to a source |
| G1 | Cheat categories mapped to detection methods |
| G2 | Anomaly thresholds set |
| G3 | Exploit invariants defined |
| G4 | False-positive control + evidence chain |

## Data Sources

- Anti-cheat vendor docs (BattlEye, Easy Anti-Cheat, EAC, Vanguard)
- Game telemetry / analytics
- Cheat-development research references
- Fair-play / TOU references
- Esports integrity (ESIC)
- ML anomaly-detection references
- Game API / log references

## Scripts & Configuration

- `scripts/setup_local.py` - bootstrap dirs + verify the engine.
- `scripts/seed_knowledge.py` - offline seed of verified DOI-cited entries.
- `scripts/ingest_telemetry.py` - bulk telemetry ingestion + reports.
- `scripts/run_cron.py` - cron wrapper for the periodic knowledge crawl.
- `config/settings.yaml` + `config/settings.py` - type-safe runtime settings
  (logging, LLM, feature flags) overridable via environment variables.

```bash
python scripts/setup_local.py
python scripts/ingest_telemetry.py --dir tests/fixtures --out reports/
GAMECHEAT_FF_ENABLE_LLM=true GAMECHEAT_LOG_LEVEL=DEBUG python -m gamecheat list-skills
```

## Testing

```bash
python -m pytest tests/ -q                 # unit + integration
python tools/validate_project.py            # 8-File Contract + structure
python tools/run_test_scenarios.py          # scenario + behaviour validator
python tools/test_knowledge_updater.py     # legacy crawl unit tests
python tools/generate_fixtures.py           # regenerate JSON fixtures
```

## Knowledge Base

`SECOND-KNOWLEDGE-BRAIN.md` is auto-updated via `tools/knowledge_updater.py`:

```cron
# Weekly academic update (Mondays 08:00)
0 8 * * 1 python tools/knowledge_updater.py >> logs/knowledge_update.log 2>&1
# Daily news update (07:00)
0 7 * * * python tools/knowledge_updater.py --news-only >> logs/knowledge_news.log 2>&1
```

## Roadmap

- [x] Phase 0: Architecture & source map
- [x] Phase 1: Core sub-skills (5)
- [x] Phase 2: Main harness + quality gates + degradation
- [x] Phase 3: Knowledge pipeline + crawl
- [x] Phase 4: Testing & validation
- [x] Phase 5: Integration & polish - executable engine + CI - PRODUCTION READY v1.2.0

## License

MIT - see [LICENSE](LICENSE).

## Citation

```bibtex
@software{game-cheating-exploit-detection,
  title  = {game-cheating-exploit-detection: Game Anti-Cheat & Exploit Detection},
  year   = {2026},
  version = {1.2.0}
}
```

## Why This Skill

Game Anti-Cheat & Exploit Detection practitioners face fragmented data,
inconsistent methodology, and tools that do not self-improve. This skill unifies
authoritative real-time data, recognised domain methods, and a continuously
updated academic knowledge base into one evidence-backed, risk-disclosed
workflow - and ships a deterministic, testable engine so the detection logic is
verifiable rather than prose.