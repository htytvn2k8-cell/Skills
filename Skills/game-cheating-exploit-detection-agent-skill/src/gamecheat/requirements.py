"""Step 1 — gather requirements.  Parses a free-text request into a structured
Requirements object and validates that at least one object of analysis is set.
"""
from __future__ import annotations

import re
from typing import Dict, Optional

from .config import CHEAT_CATEGORIES
from .models import Requirements
from .utils import normalize_language


_CATEGORY_KEYWORDS = {
    "aimbot": ["aimbot", "aim bot", "snap", "triggerbot"],
    "wallhack": ["wallhack", "esp", "walls", "see through"],
    "macro": ["macro", "script", "auto-click", "autoclick"],
    "memory": ["memory", "memory edit", "cheat engine", "tamper"],
    "exploit": ["dupe", "duplicate", "out of bounds", "oob", "economy", "glitch"],
}


class RequirementsGatherer:
    def gather(self, text: str, hints: Optional[Dict[str, str]] = None) -> Requirements:
        hints = hints or {}
        lang = normalize_language(text)
        obj = hints.get("object") or self._guess_object(text)
        scope_cats = [c for c, kws in _CATEGORY_KEYWORDS.items() if any(k in text.lower() for k in kws)]
        scope = ",".join(scope_cats) if scope_cats else "combined"
        return Requirements(
            object_of_analysis=obj or "unspecified player/session",
            scope=scope,
            timeframe=hints.get("timeframe", "current session"),
            available_inputs=hints.get("available_inputs", "telemetry, logs"),
            target_audience=hints.get("target_audience", "analyst"),
            language=lang,
            analysis_type=hints.get("analysis_type", "combined"),
            notes=",".join(scope_cats) if scope_cats else "no explicit categories; full taxonomy applied",
        )

    @staticmethod
    def _guess_object(text: str) -> str:
        m = re.search(r"\bplayer[:\s]+([A-Za-z0-9_\-]+)\b", text, re.IGNORECASE)
        if m:
            return f"player {m.group(1)}"
        m = re.search(r"\bsession[:\s]+([A-Za-z0-9_\-]+)\b", text, re.IGNORECASE)
        if m:
            return f"session {m.group(1)}"
        if text.strip():
            return text.strip()[:120]
        return ""

    @staticmethod
    def validate(req: Requirements) -> bool:
        return req.validate()