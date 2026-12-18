"""Detector interface shared by all category detectors."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List

from ..models import Finding, Telemetry
from ..config import Thresholds, DEFAULT_THRESHOLDS


class BaseDetector(ABC):
    """A detector consumes a Telemetry bundle and emits zero or more Findings.

    Detectors are stateless and deterministic: the same telemetry + thresholds
    always yield the same findings, which keeps tests stable and evidence
    reproducible.
    """

    category: str = ""

    def __init__(self, thresholds: Thresholds | None = None) -> None:
        self.thresholds = thresholds or DEFAULT_THRESHOLDS

    @abstractmethod
    def detect(self, telemetry: Telemetry) -> List[Finding]:
        ...

    def _fp_risk(self, confidence: float, samples: int) -> str:
        """Heuristic false-positive risk label."""
        if samples < 20:
            return "high"
        if confidence >= 0.75:
            return "low"
        if confidence >= 0.45:
            return "medium"
        return "high"