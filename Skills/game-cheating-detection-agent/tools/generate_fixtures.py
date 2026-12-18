"""Regenerate the JSON telemetry fixtures under tests/fixtures/.

Run after changing the Telemetry schema so the CLI smoke tests stay valid::

    python tools/generate_fixtures.py
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

FIXTURE_DIR = ROOT / "tests" / "fixtures"


def _shots(n, hs_rate, rt_mean, rt_std, snap):
    random.seed(42)
    out = []
    for i in range(n):
        hs = (i / n) < hs_rate
        before = (i * 7) % 360
        after = before + (45 if snap else 4)
        rt = round(rt_mean + random.uniform(-rt_std, rt_std), 1)
        out.append({"timestamp_ms": 1000 + i * 100, "hit": True, "headshot": hs,
                    "target_distance_m": 25, "aim_angle_before_deg": before,
                    "aim_angle_after_deg": after % 360, "reaction_time_ms": rt})
    return out


def _aim_events(n, pre_aim_ratio):
    out = []
    period = max(int(1 / max(pre_aim_ratio, 0.01)), 1)
    for i in range(n):
        los = (i % period) != 0
        out.append({"timestamp_ms": 1000 + i * 200, "target_entity_id": f"E{i}",
                    "line_of_sight": los, "aim_angle_to_target_deg": (i * 11) % 360,
                    "duration_ms": 1500 if not los else 200})
    return out


def _inputs(n, std):
    random.seed(7)
    out = []
    t = 0
    for i in range(n):
        t += 50 + (random.uniform(-std, std) if std > 0 else 0)
        out.append({"timestamp_ms": int(t), "action": "fire"})
    return out


FIXTURES = {
    "aimbot": {"player_id": "P_AIMBOT", "game_id": "FPS-001", "session_start_ms": 0,
               "shots": _shots(60, 0.90, 100, 3, snap=True)},
    "clean": {"player_id": "P_CLEAN", "game_id": "FPS-001", "session_start_ms": 0,
              "shots": _shots(60, 0.35, 250, 60, snap=False)},
    "wallhack": {"player_id": "P_WALL", "game_id": "FPS-001", "session_start_ms": 0,
                 "aim_events": _aim_events(40, 0.5)},
    "macro": {"player_id": "P_MACRO", "game_id": "RHYTHM-001", "session_start_ms": 0,
              "inputs": _inputs(60, 2.0)},
    "memory": {"player_id": "P_MEM", "game_id": "FPS-001", "session_start_ms": 0,
               "memory_snapshots": [
                   {"checkpoint": "region_a", "expected_hash": "a1b2c3", "actual_hash": "a1b2c3", "timestamp_ms": 1000},
                   {"checkpoint": "region_b", "expected_hash": "deadbeef", "actual_hash": "cafebabe", "timestamp_ms": 2000}]},
    "dupe": {"player_id": "P_DUPE", "game_id": "MMO-001", "session_start_ms": 0,
             "inventory_snapshots": [
                 {"timestamp_ms": 1000, "items": [{"uid": "u1", "item_id": "sword", "quantity": 1},
                                                 {"uid": "u1", "item_id": "sword", "quantity": 1}]},
                 {"timestamp_ms": 2000, "items": [{"uid": "u2", "item_id": "shield", "quantity": 1}]}]},
    "oob": {"player_id": "P_OOB", "game_id": "PLATFORM-001", "session_start_ms": 0,
            "level_bounds": [0, 0, 0, 100, 100, 100],
            "positions": [{"timestamp_ms": 1000, "x": 50, "y": 50, "z": 50},
                           {"timestamp_ms": 1100, "x": 150, "y": 50, "z": 50}]},
    "economy": {"player_id": "P_ECON", "game_id": "MMO-001", "session_start_ms": 0,
                "economy_earn_cap_per_min": 1000,
                "economy_events": [{"timestamp_ms": 60000, "delta": 8000, "source": "trade"},
                                   {"timestamp_ms": 120000, "delta": 50, "source": "quest"}]},
    "minimal": {"player_id": "P_MIN", "game_id": "FPS-001", "session_start_ms": 0},
}


def main() -> int:
    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
    for name, obj in FIXTURES.items():
        with open(FIXTURE_DIR / f"{name}.json", "w", encoding="utf-8", newline="\n") as fh:
            json.dump(obj, fh, indent=2, ensure_ascii=False)
    print(f"fixtures written to {FIXTURE_DIR}: {sorted(FIXTURES)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())