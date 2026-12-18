"""Bulk telemetry ingestion + analysis.

Scans a directory for ``*.json`` telemetry files, runs the full harness over
each, and writes one report per input plus an aggregate summary. Useful for
batch review of a session export or for processing a corpus of fixtures.

Run::

    python scripts/ingest_telemetry.py --dir tests/fixtures
    python scripts/ingest_telemetry.py --dir data/sessions --out reports/
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from gamecheat.harness import Harness  # noqa: E402
from gamecheat.models import (  # noqa: E402
    AimEvent, EconomyEvent, InputEvent, InventoryItem, InventorySnapshot,
    MemorySnapshot, PositionSample, ShotSample, Telemetry,
)
from gamecheat.utils import write_json  # noqa: E402


def load_telemetry(path: Path) -> Telemetry:
    data: Dict = json.loads(path.read_text(encoding="utf-8"))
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
        shots=shots, aim_events=aim_events, inputs=inputs,
        memory_snapshots=memory, inventory_snapshots=inv_snaps,
        positions=positions, economy_events=economy,
        level_bounds=tuple(data["level_bounds"]) if data.get("level_bounds") else None,
        economy_earn_cap_per_min=data.get("economy_earn_cap_per_min"),
    )


def ingest(in_dir: Path, out_dir: Path, harness: Harness) -> List[Dict]:
    out_dir.mkdir(parents=True, exist_ok=True)
    files = sorted(in_dir.glob("*.json"))
    summary: List[Dict] = []
    for f in files:
        if f.name.lower() == "readme.json" or f.name == "README.md":
            continue
        try:
            tele = load_telemetry(f)
        except Exception as exc:  # noqa: BLE001
            summary.append({"file": f.name, "ok": False, "error": f"load: {exc}"})
            continue
        report = harness.run(tele, request_text=f"analyse {tele.player_id}")
        out_path = out_dir / (f.stem + ".report.json")
        write_json(out_path, _to_dict(report))
        summary.append({
            "file": f.name,
            "ok": True,
            "verdict": report.verdict.conclusion,
            "categories": report.detection.categories_detected,
            "gates_passed": report.all_gates_passed(),
            "report": str(out_path),
        })
    return summary


def _to_dict(report) -> Dict:
    from gamecheat.models import as_dict
    return as_dict(report)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Bulk telemetry ingestion + analysis.")
    p.add_argument("--dir", required=True, help="directory of telemetry JSON files")
    p.add_argument("--out", default="reports", help="output directory for reports")
    args = p.parse_args(argv)
    in_dir = Path(args.dir)
    if not in_dir.is_dir():
        print(f"[ingest] not a directory: {in_dir}", file=sys.stderr)
        return 2
    harness = Harness()
    summary = ingest(in_dir, Path(args.out), harness)
    write_json(Path(args.out) / "summary.json", summary)
    print(f"[ingest] processed {len(summary)} file(s); summary -> {Path(args.out)/'summary.json'}")
    for s in summary:
        if s["ok"]:
            print(f"  OK  {s['file']}: {s['verdict']} {s['categories']} gates={s['gates_passed']}")
        else:
            print(f"  FAIL {s['file']}: {s['error']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())