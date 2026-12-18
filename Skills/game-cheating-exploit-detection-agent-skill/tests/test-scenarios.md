# test-scenarios.md - Skill 212: game-cheating-exploit-detection

Concrete end-to-end scenarios. Each lists inputs, expected steps, applicable
quality gates, expected verdict, and the executable fixture (if any) used to
validate it in `tools/run_test_scenarios.py` and the pytest suite. The
scenarios exercise all universal gates U1-U6, the domain gates G1-G4, the
advisor-verdict gate ADV, and all four verdict categories.

---

## Scenario 1: Standard analysis (object in scope)
- **Input:** a typical Game Anti-Cheat & Exploit Detection case with complete
  telemetry inputs (60 shots, aimbot-like signals).
- **Fixture:** `tests/fixtures/aimbot.json`.
- **Expected:** sub-gather-requirements -> sub-evidence-collector ->
  sub-core-analysis -> sub-knowledge-updater -> sub-advisor -> quality gate.
- **Gates:** U1-U6 + G1, G2, G3, G4 + ADV.
- **Verdict target:** Confirmed Cheat/Exploit.

## Scenario 2: Minimal-input analysis (defaults)
- **Input:** terse request with minimal data (no telemetry arrays).
- **Fixture:** `tests/fixtures/minimal.json`.
- **Expected:** defaults applied with explicit assumption statement; never
  fabricate missing values; data gaps surface; analysis cannot reach a
  conclusion.
- **Gates:** U1-U6 + G1, G2, G3, G4.
- **Verdict target:** Inconclusive.

## Scenario 3: Comparison scenario
- **Input:** compare two objects/cases within the domain (e.g. a cheating
  session vs a clean session at the same skill bracket).
- **Fixtures:** `tests/fixtures/aimbot.json` vs `tests/fixtures/clean.json`.
- **Expected:** side-by-side scorecard + evidence-based winner; sub-core-analysis
  applied to both; one Confirmed, one No Evidence.
- **Gates:** U3 (evidence hierarchy), U6, G1, G2.
- **Verdict targets:** Confirmed Cheat/Exploit vs No Evidence.

## Scenario 4: Risk / feasibility or conflict scenario
- **Input:** assess risk of a borderline macro case (medium confidence), or
  resolve conflicting signals/actions.
- **Fixture:** `tests/fixtures/macro.json`.
- **Expected:** multi-scenario (best/base/worst) risk output with stated
  precedence where conflicts exist; FP review routes to human queue.
- **Gates:** U2 (disclosure), G1, G2, G3, G4.
- **Verdict target:** Suspicious (needs review) or Confirmed Cheat/Exploit.

## Scenario 5: Degraded-mode scenario
- **Input:** primary sources unreachable OR a required input variable missing
  (e.g. memory/exploit detectors with no data).
- **Fixture:** `tests/fixtures/minimal.json` (no telemetry) plus knowledge brain
  missing path in `test_degradation_level_when_brain_missing`.
- **Expected:** fallback chain + LIMITATION notice (degradation Level 2-3); no
  fabricated values; verdict maps to Inconclusive when no in-scope category can
  be evaluated.
- **Gates:** U2, graceful-degradation levels, G1, G2, G3, G4.
- **Verdict target:** Inconclusive.

## Scenario 6: Invariant-based exploit confirmation
- **Input:** server-authoritative invariant violation (item-uid dupe /
  out-of-bounds / economy burst).
- **Fixtures:** `tests/fixtures/dupe.json`, `oob.json`, `economy.json`.
- **Expected:** ExploitDetector confirms via invariant (confidence 1.0, low FP
  risk) without behavioural corroboration.
- **Gates:** G3 (exploit invariants), G4 (FP control + evidence chain).
- **Verdict target:** Confirmed Cheat/Exploit.

### Gate coverage matrix

| Gate | S1 | S2 | S3 | S4 | S5 | S6 |
|------|----|----|----|----|----|----|
| G1 | ok | ok | ok | ok | ok | ok |
| G2 | ok | ok | ok | ok | ok | ok |
| G3 | ok | ok | ok | ok | ok | ok |
| G4 | ok | ok | ok | ok | ok | ok |
| U1-U6 | ok | ok | ok | ok | ok | ok |
| ADV | ok | ok | ok | ok | ok | ok |

### Verdict coverage
Confirmed Cheat/Exploit (S1, S3, S6), Suspicious (needs review) (S4 path),
No Evidence (S3 clean, S2 if data present), Inconclusive (S2/S5 minimal).