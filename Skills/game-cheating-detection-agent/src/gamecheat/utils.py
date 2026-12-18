"""Small helpers shared across the engine."""
from __future__ import annotations

import hashlib
import json
import math
import re
import statistics
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, List, Sequence


def compute_hash(identifier: str) -> str:
    """Stable SHA256 of a DOI/URL (case/whitespace insensitive) for dedup."""
    return hashlib.sha256(identifier.strip().lower().encode("utf-8")).hexdigest()


def clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


def mean(values: Sequence[float]) -> float:
    return statistics.fmean(values) if values else 0.0


def stdev(values: Sequence[float]) -> float:
    return statistics.pstdev(values) if len(values) > 1 else 0.0


def angular_delta(before_deg: float, after_deg: float) -> float:
    """Smallest absolute rotation between two heading angles (degrees)."""
    diff = (after_deg - before_deg + 180.0) % 360.0 - 180.0
    return abs(diff)


def sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


def confidence_from_ratio(value: float, threshold: float, critical: float) -> float:
    """Map a metric onto a 0..1 confidence using a linear ramp between
    ``threshold`` and ``critical`` and squash with a sigmoid for stability."""
    if critical <= threshold:
        threshold, critical = min(threshold, critical), max(threshold, critical)
    if value <= threshold:
        return 0.0
    if value >= critical:
        return 1.0
    t = (value - threshold) / (critical - threshold)
    return clamp(sigmoid((t - 0.5) * 6.0))


def normalize_language(text: str) -> str:
    """Pre-flight language detection (Vietnamese vs English default)."""
    vi_chars = set("àáảãạăằắẳẵặâầấẩẫậđèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵ")
    if any(ch in vi_chars for ch in (text or "").lower()):
        return "vi"
    return "en"


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}")


def parse_date(value: str) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        try:
            return datetime.strptime(value[:10], "%Y-%m-%d")
        except ValueError:
            return None


def chunked(seq: Iterable, n: int) -> List[list]:
    out: List[list] = []
    cur: list = []
    for item in seq:
        cur.append(item)
        if len(cur) == n:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out