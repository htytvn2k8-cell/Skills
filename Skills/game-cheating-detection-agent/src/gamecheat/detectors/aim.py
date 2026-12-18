"""Aimbot detection - behavioural aim statistics.

Signals:
* Headshot rate above the calibrated flag/critical thresholds.
* Reaction time below inhuman thresholds, and *too consistent* (low std) which
  is the classic scripted-input signature.
* Single-frame "snap" rotations larger than the snap critical angle (the
  classic aimbot flick).

Each signal contributes confidence via a sigmoid ramp between flag and
critical; the detector takes the max signal confidence as the finding
confidence so the evidence chain stays conservative.
"""
from __future__ import annotations

from typing import List

from ..models import Finding, Telemetry
from ..utils import angular_delta, confidence_from_ratio, mean, stdev
from .base import BaseDetector


class AimbotDetector(BaseDetector):
    category = "aimbot"

    def detect(self, telemetry: Telemetry) -> List[Finding]:
        shots = telemetry.shots
        t = self.thresholds
        findings: List[Finding] = []
        if len(shots) < t.min_shots_for_stats:
            return [
                Finding(
                    detector="AimbotDetector",
                    category=self.category,
                    signal="insufficient_samples",
                    metric="shot_count",
                    value=float(len(shots)),
                    threshold=float(t.min_shots_for_stats),
                    confidence=0.0,
                    evidence=[
                        f"Only {len(shots)} shots recorded; need >= {t.min_shots_for_stats} for stable aim statistics."
                    ],
                    samples_used=len(shots),
                    false_positive_risk="high",
                )
            ]

        hits = [s for s in shots if s.hit]
        headshots = [s for s in hits if s.headshot]
        headshot_rate = len(headshots) / max(len(hits), 1)
        reaction_times = [s.reaction_time_ms for s in shots if s.reaction_time_ms > 0]
        snaps = [angular_delta(s.aim_angle_before_deg, s.aim_angle_after_deg) for s in shots]
        snap_count_critical = sum(1 for d in snaps if d >= t.snap_angle_critical_deg)

        # Headshot finding
        hs_conf = confidence_from_ratio(headshot_rate, t.headshot_rate_flag, t.headshot_rate_critical)
        if hs_conf > 0:
            findings.append(
                Finding(
                    detector="AimbotDetector",
                    category=self.category,
                    signal="elevated_headshot_rate",
                    metric="headshot_rate",
                    value=round(headshot_rate, 4),
                    threshold=t.headshot_rate_flag,
                    confidence=round(hs_conf, 3),
                    evidence=[
                        f"Headshot rate {headshot_rate:.3f} over {len(hits)} hits "
                        f"(flag >= {t.headshot_rate_flag}, critical >= {t.headshot_rate_critical})."
                    ],
                    samples_used=len(hits),
                    false_positive_risk=self._fp_risk(hs_conf, len(hits)),
                )
            )

        # Reaction time finding
        if reaction_times:
            rt_mean = mean(reaction_times)
            rt_std = stdev(reaction_times)
            rt_conf = confidence_from_ratio(t.reaction_time_flag_ms - rt_mean, 0.0, t.reaction_time_flag_ms - t.reaction_time_critical_ms)
            std_conf = confidence_from_ratio(t.reaction_time_std_critical_ms - rt_std, 0.0, t.reaction_time_std_critical_ms)
            rt_conf = max(rt_conf, std_conf)
            if rt_conf > 0:
                findings.append(
                    Finding(
                        detector="AimbotDetector",
                        category=self.category,
                        signal="abnormal_reaction_time",
                        metric="reaction_time_mean_ms",
                        value=round(rt_mean, 2),
                        threshold=t.reaction_time_flag_ms,
                        confidence=round(rt_conf, 3),
                        evidence=[
                            f"Mean reaction time {rt_mean:.1f} ms (flag <= {t.reaction_time_flag_ms}, critical <= {t.reaction_time_critical_ms}).",
                            f"Reaction time std {rt_std:.1f} ms (scripted signature threshold <= {t.reaction_time_std_critical_ms}).",
                        ],
                        samples_used=len(reaction_times),
                        false_positive_risk=self._fp_risk(rt_conf, len(reaction_times)),
                    )
                )

        # Snap finding
        if snaps:
            snap_conf = confidence_from_ratio(float(snap_count_critical), 0.0, max(5.0, len(snaps) * 0.2))
            if snap_conf > 0:
                findings.append(
                    Finding(
                        detector="AimbotDetector",
                        category=self.category,
                        signal="single_frame_snap",
                        metric="snap_count_critical",
                        value=float(snap_count_critical),
                        threshold=max(5.0, len(snaps) * 0.2),
                        confidence=round(snap_conf, 3),
                        evidence=[
                            f"{snap_count_critical} single-frame rotations >= {t.snap_angle_critical_deg} deg "
                            f"over {len(snaps)} shots.",
                        ],
                        samples_used=len(snaps),
                        false_positive_risk=self._fp_risk(snap_conf, len(snaps)),
                    )
                )

        return findings