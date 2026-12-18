# Test fixtures

JSON telemetry fixtures used by the pytest suite and the `gamecheat detect` CLI.
Each fixture exercises a specific detector / verdict path:

| fixture | detector | expected verdict |
|---------|----------|------------------|
| aimbot.json | AimbotDetector | Confirmed Cheat/Exploit |
| clean.json | AimbotDetector | No Evidence |
| wallhack.json | WallhackDetector | Confirmed Cheat/Exploit |
| macro.json | MacroDetector | Confirmed/Suspicious |
| memory.json | MemoryIntegrityDetector | Confirmed Cheat/Exploit |
| dupe.json | ExploitDetector (dupe) | Confirmed Cheat/Exploit |
| oob.json | ExploitDetector (out_of_bounds) | Confirmed Cheat/Exploit |
| economy.json | ExploitDetector (economy_burst_abuse) | Confirmed Cheat/Exploit |
| minimal.json | (data gaps) | Inconclusive |

Regenerate with `python tools/generate_fixtures.py` if the schema changes.