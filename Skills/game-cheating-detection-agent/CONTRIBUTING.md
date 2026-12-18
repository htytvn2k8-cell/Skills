# Contributing to game-cheating-exploit-detection

Thanks for your interest in improving **game-cheating-exploit-detection**. This
project is a Claude Code skill **plus** an executable, deterministic anti-cheat
& exploit-detection engine. Contributions of any size are welcome.

## Ground rules

- Be excellent to one another. See `CODE_OF_CONDUCT.md`.
- Keep the engine **deterministic and dependency-light**: the detection logic
  must run in CI without pulling or training external models. Heavy ML can be
  plugged in via the detector/tool interfaces without changing the public API.
- **No placeholders**: no dummy code, empty functions, stub returns, or
  `TODO` comments in merged code. Implement the real thing.
- Every change that touches detection, gates, or the agent architecture must
  keep all validators green (see below).

## Development setup

```bash
python -m pip install -e .           # installs gamecheat + config packages
python scripts/setup_local.py        # bootstrap dirs + verify engine
python -m gamecheat selfcheck        # detectors import + knowledge brain parses
```

## The verification contract (must stay green)

Before opening a PR, run all of these and ensure exit code 0:

```bash
python -m pytest tests/ -q                 # unit + integration (incl. flexible architecture)
python tools/validate_project.py           # 8-File Contract + production structure
python tools/run_test_scenarios.py         # structure + behaviour + architecture
python tools/test_knowledge_updater.py     # crawl pipeline offline tests
python -m gamecheat selfcheck
```

CI (`.github/workflows/ci.yml`) runs the same matrix across Python 3.10-3.12.

## Where things live

| Concern | Location |
|--------|----------|
| Detection thresholds / taxonomy | `src/gamecheat/config.py` |
| Detectors | `src/gamecheat/detectors/` |
| Quality gates (U1-U6, G1-G4, ADV) | `src/gamecheat/quality_gates.py` |
| Skill registry / router / agents / hooks / tools | `src/gamecheat/skills/`, `router.py`, `agents/`, `hooks.py`, `tools/` |
| Runtime config (env, LLM, feature flags) | `config/` |
| Living knowledge base | `SECOND-KNOWLEDGE-BRAIN.md` (seed via `scripts/seed_knowledge.py`, crawl via `tools/knowledge_updater.py`) |
| RAG grounding / prompt templates | `references/` |
| JSON schemas / diagrams | `assets/` |
| Skill registry contract | `SKILL.md` |

## How to add a detector

1. Add `src/gamecheat/detectors/<name>.py` subclassing `BaseDetector`.
2. Register it in `src/gamecheat/analysis.py` (`_DETECTOR_REGISTRY`) and add the
   category to `CHEAT_CATEGORIES` / `CATEGORY_TO_DETECTOR` in `config.py`.
3. Add calibrated thresholds (with an evidence note) to `Thresholds`.
4. Add a fixture under `tests/fixtures/` and assertions in
   `tests/test_detectors.py` + the `EXPECTED` map in `tools/run_test_scenarios.py`.
5. Document the method in `references/detection_methods.md`.

## How to add a skill or tool

- Skill: build a `SkillDef` (inputs/outputs JSON schemas + handler), register in
  `src/gamecheat/skills/builtin.py`, mirror a `skills/sub-*.md` file.
- Tool: add a `Tool` (parameters/result schemas + handler) in
  `src/gamecheat/tools/builtin.py`; mark `dangerous=True` for writers.

## Commit messages

Use [Conventional Commits](https://www.conventionalcommits.org/):
`feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`.

## Licensing

By contributing you agree your contributions are licensed under the MIT License
(see `LICENSE`).