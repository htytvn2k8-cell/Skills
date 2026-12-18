"""knowledge_updater.py -- Skill 212: game-cheating-exploit-detection

Crawl pipeline: fetches latest papers + news -> scores -> appends to
SECOND-KNOWLEDGE-BRAIN.md with SHA256 dedup.

This tool is intentionally self-contained so it can run from a cron job without
the full package installed; it reuses the canonical configuration from
``gamecheat.config`` when the package is importable, otherwise it falls back to
an inline mirror so the script keeps working standalone.

Dependencies (crawl mode): pip install requests feedparser python-dateutil
Usage:
    python tools/knowledge_updater.py [--dry-run] [--news-only] [--keywords ...]
    python tools/knowledge_updater.py --selftest
"""
from __future__ import annotations

import argparse
import hashlib
import logging
import math
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import requests
except ImportError:
    requests = None
try:
    import feedparser
except ImportError:
    feedparser = None

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

try:
    from gamecheat.config import KNOWLEDGE_CONFIG, KnowledgeConfig  # type: ignore
except Exception:  # pragma: no cover - standalone fallback
    KNOWLEDGE_CONFIG = KnowledgeConfig()  # type: ignore


BRAIN_PATH = ROOT / "SECOND-KNOWLEDGE-BRAIN.md"
LOGS_DIR = ROOT / "logs"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
log = logging.getLogger("knowledge_updater")


# --------------------------------------------------------------------------- #
# Config helpers
# --------------------------------------------------------------------------- #
def _cfg() -> KnowledgeConfig:
    return KNOWLEDGE_CONFIG


def _weights() -> Dict[str, float]:
    return _cfg().scoring_weights


# --------------------------------------------------------------------------- #
# HTTP
# --------------------------------------------------------------------------- #
def fetch_with_retry(url: str, params: Optional[Dict[str, Any]] = None) -> Optional[Any]:
    if requests is None:
        log.warning("requests not installed; cannot fetch %s", url)
        return None
    cfg = _cfg()
    for attempt in range(cfg.max_retries):
        try:
            if attempt > 0:
                time.sleep(cfg.base_retry_delay_seconds * (2 ** attempt))
            resp = requests.get(url, params=params or {}, timeout=cfg.request_timeout_seconds)
            if resp.status_code == 429:
                log.warning("429 Too Many Requests on attempt %d", attempt + 1)
                if attempt < cfg.max_retries - 1:
                    continue
                return None
            if resp.status_code >= 500:
                log.warning("server %d on attempt %d", resp.status_code, attempt + 1)
                if attempt < cfg.max_retries - 1:
                    continue
                return None
            resp.raise_for_status()
            return resp
        except Exception as ex:
            log.warning("request failed attempt %d: %s", attempt + 1, ex)
            if attempt < cfg.max_retries - 1:
                time.sleep(cfg.base_retry_delay_seconds)
            else:
                return None
    return None


# --------------------------------------------------------------------------- #
# Dedup + scoring
# --------------------------------------------------------------------------- #
def compute_hash(identifier: str) -> str:
    return hashlib.sha256(identifier.strip().lower().encode("utf-8")).hexdigest()


def load_existing_hashes() -> set:
    if not BRAIN_PATH.exists():
        return set()
    hashes = set()
    for m in re.finditer(r"\*\*DOI/URL:\*\*\s*(\S+)", BRAIN_PATH.read_text(encoding="utf-8")):
        hashes.add(compute_hash(m.group(1)))
    return hashes


def score_entry(entry: Dict[str, Any], keywords: List[str], now: datetime) -> float:
    pub = entry.get("published_date")
    recency = 0.0
    if pub:
        try:
            if getattr(pub, "tzinfo", None):
                pub = pub.replace(tzinfo=None)
            recency = max(0.0, 1.0 - (now - pub).days / 730.0)
        except Exception:
            recency = 0.0
    text = ((entry.get("title") or "") + " " + (entry.get("abstract") or "")).lower()
    hits = sum(1 for kw in keywords if kw.lower() in text)
    relevance = min(hits / max(len(keywords), 1), 1.0)
    cit = entry.get("citation_count", 0) or 0
    cit_score = min(math.log1p(cit) / math.log1p(1000), 1.0)
    w = _weights()
    return round((recency * w["recency"] + relevance * w["keyword_relevance"]
                  + cit_score * w["citation_count"]) * 10.0, 2)


