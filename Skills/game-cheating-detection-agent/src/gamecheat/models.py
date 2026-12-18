"""Data models for the detection engine.

Typed dataclasses carry evidence through the pipeline so every claim is
traceable to a concrete sample with a timestamp.  No dicts-in-dicts: the shape of
each stage's output is explicit and validated.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple


# --------------------------------------------------------------------------- #
# Stage 1 — requirements
# --------------------------------------------------------------------------- #
@dataclass
class Requirements:
    object_of_analysis: str
    scope: str = "combined"
    timeframe: str = "unspecified"
    available_inputs: List[str] = field(default_factory=list)
    target_audience: str = "analyst"
    language: str = "en"
    analysis_type: str = "combined"
    notes: str = ""

    def validate(self) -> bool:
        return bool(self.object_of_analysis and self.object_of_analysis.strip())


# --------------------------------------------------------------------------- #
# Telemetry primitives
# --------------------------------------------------------------------------- #
@dataclass
class ShotSample:
    timestamp_ms: int
    hit: bool
    headshot: bool
    target_distance_m: float
    aim_angle_before_deg: float
    aim_angle_after_deg: float
    reaction_time_ms: float


@dataclass
class AimEvent:
    timestamp_ms: int
    target_entity_id: str
    line_of_sight: bool
    aim_angle_to_target_deg: float
    duration_ms: int


@dataclass
class InputEvent:
    timestamp_ms: int
    action: str  # e.g. "fire", "jump", "ability"


@dataclass
class MemorySnapshot:
    checkpoint: str
    expected_hash: str
    actual_hash: str
    timestamp_ms: int


@dataclass
class InventoryItem:
    uid: str
    item_id: str
    quantity: int


@dataclass
class InventorySnapshot:
    timestamp_ms: int
    items: List[InventoryItem] = field(default_factory=list)


@dataclass
class PositionSample:
    timestamp_ms: int
    x: float
    y: float
    z: float


@dataclass
class EconomyEvent:
    timestamp_ms: int
    delta: int        # currency gained(+) / spent(-)
    source: str       # e.g. "quest", "trade", "drop"


@dataclass
class Telemetry:
    """A bundle of raw evidence samples for one session/player."""
    player_id: str
    game_id: str
    session_start_ms: int
    shots: List[ShotSample] = field(default_factory=list)
    aim_events: List[AimEvent] = field(default_factory=list)
    inputs: List[InputEvent] = field(default_factory=list)
    memory_snapshots: List[MemorySnapshot] = field(default_factory=list)
    inventory_snapshots: List[InventorySnapshot] = field(default_factory=list)
    positions: List[PositionSample] = field(default_factory=list)
    economy_events: List[EconomyEvent] = field(default_factory=list)
    level_bounds: Optional[Tuple[float, float, float, float, float, float]] = None
    economy_earn_cap_per_min: Optional[int] = None


# --------------------------------------------------------------------------- #
# Stage 2 — evidence
# --------------------------------------------------------------------------- #
@dataclass
class EvidenceItem:
    label: str
    value: str
    source: str
    date: str
    tier: str  # one of EVIDENCE_TIERS keys
    access_url: str = ""

    def to_dict(self) -> Dict[str, str]:
        return {
            "label": self.label,
            "value": self.value,
            "source": self.source,
            "date": self.date,
            "tier": self.tier,
            "access_url": self.access_url,
        }


@dataclass
class EvidenceBundle:
    current_data: List[EvidenceItem] = field(default_factory=list)
    authoritative_docs: List[EvidenceItem] = field(default_factory=list)
    recent_news: List[EvidenceItem] = field(default_factory=list)
    reference_benchmarks: List[EvidenceItem] = field(default_factory=list)
    limitation_flag: bool = False
    degradation_level: int = 0


# --------------------------------------------------------------------------- #
# Stage 3 — detection
# --------------------------------------------------------------------------- #
@dataclass
class Finding:
    """A single detector finding with the evidence that produced it."""
    detector: str
    category: str
    signal: str
    metric: str
    value: float
    threshold: float
    confidence: float  # 0..1
    evidence: List[str] = field(default_factory=list)  # human-readable evidence lines
    samples_used: int = 0
    false_positive_risk: str = "low"  # low | medium | high

    def passes_threshold(self) -> bool:
        return self.value >= self.threshold


@dataclass
class DetectionResult:
    player_id: str
    findings: List[Finding] = field(default_factory=list)
    categories_detected: List[str] = field(default_factory=list)
    evaluated_categories: List[str] = field(default_factory=list)
    overall_confidence: float = 0.0
    evidence_chain: List[str] = field(default_factory=list)
    false_positive_review: str = ""
    scenarios: Dict[str, str] = field(default_factory=dict)  # best/base/worst
    data_gaps: List[str] = field(default_factory=list)

    def category_confidence(self, category: str) -> float:
        confs = [f.confidence for f in self.findings if f.category == category]
        return max(confs) if confs else 0.0


# --------------------------------------------------------------------------- #
# Stage 4 — knowledge
# --------------------------------------------------------------------------- #
@dataclass
class KnowledgeCitation:
    authors: str
    year: int
    title: str
    venue: str
    doi_or_url: str
    tier: str
    relevance: str  # H | M | L
    key_finding: str = ""


@dataclass
class KnowledgeResult:
    citations: List[KnowledgeCitation] = field(default_factory=list)
    gaps: List[str] = field(default_factory=list)
    coverage: str = "Weak"  # Strong | Moderate | Weak


# --------------------------------------------------------------------------- #
# Stage 5 — verdict
# --------------------------------------------------------------------------- #
@dataclass
class KeyRisk:
    description: str
    probability: str  # low | medium | high
    impact: str       # low | medium | high


@dataclass
class Verdict:
    conclusion: str  # one of VERDICTS
    scenarios: Dict[str, str] = field(default_factory=dict)
    key_risks: List[KeyRisk] = field(default_factory=list)
    evidence_chain: List[str] = field(default_factory=list)
    remediation: List[str] = field(default_factory=list)
    disclosure: str = ""
    limitations: List[str] = field(default_factory=list)
    generated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def conclusion_is_valid(self) -> bool:
        return self.conclusion in ("Confirmed Cheat/Exploit", "Suspicious (needs review)", "No Evidence", "Inconclusive")


# --------------------------------------------------------------------------- #
# Quality gates
# --------------------------------------------------------------------------- #
@dataclass
class GateResult:
    gate_id: str
    passed: bool
    message: str
    auto_fix_applied: bool = False
    retries: int = 0


@dataclass
class HarnessReport:
    """Full end-to-end report emitted by the harness."""
    requirements: Requirements
    evidence: EvidenceBundle
    detection: DetectionResult
    knowledge: KnowledgeResult
    verdict: Verdict
    gates: List[GateResult] = field(default_factory=list)
    degradation_level: int = 0
    language: str = "en"
    version: str = "1.2.0"
    generated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def all_gates_passed(self) -> bool:
        return all(g.passed for g in self.gates)

    def failed_gates(self) -> List[GateResult]:
        return [g for g in self.gates if not g.passed]


def as_dict(obj: Any) -> Any:
    """Recursively convert a dataclass tree into JSON-safe dicts/lists."""
    import dataclasses
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return {k: as_dict(v) for k, v in dataclasses.asdict(obj).items()}
    if isinstance(obj, list):
        return [as_dict(v) for v in obj]
    if isinstance(obj, tuple):
        return [as_dict(v) for v in obj]
    if isinstance(obj, dict):
        return {k: as_dict(v) for k, v in obj.items()}
    return obj