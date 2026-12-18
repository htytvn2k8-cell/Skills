"""Knowledge brain reader (Step 4) - parse SECOND-KNOWLEDGE-BRAIN.md, surface
tiered citations relevant to the analysis keywords, and flag gaps for the crawl
pipeline.  Pure parsing, no network.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import List, Optional, Sequence

from .config import BRAIN_PATH, EVIDENCE_TIERS
from .models import KnowledgeCitation, KnowledgeResult


# Accept either "Tier 2" or a bare "2" in the tier column.
_PAPER_ROW = re.compile(
    r"\|\s*(?P<title>[^|]+?)\s*\|\s*(?P<authors>[^|]+?)\s*\|\s*(?P<year>\d{4})\s*\|"
    r"\s*(?P<venue>[^|]+?)\s*\|\s*(?P<doi>[^|]+?)\s*\|\s*(?:Tier\s*)?(?P<tier>[1-4])\s*\|",
    re.IGNORECASE,
)


def _relevance(text: str, keywords: Sequence[str]) -> str:
    low = (text or "").lower()
    hits = sum(1 for kw in keywords if kw.lower() in low)
    if hits >= 3:
        return "H"
    if hits >= 1:
        return "M"
    return "L"


class KnowledgeBrain:
    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = path or BRAIN_PATH

    def exists(self) -> bool:
        return self.path.exists()

    def load_citations(self) -> List[KnowledgeCitation]:
        if not self.exists():
            return []
        text = self.path.read_text(encoding="utf-8")
        out: List[KnowledgeCitation] = []
        for m in _PAPER_ROW.finditer(text):
            tier = f"Tier {m.group('tier')}"
            if tier not in EVIDENCE_TIERS:
                continue
            out.append(
                KnowledgeCitation(
                    authors=m.group("authors").strip(),
                    year=int(m.group("year")),
                    title=m.group("title").strip(),
                    venue=m.group("venue").strip(),
                    doi_or_url=m.group("doi").strip(),
                    tier=tier,
                    relevance="M",
                    key_finding="",
                )
            )
        return out

    def query(self, keywords: Sequence[str]) -> KnowledgeResult:
        citations = self.load_citations()
        if not citations:
            return KnowledgeResult(
                citations=[],
                gaps=[f"No knowledge-base entries found for {', '.join(keywords)}; queue crawl."],
                coverage="Weak",
            )
        ranked: List[KnowledgeCitation] = []
        for c in citations:
            text = f"{c.title} {c.venue} {c.authors}"
            c.relevance = _relevance(text, keywords)
            ranked.append(c)
        ranked.sort(key=lambda c: (c.relevance == "H", c.relevance == "M"), reverse=True)
        top = ranked[:5]
        gaps = []
        if all(c.relevance == "L" for c in top):
            gaps.append("Low keyword overlap; queue targeted crawl: " + ", ".join(keywords))
        if len(citations) < 5:
            gaps.append("Knowledge base thin (<5 entries); queue broad crawl.")
        coverage = (
            "Strong" if any(c.relevance == "H" for c in top)
            else ("Moderate" if any(c.relevance == "M" for c in top) else "Weak")
        )
        return KnowledgeResult(citations=top, gaps=gaps, coverage=coverage)