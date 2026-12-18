"""Knowledge brain parsing + knowledge_updater unit tests."""
from __future__ import annotations

from pathlib import Path

from gamecheat.knowledge import KnowledgeBrain
from gamecheat.utils import compute_hash


def test_brain_loads_citations():
    brain = KnowledgeBrain()
    cits = brain.load_citations()
    assert cits, "knowledge brain must parse at least one citation"
    for c in cits:
        assert c.tier in ("Tier 1", "Tier 2", "Tier 3", "Tier 4")
        assert c.year >= 2000


def test_brain_query_returns_coverage():
    brain = KnowledgeBrain()
    res = brain.query(["game", "cheat", "detection"])
    assert res.coverage in ("Strong", "Moderate", "Weak")
    assert isinstance(res.citations, list)


def test_hash_deterministic():
    a = compute_hash("https://x.com/1")
    b = compute_hash("  HTTPS://X.com/1 ")
    assert a == b
    assert compute_hash("https://x.com/2") != a


def test_score_entry():
    import datetime
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
    import knowledge_updater as ku
    e = {
        "title": "Game Anti-Cheat & Exploit Detection",
        "abstract": "cheat detection aimbot wallhack",
        "published_date": datetime.datetime.now(),
        "citation_count": 12,
    }
    s = ku.score_entry(e, ku.KNOWLEDGE_CONFIG.keywords, datetime.datetime.now())
    assert 0 <= s <= 10


def test_format_entry():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
    import knowledge_updater as ku
    txt = ku.format_entry({
        "title": "T", "authors": ["A"], "year": 2026, "venue": "V",
        "doi_or_url": "https://x", "abstract": "ab",
    }, 5.0)
    assert "DOI/URL:" in txt and "Relevance Score:" in txt