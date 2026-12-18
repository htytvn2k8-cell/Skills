# CLAUDE.md - Skill 212: game-cheating-exploit-detection

## Skill Identity
- **Skill Name:** `game-cheating-exploit-detection`
- **Tagline:** Cheating & Exploiting Detection & Alert in Games - Game Anti-Cheat & Exploit Detection analysis & decision-support harness with an executable detection engine.
- **Current Phase:** Phase 6 - Flexible Agent Architecture (complete)
- **Folder:** `D:\972026\212-game-cheating-exploit-detection\`
- **Version:** 1.2.0

---

## Problem This Skill Solves

This skill provides a structured, evidence-backed analytical workflow for
**Game Anti-Cheat & Exploit Detection**. It gathers authoritative real-time and
reference data, applies recognised domain methods, cross-references academic
research, and delivers actionable outputs that are fully evidenced,
risk/limitation-disclosed, and traceable to authoritative sources - continuously
self-improving through an automated knowledge crawl pipeline. An accompanying
executable Python engine (`src/gamecheat/`) makes the detection logic
deterministic and testable rather than prose-only.

---

## Harness Flow Summary

```
/game-cheating-exploit-detection invoked
|
+- Step 1: sub-gather-requirements   -> clarify object, constraints, timeframe, inputs, audience, language
+- Step 2: sub-evidence-collector   -> fetch authoritative real-time + reference data
+- Step 3: sub-core-analysis        -> detect cheat/exploit behaviour (engine: src/gamecheat/detectors)
+- Step 4: sub-knowledge-updater    -> query SECOND-KNOWLEDGE-BRAIN.md; surface tiered citations; flag gaps
+- Step 5: sub-advisor              -> synthesise risk-disclosed conclusion + evidence chain + actions
+- Step 6: main (quality gate)      -> verify evidence hierarchy, disclosure, output polish (U1-U6 + G1-G4)
```

---

## Sub-Skills

| File | Purpose |
|------|---------|
| `skills/sub-gather-requirements.md` | Clarify the object of analysis, constraints, timeframe, available inputs, target audience, and language before any data fetching. |
| `skills/sub-evidence-collector.md` | Fetch authoritative real-time and reference data for the object. |
| `skills/sub-core-analysis.md` | Detect and alert cheating/exploiting behaviour using anti-cheat and anomaly-detection methods, with evidence and false-positive control. |
| `skills/sub-knowledge-updater.md` | Query SECOND-KNOWLEDGE-BRAIN.md for authoritative academic evidence; surface citations with tier labels and flag gaps. |
| `skills/sub-advisor.md` | Synthesize all prior analysis into a risk-disclosed conclusion with a full evidence chain and recommended actions. |

---

## Flexible Agent Architecture (v1.2)

The harness is now backed by a **modular agent architecture** documented in
`SKILL.md`:

- **SkillRegistry** (`src/gamecheat/skills/`) - declarative skills with
  input/output JSON schemas + handlers, mirroring `skills/sub-*.md`.
- **Router** (`src/gamecheat/router.py`) - chain-of-thought planner that
  resolves and orders skills, with context passing and an injectable
  `llm_planner`.
- **Specialised sub-agents** (`src/gamecheat/agents/`) - lifecycle-instrumented
  wrappers over each engine stage, with token budgeting.
- **Hooks** (`src/gamecheat/hooks.py`) - lifecycle event bus
  (`harness.pre_run/post_run/on_gate_fail/on_degradation`, `router.*`,
  `agent.*`).
- **Tools** (`src/gamecheat/tools/`) - rich, schema-validated, failure-isolated
  executable tools (`telemetry_loader`, `knowledge_brain_reader`,
  `gate_runner`, `report_writer`).
- **Orchestrator** (`src/gamecheat/orchestrator.py`) - runs the full flexible
  architecture into the same typed `HarnessReport` + quality gates.
- **Context budgeting** (`src/gamecheat/context.py`) - token estimation +
  rolling `ContextWindow` with priority eviction.
- **LLM client** (`src/gamecheat/llm.py`) - retry + exponential backoff +
  deterministic `LocalProvider` fallback (never hard-fails).
- **Structured logging** (`src/gamecheat/logging_utils.py`) - JSON-line logs.
- **Runtime config** (`config/`) - type-safe `Settings` (env + YAML + flags).

New CLI: `python -m gamecheat orchestrate --telemetry f.json`,
`python -m gamecheat list-skills`.

---

## Executable Engine

The skill ships a pure-Python detection engine under `src/gamecheat/` that
implements the Step 3 core analysis and the Step 6 quality gates so the
detection logic is verifiable in CI without pulling or training external models:

| Module | Purpose |
|--------|---------|
| `gamecheat.harness.Harness` | 6-step orchestrator (requirements -> evidence -> analysis -> knowledge -> advisor -> gates) |
| `gamecheat.detectors.*` | Aimbot, Wallhack, Macro, MemoryIntegrity, Exploit detectors |
| `gamecheat.quality_gates` | U1-U6 + G1-G4 gate functions |
| `gamecheat.advisor.Advisor` | Verdict synthesis (4 declared categories) |
| `gamecheat.knowledge.KnowledgeBrain` | SECOND-KNOWLEDGE-BRAIN.md parser + gap flagging |
| `gamecheat.config` | Thresholds, tiers, taxonomy, crawl config |

CLI: `python -m gamecheat selfcheck` and `python -m gamecheat detect --telemetry <file.json>`.

---

## Tools Required

- **WebSearch** / **WebFetch** - live domain news, reports, standards updates
- **Read / Write** - read SECOND-KNOWLEDGE-BRAIN.md; append knowledge entries
- **Bash** - run `tools/knowledge_updater.py` for periodic crawl; run the engine
- **Skill** - invoke sub-skills sequentially through the harness

---

## Knowledge Sources

### Domain Authoritative Sources
- Anti-cheat vendor docs (BattlEye, Easy Anti-Cheat, EAC, Vanguard)
- Game telemetry / analytics
- Cheat-development research references
- Fair-play / TOU references
- Esports integrity (ESIC)
- ML anomaly-detection references
- Game API / log references

### Academic & Research Sources
- Proceedings of ACM CCS / USENIX Security
- IEEE Transactions on Information Forensics and Security
- Computers & Security - Elsevier
- IEEE Transactions on Games / IEEE TCIAIG
- Entertainment Computing - Elsevier
- Expert Systems with Applications - Elsevier
- ACM ACE

### Academic Crawl Targets
- ArXiv categories `cs.CR`, `cs.LG`
- Semantic Scholar keyword clusters (see `gamecheat.config.KnowledgeConfig`)
- Configurable RSS feeds (domain news)

---

## Supporting Python Tools

| File | Purpose |
|------|---------|
| `tools/knowledge_updater.py` | Crawl pipeline: ArXiv + Semantic Scholar + RSS -> score -> append to SECOND-KNOWLEDGE-BRAIN.md |
| `tools/validate_project.py` | 8-File Contract + production structure validator |
| `tools/run_test_scenarios.py` | Structural + behavioural scenario validator (runs the engine over fixtures) |
| `tools/generate_fixtures.py` | Regenerate JSON telemetry fixtures under `tests/fixtures/` |
| `scripts/setup_local.py` | Local bootstrap (dirs, engine selfcheck, optional skill install) |
| `scripts/seed_knowledge.py` | Offline seeding of verified DOI-cited knowledge entries |
| `scripts/ingest_telemetry.py` | Bulk telemetry ingestion + per-file report generation |
| `scripts/run_cron.py` | Cron-friendly wrapper around the periodic knowledge crawl |
| `tools/test_knowledge_updater.py` | Legacy offline unit tests for the crawl pipeline |

---

## Automated Knowledge Update Schedule

```cron
# Weekly academic update (Mondays 08:00)
0 8 * * 1 python tools/knowledge_updater.py >> logs/knowledge_update.log 2>&1

# Daily news update (07:00)
0 7 * * * python tools/knowledge_updater.py --news-only >> logs/knowledge_news.log 2>&1
```

Manual:
```bash
python tools/knowledge_updater.py --dry-run        # preview, no writes
python tools/knowledge_updater.py --keywords "aimbot wallhack anomaly detection"
python tools/knowledge_updater.py --selftest      # offline self-test
```

---

## Active Development Tasks

- [x] Phase 0: Architecture & source map
- [x] Phase 1: Core sub-skills (production-grade)
- [x] Phase 2: Main harness + quality gates + degradation
- [x] Phase 3: Knowledge pipeline + crawl + tests
- [x] Phase 4: Testing & validation (all validators pass)
- [x] Phase 5: Integration & polish + executable engine + CI - PRODUCTION READY v1.1.0

---

## References

- `PROJECT-detail.md` - full technical specification
- `PROJECT-DEVELOPMENT-PHASE-TRACKING.md` - build roadmap
- `SECOND-KNOWLEDGE-BRAIN.md` - self-improving knowledge base
- `D:\972026\SKILL-STANDARD.md` - library-wide standard
- Reference impl: `D:\vn-finance-analysis-hd-skill`