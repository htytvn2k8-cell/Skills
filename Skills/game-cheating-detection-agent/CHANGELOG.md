# Changelog

All notable changes to **game-cheating-exploit-detection** are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
the project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.2.0] - 2026-07-21

### Added
- **Flexible agent architecture**: modular `SkillRegistry`
  (`src/gamecheat/skills/`) with declarative skills, input/output JSON schemas,
  register/resolve/execute/validate, and markdown-parity checks.
- **Chain-of-thought `Router`** (`src/gamecheat/router.py`) with a deterministic
  default planner and an injectable `llm_planner`, observable `ThoughtStep`
  reasoning, and context passing between steps.
- **Specialised sub-agents** (`src/gamecheat/agents/`) with lifecycle
  instrumentation and per-agent token budgeting.
- **Lifecycle `HookManager`** (`src/gamecheat/hooks.py`) with isolated hook
  failures and stats (`harness.*`, `router.*`, `agent.*` events).
- **Rich `ToolRegistry`** (`src/gamecheat/tools/`) with schema-validated,
  failure-isolated handlers: `telemetry_loader`, `knowledge_brain_reader`,
  `gate_runner`, `report_writer`.
- **`Orchestrator`** (`src/gamecheat/orchestrator.py`) running the full flexible
  architecture into the same typed `HarnessReport` + quality gates as the
  deterministic `Harness`.
- **Execution-quality modules**: structured JSON logging
  (`logging_utils.py`), context-window/token budgeting (`context.py`), LLM
  client with retry + exponential backoff + deterministic `LocalProvider`
  fallback (`llm.py`).
- **Modular directories**: `/config` (type-safe `Settings` from YAML + env +
  feature flags), `/scripts` (setup, seed, ingest, cron), `/references` (domain
  glossary, detection methods, RAG context, prompt templates), `/assets` (JSON
  schemas + Mermaid diagrams).
- **`SKILL.md`** skill-registry documentation with input/output JSON schemas.
- **New CLI**: `python -m gamecheat orchestrate`, `python -m gamecheat list-skills`.
- **Tests**: `tests/test_agent_architecture.py`, `tests/test_config.py`.
- Seeded `SECOND-KNOWLEDGE-BRAIN.md` with 6 verified DOI-cited entries.
- `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`.

### Changed
- `validate_project.py` extended to 128 checks covering the new architecture.
- `run_test_scenarios.py` extended with a flexible-architecture layer (138 checks).
- CI workflow adds an architecture smoke-test step.
- Bumped version to `1.2.0`; updated README, CLAUDE.md, PROJECT-detail.md,
  TEST_RESULTS.md, PDPT.

## [1.1.0] - 2026-07-11

### Added
- Executable pure-Python detection engine (`src/gamecheat/`): detectors
  (aimbot, wallhack, macro, memory, exploit), quality gates (U1-U6 + G1-G4 +
  ADV), `Advisor` verdict synthesis, `KnowledgeBrain` reader, `Harness`
  orchestrator, CLI (`python -m gamecheat detect|selfcheck`).
- `pyproject.toml`, `LICENSE` (MIT), `MANIFEST.in`, `.github/workflows/ci.yml`.
- Graceful degradation (levels 0-4) with explicit LIMITATION banners.
- Knowledge crawl pipeline (`tools/knowledge_updater.py`) with SHA-256 dedup
  and composite scoring.

## [1.0.0] - 2026-07-10

### Added
- Initial skill harness: `skills/main.md` + 5 sub-skills.
- `SECOND-KNOWLEDGE-BRAIN.md` living knowledge base.
- `PROJECT-detail.md`, `CLAUDE.md`, phase tracking.