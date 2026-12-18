"""Shared pytest fixtures and telemetry builders."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from gamecheat.models import (
    AimEvent, EconomyEvent, InputEvent, InventoryItem, InventorySnapshot,
    MemorySnapshot, PositionSample, ShotSample, Telemetry,
)


def _shot(i, hs, rt, before, after, dist=25.0):
    return ShotSample(timestamp_ms=1000 + i * 100, hit=True, headshot=hs,
                      target_distance_m=dist, aim_angle_before_deg=before,
                      aim_angle_after_deg=after, reaction_time_ms=rt)


@pytest.fixture
def aimbot_telemetry():
    shots = [
        _shot(i, hs=(i < 54), rt=100 + (i % 5) - 2,
              before=(i * 7) % 360, after=((i * 7) + 45) % 360)
        for i in range(60)
    ]
    return Telemetry(player_id="P_AIMBOT", game_id="FPS-001", session_start_ms=0, shots=shots)


@pytest.fixture
def clean_telemetry():
    import random
    random.seed(1)
    shots = [
        _shot(i, hs=(i % 5 == 0), rt=240 + random.uniform(-50, 50),
              before=(i * 7) % 360, after=((i * 7) + 4) % 360)
        for i in range(60)
    ]
    return Telemetry(player_id="P_CLEAN", game_id="FPS-001", session_start_ms=0, shots=shots)


@pytest.fixture
def wallhack_telemetry():
    events = [
        AimEvent(timestamp_ms=1000 + i * 200, target_entity_id=f"E{i}",
                 line_of_sight=(i % 2 != 0), aim_angle_to_target_deg=(i * 11) % 360,
                 duration_ms=1500 if i % 2 == 0 else 200)
        for i in range(40)
    ]
    return Telemetry(player_id="P_WALL", game_id="FPS-001", session_start_ms=0, aim_events=events)


@pytest.fixture
def macro_telemetry():
    inputs = [InputEvent(timestamp_ms=50 * (i + 1), action="fire") for i in range(60)]
    return Telemetry(player_id="P_MACRO", game_id="RHYTHM-001", session_start_ms=0, inputs=inputs)


@pytest.fixture
def memory_telemetry():
    snaps = [
        MemorySnapshot(checkpoint="region_a", expected_hash="a1b2c3", actual_hash="a1b2c3", timestamp_ms=1000),
        MemorySnapshot(checkpoint="region_b", expected_hash="deadbeef", actual_hash="cafebabe", timestamp_ms=2000),
    ]
    return Telemetry(player_id="P_MEM", game_id="FPS-001", session_start_ms=0, memory_snapshots=snaps)


@pytest.fixture
def dupe_telemetry():
    snaps = [
        InventorySnapshot(timestamp_ms=1000, items=[
            InventoryItem(uid="u1", item_id="sword", quantity=1),
            InventoryItem(uid="u1", item_id="sword", quantity=1),
        ]),
        InventorySnapshot(timestamp_ms=2000, items=[InventoryItem(uid="u2", item_id="shield", quantity=1)]),
    ]
    return Telemetry(player_id="P_DUPE", game_id="MMO-001", session_start_ms=0, inventory_snapshots=snaps)


@pytest.fixture
def oob_telemetry():
    positions = [
        PositionSample(timestamp_ms=1000, x=50, y=50, z=50),
        PositionSample(timestamp_ms=1100, x=150, y=50, z=50),
    ]
    return Telemetry(player_id="P_OOB", game_id="PLATFORM-001", session_start_ms=0,
                     positions=positions, level_bounds=(0, 0, 0, 100, 100, 100))


@pytest.fixture
def economy_telemetry():
    events = [
        EconomyEvent(timestamp_ms=60000, delta=8000, source="trade"),
        EconomyEvent(timestamp_ms=120000, delta=50, source="quest"),
    ]
    return Telemetry(player_id="P_ECON", game_id="MMO-001", session_start_ms=0,
                     economy_events=events, economy_earn_cap_per_min=1000)


@pytest.fixture
def minimal_telemetry():
    return Telemetry(player_id="P_MIN", game_id="FPS-001", session_start_ms=0)


@pytest.fixture
def harness():
    from gamecheat.harness import Harness
    return Harness()