"""Lifecycle hooks for the agent harness.

Hooks let external code observe and react to harness/router/agent lifecycle
events without modifying the core flow. They are used for structured logging,
metrics emission, state synchronisation, cache invalidation, and event
streaming.

Design
------
* Hooks are plain callables ``(event_name, payload) -> None``.
* A :class:`HookManager` registers hooks by event name and emits events.
* Emitters swallow exceptions raised by individual hooks (a misbehaving hook
  must never break the harness) and route them to a configurable error sink.
* The manager is thread-safe.

Canonical events
----------------
``harness.pre_run``, ``harness.post_run``, ``harness.on_step``,
``harness.on_gate_fail``, ``harness.on_degradation``,
``router.plan``, ``router.pre_step``, ``router.post_step``,
``router.on_error``, ``router.complete``,
``agent.pre_run``, ``agent.post_run``, ``agent.on_error``.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from threading import RLock
from typing import Any, Callable, Dict, List, Optional

HookCallable = Callable[[str, Dict[str, Any]], None]
ErrorSink = Callable[[str, Dict[str, Any], BaseException], None]


@dataclass
class HookStats:
    calls: int = 0
    errors: int = 0
    by_event: Dict[str, int] = field(default_factory=dict)


def _default_error_sink(event: str, payload: Dict[str, Any], exc: BaseException) -> None:
    logging.getLogger("gamecheat.hooks").warning(
        "hook error on event %s: %s", event, exc, exc_info=False,
    )


class HookManager:
    """Thread-safe registry + emitter of lifecycle hooks."""

    def __init__(self, error_sink: Optional[ErrorSink] = None) -> None:
        self._hooks: Dict[str, List[HookCallable]] = {}
        self._global: List[HookCallable] = []
        self._lock = RLock()
        self._error_sink = error_sink or _default_error_sink
        self.stats = HookStats()

    # -- registration ------------------------------------------------------
    def on(self, event: str, hook: HookCallable) -> HookCallable:
        """Register ``hook`` for ``event`` (or "*" for all events). Returns hook."""
        with self._lock:
            if event == "*":
                self._global.append(hook)
            else:
                self._hooks.setdefault(event, []).append(hook)
        return hook

    def register(self, event: str, hook: HookCallable) -> HookCallable:
        return self.on(event, hook)

    def off(self, event: str, hook: HookCallable) -> None:
        with self._lock:
            bucket = self._global if event == "*" else self._hooks.get(event, [])
            if hook in bucket:
                bucket.remove(hook)

    def clear(self) -> None:
        with self._lock:
            self._hooks.clear()
            self._global.clear()

    # -- emission ----------------------------------------------------------
    def emit(self, event: str, payload: Optional[Dict[str, Any]] = None) -> None:
        """Emit ``event`` to all matching hooks; isolate per-hook failures."""
        payload = payload or {}
        with self._lock:
            hooks = list(self._hooks.get(event, [])) + list(self._global)
            self.stats.calls += 1
            self.stats.by_event[event] = self.stats.by_event.get(event, 0) + 1
        for hook in hooks:
            try:
                hook(event, payload)
            except BaseException as exc:  # noqa: BLE001 - isolated
                self.stats.errors += 1
                try:
                    self._error_sink(event, payload, exc)
                except Exception:
                    # the error sink itself failed; nothing safe to do but continue
                    pass

    # -- introspection -----------------------------------------------------
    def event_names(self) -> List[str]:
        with self._lock:
            return sorted(self._hooks)

    def hook_count(self, event: Optional[str] = None) -> int:
        with self._lock:
            if event is None:
                return sum(len(v) for v in self._hooks.values()) + len(self._global)
            return len(self._hooks.get(event, []))