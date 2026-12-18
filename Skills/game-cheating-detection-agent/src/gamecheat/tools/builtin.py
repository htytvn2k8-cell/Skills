"""Built-in tools: real, schema-validated, executable handlers.

These tools wrap the deterministic engine capabilities so agents and the router
can call them by name with validated arguments. They are intentionally
network-free and side-effect-bounded so the agent harness stays deterministic
and testable in CI. Tools that would normally hit the network (websearch,
webfetch) are provided as a thin interface here; the live implementations live
in the ``tools/`` directory scripts and are injected at runtime in production.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..config import BRAIN_PATH, DEFAULT_THRESHOLDS, ROOT_DIR
from ..harness import Harness
from ..knowledge import KnowledgeBrain
from ..models import (
    AimEvent, EconomyEvent, InputEvent, InventoryItem, InventorySnapshot,
    MemorySnapshot, PositionSample, ShotSample, Telemetry, as_dict,
)
from .base import Tool, ToolRegistry


# --------------------------------------------------------------------------- #
# Telemetry loader
# --------------------------------------------------------------------------- #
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
        shots=shots, aim_events=aim_events, inputs=inputs,
        memory_snapshots=memory, inventory_snapshots=inv_snaps,
        positions=positions, economy_events=economy,
        level_bounds=tuple(data["level_bounds"]) if data.get("level_bounds") else None,
        economy_earn_cap_per_min=data.get("economy_earn_cap_per_min"),
    )


def _telemetry_loader_handler(args: Dict[str, Any]) -> Dict[str, Any]:
    path = Path(args["path"])
    if not path.is_absolute():
        path = (ROOT_DIR / path).resolve()
    tele = _load_telemetry(path)
    d = as_dict(tele)
    # level_bounds is a tuple -> list for JSON safety
    if d.get("level_bounds") is not None and not isinstance(d["level_bounds"], list):
        d["level_bounds"] = list(d["level_bounds"])
    return d


TelemetryLoaderTool = Tool(
    name="telemetry_loader",
    description="Load and validate a telemetry JSON file into a normalised dict.",
    handler=_telemetry_loader_handler,
    parameters_schema={
        "type": "object",
        "properties": {"path": {"type": "string"}},
        "required": ["path"],
    },
    result_schema={
        "type": "object",
        "properties": {
            "player_id": {"type": "string"},
            "game_id": {"type": "string"},
            "session_start_ms": {"type": "integer"},
        },
        "required": ["player_id"],
    },
)


# --------------------------------------------------------------------------- #
# Knowledge brain reader
# --------------------------------------------------------------------------- #
def _knowledge_brain_reader_handler(args: Dict[str, Any]) -> Dict[str, Any]:
    keywords = args.get("keywords", []) or []
    path = Path(args["path"]) if args.get("path") else BRAIN_PATH
    brain = KnowledgeBrain(path)
    result = brain.query(keywords)
    return as_dict(result)


KnowledgeBrainReaderTool = Tool(
    name="knowledge_brain_reader",
    description="Query SECOND-KNOWLEDGE-BRAIN.md for tiered citations and gaps.",
    handler=_knowledge_brain_reader_handler,
    parameters_schema={
        "type": "object",
        "properties": {
            "keywords": {"type": "array", "items": {"type": "string"}},
            "path": {"type": "string"},
        },
    },
    result_schema={
        "type": "object",
        "properties": {
            "citations": {"type": "array"},
            "gaps": {"type": "array", "items": {"type": "string"}},
            "coverage": {"type": "string", "enum": ["Strong", "Moderate", "Weak"]},
        },
        "required": ["coverage"],
    },
)


# --------------------------------------------------------------------------- #
# Gate runner
# --------------------------------------------------------------------------- #
def _gate_runner_handler(args: Dict[str, Any]) -> Dict[str, Any]:
    report = args.get("report")
    if report is None:
        raise ValueError("report is required")
    from ..quality_gates import run_gates
    gates = run_gates(report)
    return {
        "all_passed": all(g.passed for g in gates),
        "gates": [
            {"gate_id": g.gate_id, "passed": g.passed, "message": g.message}
            for g in gates
        ],
        "failed": [g.gate_id for g in gates if not g.passed],
    }


GateRunnerTool = Tool(
    name="gate_runner",
    description="Run the U1-U6 + G1-G4 + ADV quality gates over a HarnessReport.",
    handler=_gate_runner_handler,
    parameters_schema={
        "type": "object",
        "properties": {"report": {"type": "object"}},
        "required": ["report"],
    },
    result_schema={
        "type": "object",
        "properties": {
            "all_passed": {"type": "boolean"},
            "gates": {"type": "array"},
            "failed": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["all_passed", "failed"],
    },
)


# --------------------------------------------------------------------------- #
# Report writer
# --------------------------------------------------------------------------- #
def _report_writer_handler(args: Dict[str, Any]) -> Dict[str, Any]:
    payload = args["payload"]
    path = Path(args["path"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"written": True, "path": str(path), "bytes": path.stat().st_size}


ReportWriterTool = Tool(
    name="report_writer",
    description="Write a JSON report payload to a file path.",
    handler=_report_writer_handler,
    parameters_schema={
        "type": "object",
        "properties": {
            "payload": {"type": "object"},
            "path": {"type": "string"},
        },
        "required": ["payload", "path"],
    },
    result_schema={
        "type": "object",
        "properties": {
            "written": {"type": "boolean"},
            "path": {"type": "string"},
            "bytes": {"type": "integer"},
        },
        "required": ["written", "path"],
    },
    dangerous=True,
)


# --------------------------------------------------------------------------- #
# Registry helpers
# --------------------------------------------------------------------------- #
_BUILTIN_TOOLS: List[Tool] = [
    TelemetryLoaderTool,
    KnowledgeBrainReaderTool,
    GateRunnerTool,
    ReportWriterTool,
]


def builtin_tools() -> List[Tool]:
    return list(_BUILTIN_TOOLS)


def register_builtin_tools(registry: Optional[ToolRegistry] = None) -> ToolRegistry:
    reg = registry or ToolRegistry()
    existing = set(reg.names())
    for tool in _BUILTIN_TOOLS:
        if tool.name not in existing:
            reg.register(tool)
    return reg