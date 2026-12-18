"""Wallhack / ESP detection — aim directed at entities outside line of sight.

Signals:
* Pre-aim ratio: the fraction of aim events that begin targeting an entity
  *before* the entity enters line of sight (the player "knows" where an unseen
  opponent is).
* Wall tracking duration: total time an aim vector follows an entity while
  ``line_of_sight`` is False.
"""
from __future__ import annotations

from typing import List

from ..models import Finding, Telemetry
from ..utils import confidence_from_ratio
from .base import BaseDetector


class WallhackDetector(BaseDetector):
    category = "wallhack"

    def detect(self, telemetry: Telemetry) -> List[Finding]:
        events = telemetry.aim_events
        t = self.thresholds
        findings: List[Finding] = []
        if not events:
            return findings

        pre_aim = [e for e in events if not e.line_of_sight]
        pre_aim_ratio = len(pre_aim) / len(events)
        wall_track_ms = sum(e.duration_ms for e in pre_aim)
        wall_track_seconds = wall_track_ms / 1000.0

        conf = confidence_from_ratio(pre_aim_ratio, t.pre_aim_flag_ratio, t.pre_aim_flag_ratio * 2.0)
        conf = max(conf, confidence_from_ratio(wall_track_seconds, t.wall_track_flag_seconds, t.wall_track_flag_seconds * 3.0))
        if conf > 0:
            findings.append(
                Finding(
                    detector="WallhackDetector",
                    category=self.category,
                    signal="pre_aim_through_walls",
                    metric="pre_aim_ratio",
                    value=round(pre_aim_ratio, 4),
                    threshold=t.pre_aim_flag_ratio,
                    confidence=round(conf, 3),
                    evidence=[
                        f"Pre-aim ratio {pre_aim_ratio:.3f} ({len(pre_aim)}/{len(events)} events target unseen entities).",
                        f"Wall-tracking duration {wall_track_seconds:.2f} s (flag >= {t.wall_track_flag_seconds}s).",
                    ],
                    samples_used=len(events),
                    false_positive_risk=self._fp_risk(conf, len(events)),
                )
            )
        return findings