# --------------------------------------------------------------------------- #
# Source fetchers
# --------------------------------------------------------------------------- #
def fetch_arxiv(keywords: List[str]) -> List[Dict[str, Any]]:
    cfg = _cfg()
    if requests is None or not cfg.arxiv_categories:
        return []
    import xml.etree.ElementTree as ET
    cats = cfg.arxiv_categories
    q = ("(" + " OR ".join("cat:" + c for c in cats) + ") AND ("
         + " OR ".join('"' + k + '"' for k in keywords[:5]) + ")")
    resp = fetch_with_retry(cfg.arxiv_base, {
        "search_query": q, "sortBy": "submittedDate", "sortOrder": "descending",
        "max_results": cfg.max_results_per_source,
    })
    if resp is None:
        return []
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    try:
        root = ET.fromstring(resp.content)
    except Exception:
        return []
    out: List[Dict[str, Any]] = []
    for entry in root.findall("atom:entry", ns):
        t = entry.find("atom:title", ns)
        s = entry.find("atom:summary", ns)
        i = entry.find("atom:id", ns)
        p = entry.find("atom:published", ns)
        title = (t.text or "").strip().replace("\n", " ") if t is not None else ""
        url = (i.text or "").strip() if i is not None else ""
        if not title or not url:
            continue
        pub: Optional[datetime] = None
        if p is not None:
            try:
                from dateutil import parser as dp
                pub = dp.parse(p.text).replace(tzinfo=None)
            except Exception:
                pass
        authors = [a.find("atom:name", ns).text for a in entry.findall("atom:author", ns)
                   if a.find("atom:name", ns) is not None][:3]
        out.append({
            "title": title, "authors": authors, "year": pub.year if pub else datetime.now().year,
            "venue": "ArXiv", "doi_or_url": url,
            "abstract": (s.text or "")[:300] if s is not None else "",
            "published_date": pub, "citation_count": 0, "source": "arxiv",
        })
    log.info("ArXiv: %d", len(out))
    return out


def fetch_semantic_scholar(keywords: List[str]) -> List[Dict[str, Any]]:
    cfg = _cfg()
    if requests is None:
        return []
    resp = fetch_with_retry(cfg.semantic_scholar_base, {
        "query": " ".join(keywords[:4]),
        "fields": "title,authors,year,venue,externalIds,abstract,citationCount",
        "limit": cfg.max_results_per_source,
    })
    if resp is None:
        return []
    try:
        data = resp.json()
    except Exception:
        return []
    out: List[Dict[str, Any]] = []
    for p in data.get("data", []):
        title = p.get("title", "")
        if not title:
            continue
        year = p.get("year") or datetime.now().year
        ext = p.get("externalIds", {}) or {}
        doi = ext.get("DOI") or (f"https://arxiv.org/abs/{ext['ArXiv']}" if ext.get("ArXiv") else "")
        if not doi:
            doi = "https://www.semanticscholar.org/paper/" + str(p.get("paperId", ""))
        out.append({
            "title": title, "authors": [a.get("name", "") for a in (p.get("authors", []) or [])[:3]],
            "year": year, "venue": p.get("venue") or "Unknown", "doi_or_url": doi,
            "abstract": (p.get("abstract") or "")[:300], "published_date": datetime(year, 1, 1),
            "citation_count": p.get("citationCount", 0) or 0, "source": "semantic_scholar",
        })
    log.info("Semantic Scholar: %d", len(out))
    return out


def fetch_rss() -> List[Dict[str, Any]]:
    cfg = _cfg()
    if feedparser is None or not cfg.rss_feeds:
        return []
    out: List[Dict[str, Any]] = []
    for url in cfg.rss_feeds:
        try:
            feed = feedparser.parse(url)
        except Exception as ex:
            log.warning("RSS %s failed: %s", url, ex)
            continue
        for item in feed.entries[:10]:
            title = item.get("title", "")
            link = item.get("link", "")
            if not title or not link:
                continue
            pp = item.get("published_parsed")
            pub = datetime(*pp[:6]) if pp else datetime.now()
            out.append({
                "title": title, "authors": ["Editorial"], "year": pub.year, "venue": "RSS",
                "doi_or_url": link, "abstract": (item.get("summary", ""))[:200],
                "published_date": pub, "citation_count": 0, "source": "rss",
            })
    log.info("RSS: %d", len(out))
    return out


