"""Specialised sub-agents for the game-cheating-exploit-detection harness.

A *sub-agent* is a thin, lifecycle-instrumented wrapper around one engine
stage. It emits ``agent.pre_run`` / ``agent.post_run`` / ``agent.on_error``
hooks, owns its own context budget, and produces a typed result. The five
specialised agents correspond 1:1 to the markdown sub-skills and the skill
registry entries, so the router can drive either the raw skill handlers or
these richer agents.

This is the "specialised sub-agent" half of the flexible agent architecture;
the router decides *what* to run, the agents decide *how* to run it with full
lifecycle observability.
"""
from __future__ import annotations

from .base import AgentContext, AgentResult, BaseAgent
from .specialized import (
    AdvisorAgent,
    CoreAnalysisAgent,
    EvidenceCollectorAgent,
    KnowledgeUpdaterAgent,
    RequirementsGathererAgent,
    build_default_team,
)

__all__ = [
    "AgentContext",
    "AgentResult",
    "BaseAgent",
    "AdvisorAgent",
    "CoreAnalysisAgent",
    "EvidenceCollectorAgent",
    "KnowledgeUpdaterAgent",
    "RequirementsGathererAgent",
    "build_default_team",
]