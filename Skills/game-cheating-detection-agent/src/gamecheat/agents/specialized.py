"""The five specialised sub-agents.

Each agent wraps one engine stage, applies the context budget, records token
usage, and emits lifecycle hooks. Agents compose the same deterministic
components used by :class:`gamecheat.harness.Harness`, so behaviour is identical
whether the harness drives the stages directly or the router drives the agents.
"""
from __future__ import annotations

import json
from typing import Any, Dict, List

from ..advisor import Advisor
from ..analysis import CoreAnalysis
from ..config import CHEAT_CATEGORIES, DEFAULT_THRESHOLDS
from ..context import ContextBudget, estimate_object_tokens, estimate_tokens
from ..evidence import EvidenceCollector
from ..knowledge import KnowledgeBrain
from ..models import EvidenceBundle, KnowledgeResult, Requirements, Telemetry, as_dict
from ..requirements import RequirementsGatherer
from ..utils import normalize_language
from .base import AgentContext, AgentResult, BaseAgent


# --------------------------------------------------------------------------- #
# Step 1 - requirements
# --------------------------------------------------------------------------- #
class RequirementsGathererAgent(BaseAgent):
    name = "sub-gather-requirements"
    role = "intake specialist"

    def _execute(self, context: AgentContext, budget: ContextBudget) -> Any:
        text = context.request_text or ""
        hints = context.hints or {}
        req = RequirementsGatherer().gather(text, hints)
        req.language = context.language or normalize_language(text) or req.language
        out = as_dict(req)
        budget.spend(estimate_object_tokens(out), self.name)
        return out


# --------------------------------------------------------------------------- #
# Step 2 - evidence
# --------------------------------------------------------------------------- #
class EvidenceCollectorAgent(BaseAgent):
    name = "sub-evidence-collector"
    role = "data librarian"

    def _execute(self, context: AgentContext, budget: ContextBudget) -> Any:
        tele = context.telemetry
        if not isinstance(tele, Telemetry):
            raise ValueError("telemetry (Telemetry) is required")
        knowledge_available = bool(context.hints.get("knowledge_available", True))
        bundle = EvidenceCollector().collect(tele, knowledge_available)
        out = as_dict(bundle)
        budget.spend(estimate_object_tokens(out), self.name)
        return out


# --------------------------------------------------------------------------- #
# Step 3 - core analysis
# --------------------------------------------------------------------------- #
class CoreAnalysisAgent(BaseAgent):
    name = "sub-core-analysis"
    role = "anti-cheat analyst"

    def _execute(self, context: AgentContext, budget: ContextBudget) -> Any:
        tele = context.telemetry
        if not isinstance(tele, Telemetry):
            raise ValueError("telemetry (Telemetry) is required")
        scope = context.scope or list(CHEAT_CATEGORIES)
        result = CoreAnalysis(DEFAULT_THRESHOLDS).analyse(tele, scope=scope)
        out = as_dict(result)
        budget.spend(estimate_object_tokens(out), self.name)
        return out


# --------------------------------------------------------------------------- #
# Step 4 - knowledge
# --------------------------------------------------------------------------- #
class KnowledgeUpdaterAgent(BaseAgent):
    name = "sub-knowledge-updater"
    role = "research librarian"

    def _execute(self, context: AgentContext, budget: ContextBudget) -> Any:
        keywords = context.scope or list(CHEAT_CATEGORIES)
        result = KnowledgeBrain().query(keywords)
        out = as_dict(result)
        budget.spend(estimate_object_tokens(out), self.name)
        return out


# --------------------------------------------------------------------------- #
# Step 5 - advisor
# --------------------------------------------------------------------------- #
class AdvisorAgent(BaseAgent):
    name = "sub-advisor"
    role = "senior advisor"

    def _execute(self, context: AgentContext, budget: ContextBudget) -> Any:
        detection = context.prior.get("sub-core-analysis")
        knowledge = context.prior.get("sub-knowledge-updater")
        evidence = context.prior.get("sub-evidence-collector")
        detection = self._coerce_detection(detection)
        knowledge = self._coerce_knowledge(knowledge)
        evidence = self._coerce_evidence(evidence)
        verdict = Advisor().conclude(detection, knowledge, evidence)
        out = as_dict(verdict)
        budget.spend(estimate_object_tokens(out), self.name)
        return out

    @staticmethod
    def _coerce_detection(d: Any) -> Any:
        from ..models import DetectionResult, Finding
        if d is None:
            return DetectionResult(player_id="")
        if isinstance(d, DetectionResult):
            return d
        if isinstance(d, dict):
            findings = [Finding(**f) for f in d.get("findings", [])]
            return DetectionResult(
                player_id=d.get("player_id", ""),
                findings=findings,
                categories_detected=d.get("categories_detected", []),
                evaluated_categories=d.get("evaluated_categories", []),
                overall_confidence=d.get("overall_confidence", 0.0),
                evidence_chain=d.get("evidence_chain", []),
                false_positive_review=d.get("false_positive_review", ""),
                scenarios=d.get("scenarios", {}),
                data_gaps=d.get("data_gaps", []),
            )
        return None

    @staticmethod
    def _coerce_knowledge(d: Any) -> Any:
        from ..models import KnowledgeCitation
        if d is None:
            return KnowledgeResult()
        if isinstance(d, KnowledgeResult):
            return d
        if isinstance(d, dict):
            cits = [KnowledgeCitation(**c) for c in d.get("citations", [])]
            return KnowledgeResult(
                citations=cits, gaps=d.get("gaps", []),
                coverage=d.get("coverage", "Weak"),
            )
        return None

    @staticmethod
    def _coerce_evidence(d: Any) -> Any:
        from ..models import EvidenceItem
        if d is None:
            return EvidenceBundle()
        if isinstance(d, EvidenceBundle):
            return d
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
        return None


# --------------------------------------------------------------------------- #
# Team builder
# --------------------------------------------------------------------------- #
def build_default_team(hooks=None, budget=None) -> List[BaseAgent]:
    """Return the canonical 5-agent team in execution order."""
    return [
        RequirementsGathererAgent(hooks=hooks, budget=budget),
        EvidenceCollectorAgent(hooks=hooks, budget=budget),
        CoreAnalysisAgent(hooks=hooks, budget=budget),
        KnowledgeUpdaterAgent(hooks=hooks, budget=budget),
        AdvisorAgent(hooks=hooks, budget=budget),
    ]