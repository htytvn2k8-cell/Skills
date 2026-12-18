"""Command-line interface for the game-cheating-exploit-detection engine.

Examples
--------
Run a full analysis on a telemetry JSON file::

    python -m gamecheat detect --telemetry tests/fixtures/aimbot_fixture.json

Dry check that every detector is importable and the knowledge brain parses::

    python -m gamecheat selfcheck
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

from .config import DEFAULT_THRESHOLDS, Thresholds
from .harness import Harness
from .models import (
    AimEvent, EconomyEvent, InputEvent, InventoryItem, InventorySnapshot,
    MemorySnapshot, PositionSample, ShotSample, Telemetry,
)
from .utils import write_json


def _load_telemetry(path: Path) -> Telemetry:
    data: Dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    shots = [ShotSample(**s) for s in data.get("shots", [])]
    aim_events = [AimEvent(**a) for a in data.get("aim_events", [])]
    inputs = [InputEvent(**i) for i in data.get("inputs", [])]
    memory = [MemorySnapshot(**m) for m in data.get("memory_snapshots", [])]
    inv_snaps = [
        InventorySnapshot(
            timestamp_ms=i.get("timestamp_ms", 0),
            items=[InventoryItem(**it) for it in i.get("items", [])],
        ) for i in data.get("inventory_snapshots", [])
    ]
    positions = [PositionSample(**p) for p in data.get("positions", [])]
    economy = [EconomyEvent(**e) for e in data.get("economy_events", [])]
    return Telemetry(
        player_id=data["player_id"],
        game_id=data.get("game_id", "unknown"),
        session_start_ms=data.get("session_start_ms", 0),
        shots=shots,
        aim_events=aim_events,
        inputs=inputs,
        memory_snapshots=memory,
        inventory_snapshots=inv_snaps,
        positions=positions,
        economy_events=economy,
        level_bounds=tuple(data["level_bounds"]) if data.get("level_bounds") else None,
        economy_earn_cap_per_min=data.get("economy_earn_cap_per_min"),
    )


def _report_to_dict(report) -> Dict[str, Any]:
    from .models import as_dict
    return as_dict(report)


def cmd_detect(args: argparse.Namespace) -> int:
    tele = _load_telemetry(Path(args.telemetry))
    harness = Harness()
    report = harness.run(tele, request_text=args.query or tele.player_id)
    payload = _report_to_dict(report)
    if args.output:
        write_json(Path(args.output), payload)
        print(f"report written to {args.output}")
    else:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    failed = harness.failed_gates(report)
    if failed:
        print(f"[WARN] failed gates: {', '.join(failed)}", file=sys.stderr)
    return 0 if report.verdict.conclusion_is_valid() else 1


def cmd_selfcheck(args: argparse.Namespace) -> int:
    from .detectors import (AimbotDetector, ExploitDetector, MacroDetector,
                            MemoryIntegrityDetector, WallhackDetector)
    from .knowledge import KnowledgeBrain
    issues: List[str] = []
    for cls in (AimbotDetector, WallhackDetector, MacroDetector, MemoryIntegrityDetector, ExploitDetector):
        _ = cls()
    brain = KnowledgeBrain()
    if not brain.exists():
        issues.append("SECOND-KNOWLEDGE-BRAIN.md not found")
    else:
        cits = brain.load_citations()
        if not cits:
            issues.append("knowledge brain parsed but no citations extracted")
    if issues:
        for i in issues:
            print(f"[FAIL] {i}")
        return 1
    print("[OK] all detectors importable; knowledge brain parses")
    return 0


def cmd_orchestrate(args: argparse.Namespace) -> int:
    """Run the flexible agent architecture (router + agents + hooks + budget)."""
    from .orchestrator import Orchestrator
    tele = _load_telemetry(Path(args.telemetry))
    orch = Orchestrator()
    report = orch.run(tele, request_text=args.query or tele.player_id)
    payload = _report_to_dict(report)
    if args.output:
        write_json(Path(args.output), payload)
        print(f"report written to {args.output}")
    else:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    failed = [g.gate_id for g in report.gates if not g.passed]
    if failed:
        print(f"[WARN] failed gates: {', '.join(failed)}", file=sys.stderr)
    return 0 if report.verdict.conclusion_is_valid() else 1


def cmd_list_skills(args: argparse.Namespace) -> int:
    """List registered skills and tools (registry introspection)."""
    from .skills import register_builtin_skills
    from .tools import register_builtin_tools
    reg = register_builtin_skills()
    treg = register_builtin_tools()
    print("skills:")
    for s in reg.all():
        print(f"  [{s.step}] {s.name} - {s.description}")
    print("tools:")
    for t in treg.all():
        print(f"  {t.name} - {t.description}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="gamecheat", description="Game anti-cheat & exploit detection engine")
    sub = p.add_subparsers(dest="command", required=True)
    d = sub.add_parser("detect", help="Run full analysis on a telemetry JSON file")
    d.add_argument("--telemetry", required=True, help="path to telemetry JSON")
    d.add_argument("--query", default="", help="natural-language request text (for language detection / scope hints)")
    d.add_argument("--output", default="", help="write JSON report to this path")
    d.set_defaults(func=cmd_detect)
    s = sub.add_parser("selfcheck", help="Verify detectors import and the knowledge brain parses")
    s.set_defaults(func=cmd_selfcheck)
    o = sub.add_parser("orchestrate", help="Run the flexible agent architecture (router + agents + hooks)")
    o.add_argument("--telemetry", required=True, help="path to telemetry JSON")
    o.add_argument("--query", default="", help="natural-language request text")
    o.add_argument("--output", default="", help="write JSON report to this path")
    o.set_defaults(func=cmd_orchestrate)
    ls = sub.add_parser("list-skills", help="List registered skills and tools")
    ls.set_defaults(func=cmd_list_skills)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())