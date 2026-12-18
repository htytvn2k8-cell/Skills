# TEST_RESULTS.md - Skill 212: game-cheating-exploit-detection

## Validation Summary

| Suite | Checks | Passed | Result |
|-------|--------|--------|--------|
| 8-File Contract + production structure (`tools/validate_project.py`) | 128 | 128 | PASS |
| Knowledge updater offline tests (`tools/test_knowledge_updater.py`) | hash, score, format | all | PASS |
| Knowledge updater selftest (`tools/knowledge_updater.py --selftest`) | hash/score/format | all | PASS |
| Engine selfcheck (`python -m gamecheat selfcheck`) | detectors + brain | all | PASS |
| Structural + behaviour + architecture validator (`tools/run_test_scenarios.py`) | 138 | 138 | PASS |
| Unit + integration tests (`python -m pytest tests/`) | 76 | 76 | PASS |
| Flexible agent architecture tests (`tests/test_agent_architecture.py`) | 40+ | all | PASS |
| Runtime config tests (`tests/test_config.py`) | 6 | 6 | PASS |
| Orchestrator parity (matches deterministic Harness verdicts) | all fixtures | all | PASS |

**Overall: PRODUCTION READY v1.2.0 - all validators pass.**

## Test scenario coverage

`tests/test-scenarios.md` defines 6 end-to-end scenarios covering:
- a standard / object analysis case (aimbot, Confirmed),
- a minimal-input / default case (minimal, Inconclusive),
- a comparison case (aimbot vs clean, Confirmed vs No Evidence),
- a risk / feasibility or conflict case (macro, Suspicious/Confirmed),
- a degraded-mode case (missing input / unreachable sources, Inconclusive),
- an invariant-based exploit confirmation case (dupe / OoB / economy,
  Confirmed).

All universal gates U1-U6, all domain gates (G1, G2, G3, G4) and the advisor
verdict gate (ADV) are exercised across the scenarios. All verdict categories
(Confirmed Cheat/Exploit, Suspicious (needs review), No Evidence, Inconclusive)
are covered.

## Fixture verdict matrix

| Fixture | Detector | Expected verdict | Verified |
|---------|----------|------------------|----------|
| aimbot.json | AimbotDetector | Confirmed Cheat/Exploit | yes |
| clean.json | AimbotDetector | No Evidence | yes |
| wallhack.json | WallhackDetector | Confirmed Cheat/Exploit | yes |
| macro.json | MacroDetector | Suspicious/Confirmed | yes |
| memory.json | MemoryIntegrityDetector | Confirmed Cheat/Exploit | yes |
| dupe.json | ExploitDetector (dupe) | Confirmed Cheat/Exploit | yes |
| oob.json | ExploitDetector (out_of_bounds) | Confirmed Cheat/Exploit | yes |
| economy.json | ExploitDetector (economy_burst_abuse) | Confirmed Cheat/Exploit | yes |
| minimal.json | (data gaps) | Inconclusive | yes |

## Flexible agent architecture coverage

`tests/test_agent_architecture.py` + `tests/test_config.py` exercise:
- the skill registry (register, resolve, execute, schema validation, markdown
  parity);
- the chain-of-thought router (plan, execute, hooks, custom planner);
- the specialised sub-agents (lifecycle, token budgeting, prior-context
  passing);
- the hooks system (failure isolation, wildcard events, stats);
- the tool registry (schema validation, isolation, built-in tools);
- context budgeting (estimation, spend, eviction, oversized rejection);
- the LLM client (local fallback, retry-then-fallback, context outputs);
- the Orchestrator (full flexible run matching the deterministic Harness
  verdict on aimbot + clean fixtures, gate passing);
- the top-level `config` package (defaults, env overrides, validation,
  immutability).

## How to reproduce

```bash
pip install -r requirements.txt && pip install -e .
python -m gamecheat selfcheck
python -m pytest tests/ -q
python tools/validate_project.py
python tools/run_test_scenarios.py
python tools/test_knowledge_updater.py
python -m gamecheat orchestrate --telemetry tests/fixtures/aimbot.json --output report.json
python -m gamecheat list-skills
```