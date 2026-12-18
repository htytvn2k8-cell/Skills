"""Step 2 - evidence collector helper.  Builds an EvidenceBundle from the
telemetry metadata, the requirements scope and a baseline registry of
authoritative sources.  Live WebSearch/WebFetch are intentionally not invoked
here so the engine stays deterministic and testable; the skill harness can
pre-populate the bundle with live items before calling the engine, and the
main harness merges knowledge citations in after Step 4.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from .models import EvidenceBundle, EvidenceItem, Telemetry


def _today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


# Baseline authoritative source registry (mirrors SECOND-KNOWLEDGE-BRAIN.md s4).
_BASELINE_DOCS: List[EvidenceItem] = [
    EvidenceItem("acm_ccs", "ACM CCS Proceedings (computer & communications security)",
                 "ACM CCS", _today(), "Tier 1"),
    EvidenceItem("ieee_tifs", "IEEE Transactions on Information Forensics and Security",
                 "IEEE TIFS", _today(), "Tier 1"),
    EvidenceItem("computers_security", "Computers & Security (Elsevier)",
                 "Computers & Security", _today(), "Tier 2"),
    EvidenceItem("ieee_trans_games", "IEEE Transactions on Games", "IEEE TG", _today(), "Tier 2"),
    EvidenceItem("battleeye", "BattlEye anti-cheat vendor documentation", "BattlEye", _today(), "Tier 3"),
    EvidenceItem("esic", "Esports Integrity Commission (ESIC) fair-play guidance", "ESIC", _today(), "Tier 3"),
]


class EvidenceCollector:
    def collect(self, telemetry: Telemetry, knowledge_available: bool = True) -> EvidenceBundle:
        items_current: List[EvidenceItem] = [
            EvidenceItem(
                "session_meta",
                f"{telemetry.game_id}/{telemetry.player_id} start {telemetry.session_start_ms}ms",
                "game_telemetry", _today(), "Tier 3",
            ),
            EvidenceItem(
                "sample_counts",
                (
                    f"shots={len(telemetry.shots)} aim_events={len(telemetry.aim_events)} "
                    f"inputs={len(telemetry.inputs)} memory={len(telemetry.memory_snapshots)} "
                    f"inventory={len(telemetry.inventory_snapshots)} positions={len(telemetry.positions)} "
                    f"economy={len(telemetry.economy_events)}"
                ),
                "game_telemetry", _today(), "Tier 3",
            ),
            EvidenceItem(
                "detection_method_standard",
                "Server-authoritative validation + behavioural/statistical anomaly + memory integrity",
                "SECOND-KNOWLEDGE-BRAIN.md s1.1", _today(), "Tier 2",
            ),
        ]
        docs = list(_BASELINE_DOCS)
        return EvidenceBundle(
            current_data=items_current,
            authoritative_docs=docs,
            limitation_flag=not knowledge_available,
            degradation_level=0 if knowledge_available else 2,
        )