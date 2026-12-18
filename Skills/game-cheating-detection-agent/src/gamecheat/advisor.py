"""Advisor (Step 5) — synthesise the detection result, evidence bundle and
knowledge evidence into a single risk-disclosed verdict with a full evidence
chain and recommended actions.
"""
from __future__ import annotations

from typing import List, Optional, Sequence

from .config import VERDICTS
from .models import (
    DetectionResult,
    EvidenceBundle,
    KeyRisk,
    KnowledgeResult,
    Verdict,
)


class Advisor:
    def __init__(self, confidence_high: float = 0.75, confidence_medium: float = 0.45) -> None:
        self.conf_high = confidence_high
        self.conf_med = confidence_medium

    def conclude(
        self,
        detection: DetectionResult,
        knowledge: KnowledgeResult,
        evidence: Optional[EvidenceBundle] = None,
    ) -> Verdict:
        actionable = [f for f in detection.findings if f.confidence > 0.0]
        if not actionable:
            conclusion = "No Evidence" if detection.evaluated_categories else "Inconclusive"
        else:
            # require an integrity / invariant signal (confidence 1.0) OR
            # high behavioural confidence for a Confirmed verdict.
            confirmed = any(
                f.confidence >= 1.0 and f.false_positive_risk == "low"
                for f in actionable
            ) or detection.overall_confidence >= self.conf_high
            conclusion = "Confirmed Cheat/Exploit" if confirmed else (
                "Suspicious (needs review)" if detection.overall_confidence >= self.conf_med else "No Evidence"
            )
        # Verdict sanity guard
        if conclusion not in VERDICTS:
            conclusion = "Inconclusive"

        scenarios = dict(detection.scenarios) if detection.scenarios else {
            "best": "No exploitation.", "base": "Monitor only.", "worst": "Escalate."
        }
        risks = self._key_risks(actionable, knowledge, detection)
        evidence_chain = list(detection.evidence_chain)
        for c in knowledge.citations:
            evidence_chain.append(
                f"[knowledge] {c.authors} ({c.year}). {c.title}. {c.venue}. {c.doi_or_url} [{c.tier}] rel={c.relevance}."
            )
        remediation = self._remediation(conclusion, actionable)
        disclosure = self._disclosure(conclusion, knowledge, detection)
        limitations = list(detection.data_gaps)
        if knowledge.coverage == "Weak":
            limitations.append("Knowledge base coverage weak; treat verdict as provisional.")

        return Verdict(
            conclusion=conclusion,
            scenarios=scenarios,
            key_risks=risks,
            evidence_chain=evidence_chain,
            remediation=remediation,
            disclosure=disclosure,
            limitations=limitations,
        )

    @staticmethod
    def _key_risks(findings: Sequence, knowledge: KnowledgeResult, detection: DetectionResult) -> List[KeyRisk]:
        risks: List[KeyRisk] = []
        if not findings:
            return [KeyRisk("No actionable findings; false sense of security if monitoring stops.", "low", "high")]
        top = max(findings, key=lambda f: f.confidence)
        risks.append(KeyRisk(
            f"Top signal {top.category}/{top.signal} at confidence {top.confidence:.2f}.",
            "high" if top.confidence >= 0.75 else "medium",
            "high",
        ))
        high_fp = [f for f in findings if f.false_positive_risk == "high"]
        if high_fp:
            risks.append(KeyRisk(
                f"{len(high_fp)} finding(s) carry HIGH false-positive risk; enforcement without replay review may ban legitimate players.",
                "high", "high",
            ))
        if knowledge.coverage == "Weak":
            risks.append(KeyRisk("Knowledge base coverage weak; method backing is provisional.", "medium", "medium"))
        if detection.data_gaps:
            risks.append(KeyRisk(
                f"{len(detection.data_gaps)} data gap(s) weaken confidence; gaps: "
                + "; ".join(detection.data_gaps[:2]) + ".",
                "medium", "medium",
            ))
        return risks

    @staticmethod
    def _remediation(conclusion: str, findings: Sequence) -> List[str]:
        if conclusion == "Confirmed Cheat/Exploit":
            return [
                "Enforce: suspend account pending replay review by a second analyst.",
                "Preserve full evidence chain + telemetry snapshot for the appeal process.",
                "Cross-check invariant-based findings against server authoritative logs.",
                "Update detection thresholds if false-positive root cause is found.",
            ]
        if conclusion == "Suspicious (needs review)":
            return [
                "Route to human-review queue; do NOT auto-enforce.",
                "Collect additional telemetry (>= 50 shots / >= 40 inputs) before re-running.",
                "Request replay review and corroborating signals from a second detector.",
            ]
        if conclusion == "Inconclusive":
            return [
                "Do not act; re-collect missing inputs flagged in data_gaps.",
                "Re-run analysis once minimum sample thresholds are met.",
            ]
        return [
            "Continue routine monitoring; no action required.",
            "Log the clean result for baseline calibration.",
        ]

    @staticmethod
    def _disclosure(conclusion: str, knowledge: KnowledgeResult, detection: DetectionResult) -> str:
        return (
            "DISCLOSURE: This verdict is generated by statistical and invariant-based "
            "detectors. Behavioural signals carry non-zero false-positive risk and must "
            "be corroborated before enforcement. Knowledge-base coverage is "
            f"{knowledge.coverage.lower()}. Data gaps: "
            f"{len(detection.data_gaps)}. Treat as decision-support, not as standalone proof."
        )