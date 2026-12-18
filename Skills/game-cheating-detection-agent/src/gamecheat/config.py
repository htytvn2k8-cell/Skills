"""Central configuration for the game-cheating-exploit-detection engine.

All detection thresholds, evidence tiers, verdict categories and the knowledge
crawl configuration live here so they can be tuned without touching detector
logic.  Values are calibrated against published anti-cheat research and vendor
practice; see SECOND-KNOWLEDGE-BRAIN.md for the evidence chain.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Tuple

# --------------------------------------------------------------------------- #
# Project paths
# --------------------------------------------------------------------------- #
ROOT_DIR = Path(__file__).resolve().parents[2]
BRAIN_PATH = ROOT_DIR / "SECOND-KNOWLEDGE-BRAIN.md"
LOGS_DIR = ROOT_DIR / "logs"

# --------------------------------------------------------------------------- #
# Evidence hierarchy tiers (mirrors SECOND-KNOWLEDGE-BRAIN.md section 1.2)
# --------------------------------------------------------------------------- #
EVIDENCE_TIERS: Dict[str, int] = {
    "Tier 1": 1,  # Systematic review / meta-analysis / official standard
    "Tier 2": 2,  # Peer-reviewed academic paper / RCT
    "Tier 3": 3,  # Industry report / professional association guideline
    "Tier 4": 4,  # News / blog / vendor material
}

# --------------------------------------------------------------------------- #
# Verdict categories — the advisor must emit exactly one of these
# --------------------------------------------------------------------------- #
VERDICTS: Tuple[str, ...] = (
    "Confirmed Cheat/Exploit",
    "Suspicious (needs review)",
    "No Evidence",
    "Inconclusive",
)

# --------------------------------------------------------------------------- #
# Cheat / exploit taxonomy
# --------------------------------------------------------------------------- #
CHEAT_CATEGORIES: Tuple[str, ...] = (
    "aimbot",
    "wallhack",
    "macro",
    "memory",
    "exploit",
)

EXPLOIT_KINDS: Tuple[str, ...] = ("dupe", "out_of_bounds", "economy_abuse")

# Map each cheat category to the detector that handles it.
CATEGORY_TO_DETECTOR: Dict[str, str] = {
    "aimbot": "AimbotDetector",
    "wallhack": "WallhackDetector",
    "macro": "MacroDetector",
    "memory": "MemoryIntegrityDetector",
    "exploit": "ExploitDetector",
}


@dataclass(frozen=True)
class Thresholds:
    """Anomaly thresholds for behavioural detectors.

    Calibrated so that a single threshold breach raises a *soft* signal; a
    combination of breaches raises confidence.  Thresholds are intentionally
    conservative to control false positives.
    """

    # Aimbot
    min_shots_for_stats: int = 50
    headshot_rate_flag: float = 0.70           # >= flag with enough samples
    headshot_rate_critical: float = 0.85
    reaction_time_flag_ms: float = 160.0       # below this is fast
    reaction_time_critical_ms: float = 110.0  # below this is inhuman
    reaction_time_std_critical_ms: float = 15.0  # too consistent = scripted
    snap_angle_critical_deg: float = 30.0     # single-frame rotation
    # Wallhack
    pre_aim_flag_ratio: float = 0.30           # aiming at unseen target before LoS
    wall_track_flag_seconds: float = 1.5       # tracking entity through geometry
    # Macro
    min_inputs_for_stats: int = 40
    input_cadence_std_critical_ms: float = 6.0
    # Memory
    allow_memory_mismatch: int = 0
    # Exploit
    dupe_uid_tolerance: int = 0
    economy_burst_multiple: float = 5.0        # earn rate vs cap
    # Confidence aggregation
    confidence_high: float = 0.75
    confidence_medium: float = 0.45
    confidence_low: float = 0.15


DEFAULT_THRESHOLDS = Thresholds()


# --------------------------------------------------------------------------- #
# Knowledge crawl configuration (used by tools/knowledge_updater.py)
# --------------------------------------------------------------------------- #
@dataclass
class KnowledgeConfig:
    domain: str = "Game Anti-Cheat & Exploit Detection"
    keywords: List[str] = field(default_factory=lambda: [
        "game cheat detection",
        "aimbot wallhack anomaly detection",
        "server-side anti-cheat",
        "memory integrity check",
        "game exploit dupe detection",
        "ML cheating detection",
        "behavioural biometrics games",
    ])
    arxiv_categories: List[str] = field(default_factory=lambda: ["cs.CR", "cs.LG"])
    arxiv_base: str = "https://export.arxiv.org/api/query"
    semantic_scholar_base: str = "https://api.semanticscholar.org/graph/v1/paper/search"
    rss_feeds: List[str] = field(default_factory=list)
    authoritative_docs: List[str] = field(default_factory=lambda: [
        "Proceedings of ACM CCS / USENIX Security",
        "IEEE Transactions on Information Forensics and Security",
        "Computers & Security - Elsevier",
        "IEEE Transactions on Games",
        "Entertainment Computing - Elsevier",
        "Expert Systems with Applications - Elsevier",
    ])
    scoring_weights: Dict[str, float] = field(default_factory=lambda: {
        "recency": 0.4,
        "keyword_relevance": 0.4,
        "citation_count": 0.2,
    })
    max_results_per_source: int = 10
    max_new_entries_per_run: int = 20
    request_timeout_seconds: float = 30.0
    max_retries: int = 3
    base_retry_delay_seconds: float = 2.0


KNOWLEDGE_CONFIG = KnowledgeConfig()