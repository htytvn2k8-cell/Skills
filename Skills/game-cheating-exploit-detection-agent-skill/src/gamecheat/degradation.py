"""Graceful degradation protocol — explicit limitation banners, never silent."""
from __future__ import annotations

from .i18n import label

LEVELS = {
    0: "All primary sources reachable; full evidenced analysis.",
    1: "Some primary sources failed; using secondary/aggregate sources; each substituted source flagged inline.",
    2: "Most live sources failed; using SECOND-KNOWLEDGE-BRAIN.md historical context; flag date.",
    3: "A required input variable missing/stale; proceeding with available variables; missing marked DATA UNAVAILABLE.",
    4: "All sources AND knowledge base failed; DATA UNAVAILABLE; no fabricated output.",
}


def limitation_banner(level: int, lang: str = "en") -> str:
    if level <= 0:
        return ""
    desc = LEVELS.get(level, LEVELS[4])
    title = label("LIMITATION NOTICE", lang)
    return (
        "---\n"
        f"WARNING: {title}\n"
        f"{desc}\n"
        "Cross-check with current data before acting on this output. Substituted/missing sources are flagged inline.\n"
        "---"
    )


def escalate(current: int, reason: str) -> int:
    """Raise the degradation level by one, capped at 4."""
    return min(4, max(current + 1, current))