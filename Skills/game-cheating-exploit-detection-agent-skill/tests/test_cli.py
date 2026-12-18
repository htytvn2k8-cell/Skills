"""CLI smoke tests using the JSON fixtures."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _run(args):
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run(
        [sys.executable, "-m", "gamecheat"] + args,
        capture_output=True, text=True, env=env, cwd=str(ROOT),
    )


def test_selfcheck():
    r = _run(["selfcheck"])
    assert r.returncode == 0, r.stderr
    assert "all detectors importable" in r.stdout


def test_detect_aimbot_writes_json(tmp_path):
    out = tmp_path / "report.json"
    r = _run(["detect", "--telemetry", str(ROOT / "tests" / "fixtures" / "aimbot.json"),
              "--output", str(out)])
    assert r.returncode == 0, r.stderr
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["verdict"]["conclusion"] == "Confirmed Cheat/Exploit"
    assert data["detection"]["categories_detected"] == ["aimbot"]


def test_detect_minimal_stdout():
    r = _run(["detect", "--telemetry", str(ROOT / "tests" / "fixtures" / "minimal.json")])
    assert r.returncode == 0, r.stderr
    data = json.loads(r.stdout)
    assert data["verdict"]["conclusion"] == "Inconclusive"


def test_detect_missing_file_errors():
    r = _run(["detect", "--telemetry", "does_not_exist.json"])
    assert r.returncode != 0