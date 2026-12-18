"""Sub-agent base: lifecycle-instrumented stage runner with context budgeting."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from ..context import ContextBudget
from ..hooks import HookManager
from ..models import as_dict


@dataclass
class AgentContext:
    """Inputs carried into an agent run."""

    request_text: str = ""
    telemetry: Any = None
    hints: Dict[str, Any] = field(default_factory=dict)
    language: str = ""
    scope: list = field(default_factory=list)
    prior: Dict[str, Any] = field(default_factory=dict)
    budget: ContextBudget = field(default_factory=ContextBudget)


@dataclass
class AgentResult:
    """Outputs emitted by an agent run."""

    agent: str
    ok: bool
    outputs: Any = None
    error: str = ""
    duration_ms: float = 0.0
    tokens_used: int = 0


class BaseAgent:
    """Common lifecycle for every specialised sub-agent."""

    name: str = "base"
    role: str = ""

    def __init__(self, hooks: Optional[HookManager] = None,
                  budget: Optional[ContextBudget] = None) -> None:
        self.hooks = hooks or HookManager()
        self.default_budget = budget or ContextBudget()

    def run(self, context: AgentContext) -> AgentResult:
        budget = context.budget or self.default_budget
        self.hooks.emit("agent.pre_run", {"agent": self.name, "role": self.role})
        start = time.perf_counter()
        try:
            outputs = self._execute(context, budget)
            tokens = budget.used
            result = AgentResult(
                agent=self.name, ok=True, outputs=outputs,
                duration_ms=round((time.perf_counter() - start) * 1000.0, 3),
                tokens_used=tokens,
            )
            self.hooks.emit("agent.post_run", {
                "agent": self.name, "ok": True, "duration_ms": result.duration_ms,
                "tokens": tokens,
            })
            return result
        except Exception as exc:  # noqa: BLE001 - isolated & reported
            result = AgentResult(
                agent=self.name, ok=False,
                error=f"{type(exc).__name__}: {exc}",
                duration_ms=round((time.perf_counter() - start) * 1000.0, 3),
            )
            self.hooks.emit("agent.on_error", {"agent": self.name, "error": result.error})
            return result

    # subclasses implement the actual stage work
    def _execute(self, context: AgentContext, budget: ContextBudget) -> Any:
        raise NotImplementedError

    # -- helpers -----------------------------------------------------------
    @staticmethod
    def _as_dict(obj: Any) -> Any:
        return as_dict(obj)