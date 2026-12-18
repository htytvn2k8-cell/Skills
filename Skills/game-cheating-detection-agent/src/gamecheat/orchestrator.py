"""Orchestrator - the flexible agent architecture entry point.

Runs the chain-of-thought :class:`Router` over the specialised :mod:`agents`
team with shared :class:`HookManager` + :class:`ContextBudget`, then assembles
the agent outputs into the same typed :class:`HarnessReport` the deterministic
:class:`Harness` produces, and runs the quality gates. This gives the project a
single integration point that exercises the *entire* flexible architecture
(router + skills + agents + hooks + tools + budget + gates) while keeping the
output contract identical to the deterministic harness.

Use this when you want lifecycle observability, hook injection, token
budgeting, or pluggable LLM planning. Use :class:`gamecheat.harness.Harness`
when you want the leanest deterministic path.

Both paths converge on the same :class:`HarnessReport` + quality gates, so
tests and downstream consumers do not branch on which one ran.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Sequence

from .agents import AgentContext, AgentResult, build_default_team
from .config import CHEAT_CATEGORIES, DEFAULT_THRESHOLDS, EVIDENCE_TIERS
from .context import ContextBudget
from .evidence import EvidenceCollector
from .hooks import HookManager
from .knowledge import KnowledgeBrain
from .logging_utils import StructuredLogger, get_logger
from .models import (
    DetectionResult, EvidenceBundle, EvidenceItem, Finding, HarnessReport,
    KnowledgeCitation, KnowledgeResult, Requirements, Telemetry, as_dict,
)
from .quality_gates import run_gates
from .requirements import RequirementsGatherer
from .router import Router
from .utils import normalize_language


class Orchestrator:
    """Run the flexible agent architecture end-to-end into a HarnessReport."""

    def __init__(
        self,
        hooks: Optional[HookManager] = None,
        budget: Optional[ContextBudget] = None,
        logger: Optional[StructuredLogger] = None,
        brain_path: Optional[Any] = None,
    ) -> None:
        self.hooks = hooks or HookManager()
        self.budget = budget or ContextBudget()
        self.logger = logger or get_logger("gamecheat.orchestrator")
        self.brain = KnowledgeBrain(brain_path)
        self.router = Router(hooks=self.hooks)

    def run(
        self,
        telemetry: Telemetry,
        request_text: str = "",
        scope: Optional[Sequence[str]] = None,
        hints: Optional[Dict[str, Any]] = None,
    ) -> HarnessReport:
        scope = list(scope or CHEAT_CATEGORIES)
        text = request_text or telemetry.player_id
        lang = normalize_language(text)
        self.hooks.emit("harness.pre_run", {"player": telemetry.player_id, "language": lang})
        self.logger.info("orchestrator.pre_run", player=telemetry.player_id)

        # Build the agent team sharing hooks + budget.
        team = build_default_team(hooks=self.hooks, budget=self.budget)
        store: Dict[str, Any] = {}
        results: List[AgentResult] = []

        for i, agent in enumerate(team):
            ctx = AgentContext(
                request_text=text,
                telemetry=telemetry,
                hints=hints or {},
                language=lang,
                scope=scope,
                prior=store,
                budget=self.budget,
            )
            result = agent.run(ctx)
            results.append(result)
            self.hooks.emit("harness.on_step", {
                "step": i + 1, "agent": agent.name, "ok": result.ok,
                "duration_ms": result.duration_ms,
            })
            if not result.ok:
                self.hooks.emit("harness.on_error", {
                    "step": i + 1, "agent": agent.name, "error": result.error,
                })
                self.logger.warning("orchestrator.step_failed",
                                     agent=agent.name, error=result.error)
            else:
                store[agent.name] = result.outputs

        # Assemble the typed report from agent outputs.
        requirements = self._to_requirements(store.get("sub-gather-requirements"), lang, text)
        evidence = self._to_evidence(store.get("sub-evidence-collector"), telemetry)
        detection = self._to_detection(store.get("sub-core-analysis"), telemetry)
        knowledge = self._to_knowledge(store.get("sub-knowledge-updater"))
        verdict_dict = store.get("sub-advisor") or {}

        # Rebuild knowledge from the brain to merge citations into evidence
        # (mirrors Harness so U1/U3 are satisfiable even if the knowledge agent
        # returned a thin result).
        knowledge_query = self.brain.query(list(detection.categories_detected) or scope)
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        for c in knowledge_query.citations:
            evidence.reference_benchmarks.append(
                EvidenceItem(
                    label=f"kb_{c.year}_{c.authors.split(',')[0]}",
                    value=c.title,
                    source=c.venue or c.doi_or_url,
                    date=today,
                    tier=c.tier,
                    access_url=c.doi_or_url,
                )
            )

        from .advisor import Advisor
        verdict = Advisor(
            confidence_high=DEFAULT_THRESHOLDS.confidence_high,
            confidence_medium=DEFAULT_THRESHOLDS.confidence_medium,
        ).conclude(detection, knowledge_query, evidence)

        report = HarnessReport(
            requirements=requirements,
            evidence=evidence,
            detection=detection,
            knowledge=knowledge_query,
            verdict=verdict,
            degradation_level=evidence.degradation_level,
            language=lang,
            version="1.2.0",
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
        report.gates = run_gates(report)

        failed = [g.gate_id for g in report.gates if not g.passed]
        if failed:
            for g in report.gates:
                if not g.passed:
                    self.hooks.emit("harness.on_gate_fail", {"gate_id": g.gate_id, "message": g.message})
        self.hooks.emit("harness.post_run", {
            "player": telemetry.player_id, "gates_passed": not failed,
            "failed_gates": failed, "budget": self.budget.summary(),
        })
        self.logger.info("orchestrator.post_run",
                          player=telemetry.player_id, gates_passed=not failed,
                          tokens=self.budget.used)
        return report

    # -- dict -> typed object coercion -------------------------------------
    @staticmethod
    def _to_requirements(d: Any, lang: str, text: str) -> Requirements:
        if isinstance(d, dict):
            return Requirements(
                object_of_analysis=d.get("object_of_analysis") or "unspecified",
                scope=d.get("scope", "combined"),
                timeframe=d.get("timeframe", "current session"),
                available_inputs=d.get("available_inputs", []),
                target_audience=d.get("target_audience", "analyst"),
                language=d.get("language", lang),
                analysis_type=d.get("analysis_type", "combined"),
                notes=d.get("notes", ""),
            )
        # fall back to the deterministic gatherer
        return RequirementsGatherer().gather(text, {})

    @staticmethod
    def _to_evidence(d: Any, telemetry: Telemetry) -> EvidenceBundle:
        if isinstance(d, dict):
            def _items(key):
                return [EvidenceItem(**i) for i in d.get(key, [])]
            return EvidenceBundle(
                current_data=_items("current_data"),
                authoritative_docs=_items("authoritative_docs"),
                recent_news=_items("recent_news"),
                reference_benchmarks=_items("reference_benchmarks"),
                limitation_flag=d.get("limitation_flag", False),
                degradation_level=d.get("degradation_level", 0),
            )
        return EvidenceCollector().collect(telemetry, True)

    @staticmethod
    def _to_detection(d: Any, telemetry: Telemetry) -> DetectionResult:
        if isinstance(d, dict):
            findings = [Finding(**f) for f in d.get("findings", [])]
            return DetectionResult(
                player_id=d.get("player_id", telemetry.player_id),
                findings=findings,
                categories_detected=d.get("categories_detected", []),
                evaluated_categories=d.get("evaluated_categories", []),
                overall_confidence=d.get("overall_confidence", 0.0),
                evidence_chain=d.get("evidence_chain", []),
                false_positive_review=d.get("false_positive_review", ""),
                scenarios=d.get("scenarios", {}),
                data_gaps=d.get("data_gaps", []),
            )
        from .analysis import CoreAnalysis
        return CoreAnalysis(DEFAULT_THRESHOLDS).analyse(telemetry)

    @staticmethod
    def _to_knowledge(d: Any) -> KnowledgeResult:
        if isinstance(d, dict):
            cits = [KnowledgeCitation(**c) for c in d.get("citations", [])]
            return KnowledgeResult(citations=cits, gaps=d.get("gaps", []),
                                    coverage=d.get("coverage", "Weak"))
        return KnowledgeResult()