"""Memory integrity detection — hash mismatch between expected and actual
process memory regions at anti-tamper checkpoints.

A single mismatch is treated as a critical signal because memory-region
expectations are exact; there is no "soft" ramp.
"""
from __future__ import annotations

from typing import List

from ..models import Finding, Telemetry
from .base import BaseDetector


class MemoryIntegrityDetector(BaseDetector):
    category = "memory"

    def detect(self, telemetry: Telemetry) -> List[Finding]:
        snapshots = telemetry.memory_snapshots
        t = self.thresholds
        findings: List[Finding] = []
        if not snapshots:
            return findings
        mismatches = [s for s in snapshots if s.expected_hash and s.actual_hash and s.expected_hash != s.actual_hash]
        if len(mismatches) > t.allow_memory_mismatch:
            findings.append(
                Finding(
                    detector="MemoryIntegrityDetector",
                    category=self.category,
                    signal="memory_hash_mismatch",
                    metric="mismatch_count",
                    value=float(len(mismatches)),
                    threshold=float(t.allow_memory_mismatch),
                    confidence=1.0,
                    evidence=[
                        f"{len(mismatches)} memory checkpoint hash mismatch(es) of {len(snapshots)} checkpoints:",
                        *[f"  - {m.checkpoint} @ {m.timestamp_ms}ms" for m in mismatches[:5]],
                    ],
                    samples_used=len(snapshots),
                    false_positive_risk="low",
                )
            )
        return findings