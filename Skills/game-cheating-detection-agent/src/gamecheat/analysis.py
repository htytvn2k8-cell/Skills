"""Core analysis (Step 3) - orchestrate the detectors and aggregate findings
into a DetectionResult with an evidence chain and false-positive review.
"""
from __future__ import annotations

from typing import List, Optional, Sequence

from .config import CHEAT_CATEGORIES, CATEGORY_TO_DETECTOR, Thresholds
from .detectors import (
    AimbotDetector,
    ExploitDetector,
    MacroDetector,
    MemoryIntegrityDetector,
    WallhackDetector,
)
from .models import DetectionResult, Finding, Telemetry


_DETECTOR_REGISTRY = {
    "AimbotDetector": AimbotDetector,
    "WallhackDetector": WallhackDetector,
    "MacroDetector": MacroDetector,
    "MemoryIntegrityDetector": MemoryIntegrityDetector,
    "ExploitDetector": ExploitDetector,
}


class CoreAnalysis:
    def __init__(self, thresholds: Optional[Thresholds] = None) -> None:
        self.thresholds = thresholds or Thresholds()
        self.detectors = {
            name: cls(self.thresholds) for name, cls in _DETECTOR_REGISTRY.items()
        }

    def analyse(
        self,
        telemetry: Telemetry,
        scope: Sequence[str] = CHEAT_CATEGORIES,
    ) -> DetectionResult:
        scope_set = set(scope) & set(CHEAT_CATEGORIES)
        raw: List[Finding] = []
        for category in scope_set:
            detector_name = CATEGORY_TO_DETECTOR.get(category)
            if not detector_name:
                continue
            detector = self.detectors[detector_name]
            raw.extend(detector.detect(telemetry))

        # Only confidence>0 findings are actionable cheat signals.  Zero-confidence
        # informational findings (e.g. "insufficient samples") are recorded as data
        # gaps instead, so they do not inflate the finding count or the FP gate.
        actionable = [f for f in raw if f.confidence > 0.0]
        categories_detected = sorted({f.category for f in actionable})
        evaluated_categories = sorted(self._evaluated_categories(telemetry, scope_set))
        overall_confidence = max((f.confidence for f in actionable), default=0.0)

        evidence_chain = self._build_evidence_chain(actionable)
        fp_review = self._false_positive_review(actionable)
        scenarios = self._scenarios(actionable, telemetry)
        gaps = self._data_gaps(telemetry, scope_set)
        # Surface zero-confidence informational signals as explicit data gaps.
        for f in raw:
            if f.confidence == 0.0 and f.signal == "insufficient_samples":
                gaps.append(f"{f.category}: {f.evidence[0] if f.evidence else 'insufficient samples'}")

        return DetectionResult(
            player_id=telemetry.player_id,
            findings=actionable,
            categories_detected=categories_detected,
            evaluated_categories=evaluated_categories,
            overall_confidence=round(overall_confidence, 3),
            evidence_chain=evidence_chain,
            false_positive_review=fp_review,
            scenarios=scenarios,
            data_gaps=gaps,
        )

    def _evaluated_categories(self, telemetry: Telemetry, scope: set) -> set:
        t = self.thresholds
        evaluated = set()
        if 'aimbot' in scope and len(telemetry.shots) >= t.min_shots_for_stats:
            evaluated.add('aimbot')
        if 'wallhack' in scope and telemetry.aim_events:
            evaluated.add('wallhack')
        if 'macro' in scope and len(telemetry.inputs) >= t.min_inputs_for_stats:
            evaluated.add('macro')
        if 'memory' in scope and telemetry.memory_snapshots:
            evaluated.add('memory')
        if 'exploit' in scope:
            if telemetry.inventory_snapshots or (telemetry.positions and telemetry.level_bounds) or (telemetry.economy_events and telemetry.economy_earn_cap_per_min):
                evaluated.add('exploit')
        return evaluated

    @staticmethod
    def _build_evidence_chain(findings: Sequence[Finding]) -> List[str]:
        chain: List[str] = []
        for f in findings:
            chain.append(
                f"[{f.category}] {f.signal}: {f.metric}={f.value} "
                f"(threshold {f.threshold}, confidence {f.confidence:.2f}, "
                f"samples {f.samples_used}, FP risk {f.false_positive_risk})."
            )
            chain.extend(f"    - {line}" for line in f.evidence)
        return chain

    @staticmethod
    def _false_positive_review(findings: Sequence[Finding]) -> str:
        if not findings:
            return "No actionable findings; no human-review queue required."
        high_fp = [f for f in findings if f.false_positive_risk == "high"]
        if high_fp:
            names = ", ".join(sorted({f.detector for f in high_fp}))
            return (
                f"Findings from {names} carry HIGH false-positive risk (low sample counts "
                "or borderline signals). Route these to the human-review queue before "
                "any enforcement action; require corroborating signal from a second "
                "detector or replay review."
            )
        med_fp = [f for f in findings if f.false_positive_risk == "medium"]
        if med_fp:
            return "Medium FP risk findings: confirm via replay before enforcement."
        return "All findings carry low FP risk; confidence supported by adequate samples."

    @staticmethod
    def _scenarios(findings: Sequence[Finding], telemetry: Telemetry) -> dict:
        best = "No cheats detected across all invariants." if not findings else "All flagged signals are benign noise."
        base = "Insufficient corroborating evidence; monitor only." if findings else "Continue monitoring."
        worst = "Confirmed violation; escalate to enforcement + replay review." if findings else "No exploitation."
        if findings:
            top = max(findings, key=lambda f: f.confidence)
            best = f"{top.detector} signal at/above threshold; likely benign given sample size."
            base = f"{top.detector} signal confirmed; recommend replay review before action."
            worst = f"Multiple detectors corroborate {top.category}; enforce + appeal path."
        return {"best": best, "base": base, "worst": worst}

    @staticmethod
    def _data_gaps(telemetry: Telemetry, scope: set) -> List[str]:
        gaps: List[str] = []
        if "aimbot" in scope and len(telemetry.shots) < 50:
            gaps.append("aimbot: shot sample count below stable-statistics threshold (need >= 50).")
        if "wallhack" in scope and not telemetry.aim_events:
            gaps.append("wallhack: no aim/LoS events provided; pre-aim analysis unavailable.")
        if "macro" in scope and len(telemetry.inputs) < 40:
            gaps.append("macro: input sample count below stable-statistics threshold (need >= 40).")
        if "memory" in scope and not telemetry.memory_snapshots:
            gaps.append("memory: no anti-tamper checkpoint snapshots provided.")
        if "exploit" in scope:
            if not telemetry.level_bounds and telemetry.positions:
                gaps.append("exploit: level_bounds missing; out-of-bounds check skipped.")
            if not telemetry.economy_earn_cap_per_min and telemetry.economy_events:
                gaps.append("exploit: economy earn cap missing; economy-burst check skipped.")
        return gaps