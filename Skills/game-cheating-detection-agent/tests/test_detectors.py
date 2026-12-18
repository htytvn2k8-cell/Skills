"""Detector-level unit tests."""
from __future__ import annotations

from gamecheat.detectors import (
    AimbotDetector, ExploitDetector, MacroDetector, MemoryIntegrityDetector,
    WallhackDetector,
)


def test_aimbot_detects_cheating(aimbot_telemetry):
    findings = AimbotDetector().detect(aimbot_telemetry)
    assert findings, "expected aimbot findings"
    assert any(f.confidence > 0 for f in findings)
    cats = {f.category for f in findings}
    assert cats == {"aimbot"}


def test_aimbot_clean_no_signal(clean_telemetry):
    findings = AimbotDetector().detect(clean_telemetry)
    actionable = [f for f in findings if f.confidence > 0]
    assert not actionable, "clean telemetry must not raise aimbot signal"


def test_aimbot_insufficient_samples():
    from gamecheat.models import ShotSample, Telemetry
    tele = Telemetry(player_id="x", game_id="y", session_start_ms=0, shots=[
        ShotSample(1, True, True, 10, 0, 30, 100)])
    findings = AimbotDetector().detect(tele)
    assert len(findings) == 1
    assert findings[0].signal == "insufficient_samples"
    assert findings[0].confidence == 0.0


def test_wallhack_detects_pre_aim(wallhack_telemetry):
    findings = WallhackDetector().detect(wallhack_telemetry)
    assert findings and findings[0].confidence > 0
    assert findings[0].category == "wallhack"


def test_macro_detects_scripted_cadence(macro_telemetry):
    findings = MacroDetector().detect(macro_telemetry)
    assert findings and findings[0].confidence > 0
    assert findings[0].signal == "scripted_input_cadence"


def test_memory_mismatch(memory_telemetry):
    findings = MemoryIntegrityDetector().detect(memory_telemetry)
    assert len(findings) == 1
    assert findings[0].confidence == 1.0
    assert findings[0].false_positive_risk == "low"


def test_memory_clean():
    from gamecheat.models import MemorySnapshot, Telemetry
    tele = Telemetry(player_id="x", game_id="y", session_start_ms=0, memory_snapshots=[
        MemorySnapshot("r", "abc", "abc", 1)])
    assert MemoryIntegrityDetector().detect(tele) == []


def test_exploit_dupe(dupe_telemetry):
    findings = ExploitDetector().detect(dupe_telemetry)
    assert any(f.signal == "item_uid_dupe" and f.confidence == 1.0 for f in findings)


def test_exploit_oob(oob_telemetry):
    findings = ExploitDetector().detect(oob_telemetry)
    assert any(f.signal == "out_of_bounds" for f in findings)


def test_exploit_economy(economy_telemetry):
    findings = ExploitDetector().detect(economy_telemetry)
    assert any(f.signal == "economy_burst_abuse" for f in findings)