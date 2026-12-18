"""End-to-end harness + quality-gate + verdict tests exercising all gates."""
from __future__ import annotations

from gamecheat.config import VERDICTS
from gamecheat.harness import Harness
from gamecheat.quality_gates import GATE_FUNCS, run_gates


def _run(harness, tele, text=""):
    return harness.run(tele, request_text=text)


def test_aimbot_confirmed(harness, aimbot_telemetry):
    report = _run(harness, aimbot_telemetry, "check player P_AIMBOT for aimbot")
    assert report.verdict.conclusion == "Confirmed Cheat/Exploit"
    assert "aimbot" in report.detection.categories_detected
    assert report.all_gates_passed(), report.failed_gates()
    assert {g.gate_id for g in report.gates} == {"U1","U2","U3","U4","U5","U6","G1","G2","G3","G4","ADV"}


def test_clean_no_evidence(harness, clean_telemetry):
    report = _run(harness, clean_telemetry)
    assert report.verdict.conclusion == "No Evidence"
    assert report.all_gates_passed()


def test_wallhack_confirmed(harness, wallhack_telemetry):
    report = _run(harness, wallhack_telemetry)
    assert report.verdict.conclusion == "Confirmed Cheat/Exploit"
    assert "wallhack" in report.detection.categories_detected
    assert report.all_gates_passed()


def test_macro_suspicious_or_confirmed(harness, macro_telemetry):
    report = _run(harness, macro_telemetry)
    assert report.verdict.conclusion in ("Confirmed Cheat/Exploit", "Suspicious (needs review)")
    assert "macro" in report.detection.categories_detected
    assert report.all_gates_passed()


def test_memory_confirmed(harness, memory_telemetry):
    report = _run(harness, memory_telemetry)
    assert report.verdict.conclusion == "Confirmed Cheat/Exploit"
    assert report.all_gates_passed()


def test_dupe_confirmed(harness, dupe_telemetry):
    report = _run(harness, dupe_telemetry)
    assert report.verdict.conclusion == "Confirmed Cheat/Exploit"
    assert "exploit" in report.detection.categories_detected
    assert report.all_gates_passed()


def test_oob_confirmed(harness, oob_telemetry):
    report = _run(harness, oob_telemetry)
    assert report.verdict.conclusion == "Confirmed Cheat/Exploit"
    assert report.all_gates_passed()


def test_economy_confirmed(harness, economy_telemetry):
    report = _run(harness, economy_telemetry)
    assert report.verdict.conclusion == "Confirmed Cheat/Exploit"
    assert report.all_gates_passed()


def test_minimal_inconclusive(harness, minimal_telemetry):
    report = _run(harness, minimal_telemetry)
    assert report.verdict.conclusion == "Inconclusive"
    assert report.verdict.conclusion_is_valid()
    assert report.all_gates_passed(), report.failed_gates()


def test_all_gate_funcs_unique():
    ids = [f.__name__ for f in GATE_FUNCS]
    assert len(ids) == len(set(ids))


def test_language_detection_vi(harness, aimbot_telemetry):
    report = _run(harness, aimbot_telemetry, "Phân tích người chơi P_AIMBOT có gian lận không")
    assert report.language == "vi"
    assert report.requirements.language == "vi"
    assert report.all_gates_passed()


def test_degradation_level_when_brain_missing(harness, tmp_path):
    from gamecheat.models import Telemetry
    h = Harness(brain_path=tmp_path / "missing.md")
    report = h.run(Telemetry(player_id="x", game_id="y", session_start_ms=0))
    assert report.degradation_level >= 1


def test_verdict_categories_are_declared():
    for v in VERDICTS:
        assert v in ("Confirmed Cheat/Exploit", "Suspicious (needs review)", "No Evidence", "Inconclusive")