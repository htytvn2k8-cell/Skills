# PROJECT-detail.md - Skill 212: game-cheating-exploit-detection

## Executive Summary

`game-cheating-exploit-detection` is a professional-grade harness for Claude Code
targeting the **Game Anti-Cheat & Exploit Detection** domain. It transforms
Claude into a domain expert that delivers structured, evidence-backed outputs by
combining real-time data aggregation, recognised domain methods, and academic
research into a single orchestrated workflow ending in a risk/limitation-disclosed
recommendation. It additionally ships a deterministic, testable Python detection
engine that implements the core analysis and quality gates so the detection
logic is verifiable in CI rather than prose-only.

---

## Problem Statement

Practitioners in this domain face three structural gaps:
1. **Data fragmentation**: authoritative data scattered across sources.
2. **Methodology gaps**: most advice lacks systematic, evidence-graded methods.
3. **No self-improvement**: static tools don't learn from new research.

This skill addresses all three via real-time aggregation, professional
frameworks, and a continuously-updated knowledge crawl pipeline.

---

## Target Users & Use Cases

| User | Trigger Example | Skill Response |
|------|----------------|----------------|
| Practitioner | "Analyze Game Anti-Cheat & Exploit Detection case X" | Full evidenced report |
| Researcher | "What methods apply to Y?" | Method-grounded guidance with citations |
| Decision-maker | "Assess risk/feasibility of Z" | Risk-disclosed assessment with scenarios |
| Learner | "Explain method M in this domain" | Educational framing with evidence |
| Engineer | `python -m gamecheat detect --telemetry f.json` | Structured JSON report + verdict |

---

## Harness Architecture

```
USER INPUT
    |
    v
[main.md - game-cheating-exploit-detection]
    |
    +-> sub-gather-requirements.md  -> Clarify object, constraints, timeframe, inputs, audience, language.
    +-> sub-evidence-collector.md   -> Fetch authoritative real-time + reference data.
    +-> sub-core-analysis.md        -> Detect cheating/exploiting behaviour (engine: src/gamecheat/detectors).
    +-> sub-knowledge-updater.md    -> Query SECOND-KNOWLEDGE-BRAIN.md; surface tiered citations; flag gaps.
    +-> sub-advisor.md              -> Synthesise a risk-disclosed conclusion with evidence chain + actions.

    +-> [QUALITY GATE - main.md]
            v Claims cited to sources
            v Disclosure included
            v Evidence hierarchy respected
            v Output formatted per template
            v U1-U6 + G1-G4 enforced (src/gamecheat/quality_gates.py)
```

---

## Full Sub-Skill Catalog

### 1. `sub-gather-requirements.md`
- **Purpose:** Clarify the object of analysis, constraints, timeframe, available inputs, target audience, and language before any data fetching.
- **Role:** intake specialist for a Game Anti-Cheat & Exploit Detection engagement.
- **Inputs:** Raw user message + any provided materials/inputs.
- **Outputs:** Structured requirements: {object, scope, timeframe, available_inputs, target_audience, language, analysis_type}.
- **Tools:** Conversation only (no external tools).
- **Quality Gate:** At least one object of analysis confirmed before proceeding.

### 2. `sub-evidence-collector.md`
- **Purpose:** Fetch authoritative real-time and reference data for the object.
- **Role:** Game Anti-Cheat & Exploit Detection data librarian.
- **Inputs:** Requirements object from Step 1.
- **Outputs:** Evidence bundle: {current_data, authoritative_docs, recent_news, reference_benchmarks} with source + date + tier per item.
- **Tools:** WebSearch, WebFetch (domain + academic sources); Read (SECOND-KNOWLEDGE-BRAIN.md).
- **Quality Gate:** At least current data + 1 authoritative document retrieved, or a limitation flag if unavailable.

