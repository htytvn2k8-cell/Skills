"""Macro / scripted input detection — input cadence regularity.

A human player has natural jitter between repeated inputs; a macro fires on a
near-perfect clock.  We flag when the inter-arrival standard deviation across
many events is below the critical cadence threshold.
"""
from __future__ import annotations

from typing import List

from ..models import Finding, Telemetry
from ..utils import confidence_from_ratio, stdev
from .base import BaseDetector


class MacroDetector(BaseDetector):
    category = "macro"

    def detect(self, telemetry: Telemetry) -> List[Finding]:
        inputs = telemetry.inputs
        t = self.thresholds
        findings: List[Finding] = []
        if len(inputs) < t.min_inputs_for_stats:
            return findings
        deltas = [
            inputs[i].timestamp_ms - inputs[i - 1].timestamp_ms
            for i in range(1, len(inputs))
            if inputs[i].action == inputs[i - 1].action
        ]
        if len(deltas) < t.min_inputs_for_stats:
            return findings
        cadence_std = stdev([float(d) for d in deltas])
        conf = confidence_from_ratio(t.input_cadence_std_critical_ms - cadence_std, 0.0, t.input_cadence_std_critical_ms)
        if conf > 0:
            findings.append(
                Finding(
                    detector="MacroDetector",
                    category=self.category,
                    signal="scripted_input_cadence",
                    metric="input_cadence_std_ms",
                    value=round(cadence_std, 3),
                    threshold=t.input_cadence_std_critical_ms,
                    confidence=round(conf, 3),
                    evidence=[
                        f"Inter-arrival std {cadence_std:.2f} ms across {len(deltas)} same-action inputs "
                        f"(scripted threshold <= {t.input_cadence_std_critical_ms} ms).",
                    ],
                    samples_used=len(deltas),
                    false_positive_risk=self._fp_risk(conf, len(deltas)),
                )
            )
        return findings