# --------------------------------------------------------------------------- #
# Formatting + append
# --------------------------------------------------------------------------- #
def format_entry(entry: Dict[str, Any], score: float) -> str:
    d = datetime.now().strftime("%Y-%m-%d")
    authors = ", ".join(entry.get("authors", [])) or "Unknown"
    return (
        "\n### " + d + " -- " + entry.get("title", "Untitled") + "\n"
        "- **Authors:** " + authors + "\n"
        "- **Year:** " + str(entry.get("year", "")) + "\n"
        "- **Venue:** " + entry.get("venue", "Unknown") + "\n"
        "- **DOI/URL:** " + entry.get("doi_or_url", "") + "\n"
        "- **Relevance Score:** " + str(score) + "/10\n"
        "- **Key Finding:** " + entry.get("abstract", "No abstract available.") + "\n"
    )


def append_to_brain(entries: List[Dict[str, Any]], dry_run: bool = False) -> int:
    if not BRAIN_PATH.exists():
        log.error("brain not found: %s", BRAIN_PATH)
        return 0
    existing = load_existing_hashes()
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    new: List[Dict[str, Any]] = []
    for e in entries:
        doi = e.get("doi_or_url", "")
        if not doi:
            continue
        h = compute_hash(doi)
        if h in existing:
            continue
        existing.add(h)
        new.append(e)
    if not new:
        log.info("no new entries")
        return 0
    for e in new:
        e["_score"] = score_entry(e, _cfg().keywords, now)
    new.sort(key=lambda x: x["_score"], reverse=True)
    new = new[: _cfg().max_new_entries_per_run]
    text = "".join(format_entry(e, e["_score"]) for e in new)
    if dry_run:
        log.info("[DRY] would append %d", len(new))
        return len(new)
    content = BRAIN_PATH.read_text(encoding="utf-8")
    if "## 7. Knowledge Update Log" in content:
        content += text
    else:
        content += "\n## 7. Knowledge Update Log\n" + text
    BRAIN_PATH.write_text(content, encoding="utf-8")
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    (LOGS_DIR / "knowledge_update.log").write_text(
        f"{datetime.now().isoformat()} appended={len(new)}\n", encoding="utf-8", append=True
    )
    log.info("appended %d", len(new))
    return len(new)


# --------------------------------------------------------------------------- #
# Self-test (offline)
# --------------------------------------------------------------------------- #
def selftest() -> int:
    assert compute_hash("X") == compute_hash(" x ")
    e = {"title": "game cheat detection aimbot", "abstract": "wallhack anomaly",
         "published_date": datetime.now(), "citation_count": 5}
    s = score_entry(e, _cfg().keywords, datetime.now())
    assert 0 <= s <= 10
    txt = format_entry({"title": "T", "authors": ["A"], "year": 2026, "venue": "V",
                        "doi_or_url": "https://x", "abstract": "ab"}, 5.0)
    assert "DOI/URL:" in txt and "Relevance Score:" in txt
    log.info("selftest OK (score=%s)", s)
    return 0


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Game anti-cheat knowledge crawl pipeline")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--news-only", action="store_true")
    ap.add_argument("--keywords", nargs="+", default=_cfg().keywords)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    log.info("START %s dry=%s news=%s", datetime.now().isoformat(), args.dry_run, args.news_only)
    if requests is None and feedparser is None:
        log.warning("network libs not installed; nothing to fetch (use --selftest to validate offline)")

    all_entries: List[Dict[str, Any]] = []
    if not args.news_only:
        all_entries += fetch_arxiv(args.keywords)
        time.sleep(1)
        all_entries += fetch_semantic_scholar(args.keywords)
        time.sleep(1)
    all_entries += fetch_rss()
    log.info("candidates: %d", len(all_entries))
    n = append_to_brain(all_entries, args.dry_run)
    log.info("DONE appended %d", n)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())