### 3. `sub-core-analysis.md`
- **Purpose:** Detect and alert cheating/exploiting behaviour using anti-cheat and anomaly-detection methods, with evidence and false-positive control.
- **Role:** game anti-cheat & exploit-detection analyst.
- **Inputs:** Game, telemetry/logs, suspected behaviours, detection capabilities.
- **Outputs:** Detection methods + anomaly metrics + exploit invariants + evidence/FP control + scenarios.
- **Tools:** Read (SECOND-KNOWLEDGE-BRAIN.md); WebFetch (anti-cheat docs, ML anomaly refs); Reasoning / statistical analysis; executable engine `src/gamecheat/detectors/`.
- **Quality Gate:** Cheat categories mapped to detection methods; anomaly thresholds set; exploit invariants defined; false-positive control present.

### 4. `sub-knowledge-updater.md`
- **Purpose:** Query SECOND-KNOWLEDGE-BRAIN.md for authoritative academic and professional evidence; surface citations with tier labels and flag gaps for the crawl pipeline.
- **Role:** research librarian for Game Anti-Cheat & Exploit Detection.
- **Inputs:** Topic keywords from the current analysis.
- **Outputs:** 3-5 knowledge-base citations with Tier labels + flagged gaps.
- **Tools:** Read (SECOND-KNOWLEDGE-BRAIN.md); WebSearch (gap-fill, max 2 queries).
- **Quality Gate:** At least 1 academic/authoritative source surfaced; coverage rating provided.

### 5. `sub-advisor.md`
- **Purpose:** Synthesize all prior analysis into a risk-disclosed conclusion with a full evidence chain and recommended actions.
- **Role:** senior Game Anti-Cheat & Exploit Detection advisor.
- **Inputs:** Core analysis scorecard + evidence bundle + knowledge-base evidence.
- **Outputs:** Conclusion (one of 4 declared categories) + scenarios + key risks + evidence chain + remediation + mandatory disclosure.
- **Tools:** Reasoning / synthesis; Skill('sub-knowledge-updater') optional.
- **Quality Gate:** Conclusion is exactly one of: Confirmed Cheat/Exploit / Suspicious (needs review) / No Evidence / Inconclusive; disclosure appears before the conclusion.

---

## Executable Engine

`src/gamecheat/` implements the core analysis and quality gates so they are
verifiable. Key detectors:

| Detector | Category | Key Signals |
|----------|----------|-------------|
| `AimbotDetector` | aimbot | headshot rate, reaction time mean/std, single-frame snap |
| `WallhackDetector` | wallhack | pre-aim ratio, wall-tracking duration |
| `MacroDetector` | macro | input cadence std (scripted signature) |
| `MemoryIntegrityDetector` | memory | anti-tamper checkpoint hash mismatch |
| `ExploitDetector` | exploit | dupe (item-uid invariant), out-of-bounds, economy burst |

Verdict synthesis (`gamecheat.advisor.Advisor`) maps aggregated confidence to
exactly one declared verdict, with best/base/worst scenarios, key risks, an
evidence chain, remediation, and a mandatory disclosure.

---

## Skill File Format Specification

```markdown
---
name: {skill-name}
description: {one-line summary}
---
## Role & Persona
## Workflow (Harness Flow)
## Sub-skills Available   (main.md only)
## Tools
## Output Format
## Quality Gates
```

---

## E2E Execution Flow

```
1. User invokes /game-cheating-exploit-detection [query]   (or CLI: gamecheat detect)
2. main.md -> sub-gather-requirements -> structured requirements
3. sub-evidence-collector -> data bundle
4. core analysis sub-skill (engine detectors) -> findings / signal set
5. sub-knowledge-updater -> academic evidence entries
6. sub-advisor/synthesizer -> final draft (verdict + disclosure)
7. main.md Quality Gate -> verify, auto-fix, deliver (U1-U6 + G1-G4)
```

**Error handling:** primary sources fail -> fallback chain -> knowledge base ->
explicit limitation flag; never silently proceed with stale data.

---

## Flexible Agent Architecture (v1.2)

The reference sub-skill hierarchy (main + 5 sub-skills) is mirrored by a
**modular agent architecture** so the harness is flexible, testable, and
extensible without touching the deterministic engine:

