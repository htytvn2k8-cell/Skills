"""Context-window management and token-budgeting utilities.

The agent harness must stay within an LLM context window when one is in use and
must keep token consumption observable regardless of provider. This module
provides:

* :class:`ContextBudget` - a mutable, thread-safe-ish budget tracker with soft
  and hard limits and per-skill accounting;
* :class:`ContextWindow` - a rolling store of recent context fragments that
  evicts the oldest/lowest-priority entries when the budget is exceeded;
* :func:`estimate_tokens` - a deterministic, dependency-free token estimator
  (word + punctuation heuristic, calibrated ~3.6 chars/token for English and a
  slightly higher factor for Vietnamese diacritics).

These are *estimation* utilities, not a binding contract with any model: the
goal is to prevent runaway context growth and to make token cost observable in
CI, not to match a specific tokenizer bit-for-bit.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from threading import RLock
from typing import Any, Dict, List, Optional, Tuple


# --------------------------------------------------------------------------- #
# Token estimation
# --------------------------------------------------------------------------- #
_WORD_RE = re.compile(r"\w+", re.UNICODE)
_PUNCT_RE = re.compile(r"[^\w\s]", re.UNICODE)


def estimate_tokens(text: str, chars_per_token: float = 3.6) -> int:
    """Estimate the token count of ``text``.

    Uses a length-based heuristic cross-checked against a word/punctuation count
    and takes the larger estimate, which is the conservative (safer) choice for
    budget enforcement.
    """
    if not text:
        return 0
    chars = len(text)
    words = len(_WORD_RE.findall(text))
    punct = len(_PUNCT_RE.findall(text))
    by_len = chars / max(chars_per_token, 0.1)
    by_words = words + punct  # ~1 token per word + 1 per punctuation cluster
    return max(int(by_len + 0.5), int(by_words + 0.5))


def estimate_object_tokens(obj: Any) -> int:
    """Estimate tokens for a JSON-serialisable object by serialising it."""
    import json
    try:
        text = json.dumps(obj, ensure_ascii=False, default=str)
    except (TypeError, ValueError):
        text = str(obj)
    return estimate_tokens(text)


# --------------------------------------------------------------------------- #
# Context budget
# --------------------------------------------------------------------------- #
@dataclass
class ContextBudget:
    """A mutable token budget with soft + hard limits and per-skill accounting.

    The harness checks :meth:`would_exceed` before adding large fragments and
    calls :meth:`spend` to record usage. Exceeding ``soft_limit`` triggers a
    compaction hint; exceeding ``hard_limit`` is a hard stop that callers must
    respect by truncating or summarising.
    """

    soft_limit: int = 30_000
    hard_limit: int = 32_000
    used: int = 0
    by_skill: Dict[str, int] = field(default_factory=dict)
    _lock: RLock = field(default_factory=RLock, repr=False, compare=False)

    def spend(self, tokens: int, skill: str = "") -> int:
        with self._lock:
            self.used += max(0, int(tokens))
            if skill:
                self.by_skill[skill] = self.by_skill.get(skill, 0) + max(0, int(tokens))
            return self.used

    def would_exceed(self, tokens: int) -> bool:
        with self._lock:
            return (self.used + max(0, int(tokens))) > self.hard_limit

    def remaining(self) -> int:
        with self._lock:
            return max(0, self.hard_limit - self.used)

    def reset(self) -> None:
        with self._lock:
            self.used = 0
            self.by_skill.clear()

    def summary(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "used": self.used,
                "soft_limit": self.soft_limit,
                "hard_limit": self.hard_limit,
                "remaining": max(0, self.hard_limit - self.used),
                "by_skill": dict(self.by_skill),
            }


# --------------------------------------------------------------------------- #
# Rolling context window
# --------------------------------------------------------------------------- #
@dataclass
class _Fragment:
    key: str
    text: str
    tokens: int
    priority: int  # higher == keep longer
    skill: str = ""


class ContextWindow:
    """A priority-aware rolling context store that respects a budget.

    When adding a fragment would exceed the budget, the window evicts the
    lowest-priority, oldest fragments first until it fits (or the new fragment
    is rejected if it alone exceeds the budget).
    """

    def __init__(self, budget: Optional[ContextBudget] = None) -> None:
        self.budget = budget or ContextBudget()
        self._fragments: List[_Fragment] = []
        self._index: Dict[str, _Fragment] = {}
        self._lock = RLock()
        self._seq = 0

    def add(self, key: str, text: str, priority: int = 0, skill: str = "") -> bool:
        tokens = estimate_tokens(text)
        with self._lock:
            if tokens > self.budget.hard_limit:
                return False  # fragment alone exceeds the whole window
            # replace existing key
            if key in self._index:
                self._remove_locked(key)
            self._seq += 1
            frag = _Fragment(key=key, text=text, tokens=tokens,
                              priority=priority, skill=skill)
            frag.__dict__["_seq"] = self._seq  # stable ordering tiebreaker
            self._fragments.append(frag)
            self._index[key] = frag
            self.budget.spend(tokens, skill)
            self._compact_locked()
            return True

    def get(self, key: str) -> Optional[str]:
        with self._lock:
            frag = self._index.get(key)
            return frag.text if frag else None

    def all_text(self) -> str:
        with self._lock:
            return "\n".join(f.text for f in sorted(self._fragments, key=lambda f: f._seq))

    def tokens(self) -> int:
        with self._lock:
            return sum(f.tokens for f in self._fragments)

    def keys(self) -> List[str]:
        with self._lock:
            return [f.key for f in sorted(self._fragments, key=lambda f: f._seq)]

    def clear(self) -> None:
        with self._lock:
            self._fragments.clear()
            self._index.clear()

    def _remove_locked(self, key: str) -> None:
        frag = self._index.pop(key, None)
        if frag:
            try:
                self._fragments.remove(frag)
            except ValueError:
                pass

    def _compact_locked(self) -> None:
        """Evict low-priority fragments until within the hard limit."""
        while sum(f.tokens for f in self._fragments) > self.budget.hard_limit and self._fragments:
            # lowest priority first, then oldest (lowest _seq)
            victim = min(self._fragments, key=lambda f: (f.priority, getattr(f, "_seq", 0)))
            self._remove_locked(victim.key)