"""Chain-of-thought router.

The router is the *brain* of the flexible agent architecture: given a free-text
request and a :class:`SkillRegistry`, it reasons step-by-step about which skills
to invoke and in what order, emits an explicit chain-of-thought plan, and
executes it while streaming each skill's result into the next skill's inputs
(context passing).

Design notes
------------
* **Declarative, not hardcoded.** The router never imports the skill handlers
  directly; it asks the registry. New skills become routable the moment they are
  registered.
* **Chain-of-thought is observable.** :meth:`Router.plan` returns a list of
  :class:`ThoughtStep` records (skill name, rationale, inputs) so the reasoning
  is auditable and testable - never a hidden prompt.
* **Graceful degradation.** If a skill fails, the router records the failure in
  the plan and continues with whatever partial context it has, mirroring the
  engine's degradation levels 0-4.
* **No LLM call required.** The default router is a deterministic, keyword +
  dependency graph planner so it runs in CI. An ``llm_planner`` callable can be
  injected to swap in a real model-based planner without changing call sites.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence

from .config import CHEAT_CATEGORIES
from .hooks import HookManager
from .models import Telemetry
from .skills import SkillRegistry, SkillResult, register_builtin_skills
from .utils import normalize_language


# --------------------------------------------------------------------------- #
# Plan data structures
# --------------------------------------------------------------------------- #
@dataclass
class ThoughtStep:
    """One step in a chain-of-thought plan."""

    skill_name: str
    rationale: str
    inputs: Dict[str, Any] = field(default_factory=dict)
    depends_on: List[str] = field(default_factory=list)


@dataclass
class RouterPlan:
    """A fully-resolved plan: ordered steps + metadata."""

    steps: List[ThoughtStep] = field(default_factory=list)
    language: str = "en"
    scope: List[str] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)

    def skill_names(self) -> List[str]:
        return [s.skill_name for s in self.steps]


@dataclass
class RouterOutcome:
    """The result of executing a plan."""

    plan: RouterPlan
    results: List[SkillResult] = field(default_factory=list)
    ok: bool = True
    errors: List[str] = field(default_factory=list)

    def result_for(self, skill_name: str) -> Optional[SkillResult]:
        for r in self.results:
            if r.skill_name == skill_name:
                return r
        return None


# --------------------------------------------------------------------------- #
# Category keyword map (mirrors RequirementsGatherer)
# --------------------------------------------------------------------------- #
_CATEGORY_KEYWORDS: Dict[str, Sequence[str]] = {
    "aimbot": ("aimbot", "aim bot", "snap", "triggerbot", "headshot"),
    "wallhack": ("wallhack", "esp", "walls", "see through"),
    "macro": ("macro", "script", "auto-click", "autoclick"),
    "memory": ("memory", "memory edit", "cheat engine", "tamper"),
    "exploit": ("dupe", "duplicate", "out of bounds", "oob", "economy", "glitch"),
}


def infer_scope(text: str) -> List[str]:
    low = (text or "").lower()
    cats = [c for c, kws in _CATEGORY_KEYWORDS.items() if any(k in low for k in kws)]
    return cats or list(CHEAT_CATEGORIES)


# --------------------------------------------------------------------------- #
# Planner
# --------------------------------------------------------------------------- #
LlmPlanner = Callable[[str, SkillRegistry, Dict[str, Any]], List[ThoughtStep]]


def _default_planner(query: str, registry: SkillRegistry,
                      context: Dict[str, Any]) -> List[ThoughtStep]:
    """Deterministic planner: always run the canonical 5-step pipeline.

    The full analysis harness is sequential by construction (each step consumes
    the previous step's output), so the deterministic plan is the canonical
    pipeline.  Skill resolution by keyword is still used to *rank* and *prune*
    when the caller asks for a subset (e.g. evidence-only).
    """
    telemetry = context.get("telemetry")
    scope = context.get("scope") or infer_scope(query)
    hints = context.get("hints", {}) or {}
    language = context.get("language") or normalize_language(query)

    steps: List[ThoughtStep] = []
    steps.append(ThoughtStep(
        skill_name="sub-gather-requirements",
        rationale="Establish object, scope, timeframe, audience, language before fetching data.",
        inputs={"request_text": query, "hints": hints, "language": language},
        depends_on=[],
    ))
    steps.append(ThoughtStep(
        skill_name="sub-evidence-collector",
        rationale="Build an evidence bundle from telemetry metadata + baseline authoritative sources.",
        inputs={"telemetry": telemetry, "knowledge_available": True},
        depends_on=["sub-gather-requirements"],
    ))
    steps.append(ThoughtStep(
        skill_name="sub-core-analysis",
        rationale="Run the deterministic detectors over telemetry for the inferred scope.",
        inputs={"telemetry": telemetry, "scope": scope},
        depends_on=["sub-evidence-collector"],
    ))
    steps.append(ThoughtStep(
        skill_name="sub-knowledge-updater",
        rationale="Ground the analysis in tiered academic/professional citations from the knowledge brain.",
        inputs={"keywords": scope},
        depends_on=["sub-core-analysis"],
    ))
    steps.append(ThoughtStep(
        skill_name="sub-advisor",
        rationale="Synthesise a risk-disclosed verdict with evidence chain + remediation.",
        inputs={},
        depends_on=["sub-core-analysis", "sub-knowledge-updater", "sub-evidence-collector"],
    ))
    # Prune to skills actually registered
    available = set(registry.names())
    return [s for s in steps if s.skill_name in available]


# --------------------------------------------------------------------------- #
# Router
# --------------------------------------------------------------------------- #
class Router:
    """Chain-of-thought skill router.

    Parameters
    ----------
    registry:
        Skill registry to resolve against. Defaults to the module registry with
        the built-in skills registered.
    llm_planner:
        Optional callable that overrides the deterministic planner. It must
        accept ``(query, registry, context)`` and return a list of
        :class:`ThoughtStep`. Injecting this is how a real LLM-based planner is
        swapped in without touching call sites.
    hooks:
        Optional :class:`HookManager` for lifecycle events. The router emits
        ``router.plan``, ``router.pre_step``, ``router.post_step``,
        ``router.on_error`` and ``router.complete``.
    """

    def __init__(
        self,
        registry: Optional[SkillRegistry] = None,
        llm_planner: Optional[LlmPlanner] = None,
        hooks: Optional[HookManager] = None,
    ) -> None:
        self.registry = registry or register_builtin_skills()
        self.planner = llm_planner or _default_planner
        self.hooks = hooks or HookManager()

    # -- planning -----------------------------------------------------------
    def plan(self, query: str, context: Optional[Dict[str, Any]] = None) -> RouterPlan:
        context = dict(context or {})
        telemetry = context.get("telemetry")
        if telemetry is not None and not isinstance(telemetry, Telemetry):
            raise TypeError("context['telemetry'] must be a Telemetry instance or None")
        scope = context.get("scope") or infer_scope(query)
        language = context.get("language") or normalize_language(query)
        steps = self.planner(query, self.registry, context)
        plan = RouterPlan(steps=steps, language=language, scope=scope)
        if not steps:
            plan.notes.append("No skills matched the query; emitting empty plan.")
        self.hooks.emit("router.plan", {"query": query, "plan": plan.skill_names()})
        return plan

    # -- execution ----------------------------------------------------------
    def execute(self, query: str, context: Optional[Dict[str, Any]] = None) -> RouterOutcome:
        plan = self.plan(query, context)
        context = dict(context or {})
        # mutable store of step outputs keyed by skill name
        store: Dict[str, Any] = {}
        results: List[SkillResult] = []
        errors: List[str] = []

        for step in plan.steps:
            inputs = dict(step.inputs)
            # context passing: feed prior step outputs into steps that depend on them
            for dep in step.depends_on:
                if dep in store and dep not in inputs:
                    inputs[dep] = store[dep]
            # the advisor step consumes detection/knowledge/evidence explicitly
            if step.skill_name == "sub-advisor":
                inputs.setdefault("detection", store.get("sub-core-analysis"))
                inputs.setdefault("knowledge", store.get("sub-knowledge-updater"))
                inputs.setdefault("evidence", store.get("sub-evidence-collector"))

            self.hooks.emit("router.pre_step", {"skill": step.skill_name, "rationale": step.rationale})
            result = self.registry.execute(step.skill_name, inputs)
            self.hooks.emit("router.post_step", {
                "skill": step.skill_name, "ok": result.ok, "duration_ms": result.duration_ms,
            })
            results.append(result)
            store[step.skill_name] = result.outputs if result.ok else None
            if not result.ok:
                errors.append(f"{step.skill_name}: {result.error}")
                self.hooks.emit("router.on_error", {
                    "skill": step.skill_name, "error": result.error,
                })

        outcome = RouterOutcome(plan=plan, results=results,
                                  ok=all(r.ok for r in results), errors=errors)
        self.hooks.emit("router.complete", {
            "ok": outcome.ok, "steps": [r.skill_name for r in results],
            "errors": errors,
        })
        return outcome

    # -- introspection ------------------------------------------------------
    def resolve_skills(self, query: str, limit: int = 5) -> List[str]:
        return [s.name for s in self.registry.resolve(query, limit=limit)]