| Component | Location | Role |
|-----------|----------|------|
| SkillRegistry | `src/gamecheat/skills/` | Declarative skills (name, JSON I/O schemas, handler, gate, tools). |
| Router | `src/gamecheat/router.py` | Chain-of-thought planner; resolves + orders skills; injectable `llm_planner`. |
| Sub-agents | `src/gamecheat/agents/` | Lifecycle-instrumented wrappers per stage with token budgeting. |
| Hooks | `src/gamecheat/hooks.py` | Lifecycle event bus (pre/post run, gate fail, degradation, step). |
| Tools | `src/gamecheat/tools/` | Schema-validated, failure-isolated executable tools. |
| Orchestrator | `src/gamecheat/orchestrator.py` | Runs router + agents into the same `HarnessReport` + gates. |
| Context budget | `src/gamecheat/context.py` | Token estimation + rolling `ContextWindow` with eviction. |
| LLM client | `src/gamecheat/llm.py` | Retry + backoff + deterministic `LocalProvider` fallback. |
| Logging | `src/gamecheat/logging_utils.py` | Structured JSON-line logging. |
| Runtime config | `config/` | Type-safe `Settings` (env + YAML + feature flags). |

Both the deterministic `Harness` and the flexible `Orchestrator` converge on
the **same** typed `HarnessReport` and the **same** quality gates (U1-U6 +
G1-G4 + ADV), so downstream consumers do not branch on which path ran.

### Modular directories

| Dir | Purpose |
|-----|---------|
| `/scripts` | Automation, seeding, ingestion, local setup, cron. |
| `/references` | Domain glossary, detection methods, RAG context, prompt templates. |
| `/assets` | JSON schemas (telemetry, report, tools) + Mermaid diagrams. |
| `/config` | Type-safe runtime settings (env, LLM params, feature flags). |
| `SKILL.md` | Skill-registry documentation (register/resolve/execute/validate + schemas). |

See `SKILL.md` for the full skill registration, resolution, execution and
validation contract including input/output JSON schemas.

---

## SECOND-KNOWLEDGE-BRAIN Integration

- **Sources crawled:** academic databases (ArXiv, Semantic Scholar) + domain RSS + standards docs
- **Crawl config:** `gamecheat.config.KnowledgeConfig` (reused by `tools/knowledge_updater.py`)
- **Dedup:** SHA256 of DOI/URL (case/whitespace-insensitive)
- **Scoring:** recency(0.4) + keyword_relevance(0.4) + citation_count(0.2) -> 0-10

---

## Quality Gates Definition

Universal gates U1-U6 (see library SKILL-STANDARD.md) plus the domain gates
defined in `skills/main.md` and implemented in `src/gamecheat/quality_gates.py`:
G1, G2, G3, G4.

---

## Test Scenarios

See `tests/test-scenarios.md` for 5+ concrete scenario tests and
`tests/fixtures/*.json` for the executable fixtures consumed by the pytest suite
and `tools/run_test_scenarios.py`.

---

## Key Design Decisions

1. Domain sub-skills kept separate (distinct methods/data).
2. Authoritative domain sources as primary; global fallback secondary.
3. Disclosure enforced at the quality-gate level, not optional.
4. SECOND-KNOWLEDGE-BRAIN as living memory updated by crawl pipeline.
5. Graceful degradation to knowledge base with explicit limitation flags.
6. Detection logic implemented as a deterministic, dependency-light engine so it
   runs in CI without pulling or training external models.

---

## Idea (Vietnamese)

> Tao skill tu dong phat hien va canh bao cac hanh vi gian lan (Cheating/Exploiting) trong game, viec danh gia va dua de xuat phai dua tren cac phuong phap danh gia uy tin tren the gioi va dua ra cac de xuat, giai phap cai tien, khong ngung di crawl data tu cac bao cao bao mat game hoac document uy tin lien quan de cap nhat kien thuc cho skill ngay cang tot hon, xu huong hon.