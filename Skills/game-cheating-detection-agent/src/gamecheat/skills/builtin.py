"""Built-in skill definitions that mirror ``skills/sub-*.md``.

Each handler is a thin, pure-Python adapter over the existing deterministic
engine stages (requirements -> evidence -> core analysis -> knowledge ->
advisor).  The handlers are intentionally stateless and re-entrant so the
router can compose them in any order and the registry can execute them in
isolation for testing.

Registering the built-in skills is idempotent and safe to call repeatedly; the
public helper :func:`register_builtin_skills` returns the registry.
"""
from __future__ import annotations

from typing import Any, Dict, List

from ..advisor import Advisor
from ..analysis import CoreAnalysis
from ..config import CHEAT_CATEGORIES, DEFAULT_THRESHOLDS, VERDICTS
from ..evidence import EvidenceCollector
from ..knowledge import KnowledgeBrain
from ..models import (
    DetectionResult, EvidenceBundle, HarnessReport, KnowledgeResult,
    Requirements, Telemetry, as_dict,
)
from ..requirements import RequirementsGatherer
from ..utils import normalize_language
from .registry import SkillDef, SkillRegistry, get_registry, reset_registry


# --------------------------------------------------------------------------- #
# Handler helpers
# --------------------------------------------------------------------------- #
def _telemetry_from_inputs(inputs: Dict[str, Any]) -> Telemetry:
    """Pull a Telemetry object out of the skill inputs dict.

    Accepts either a pre-built ``Telemetry`` instance (key ``telemetry``) or a
    dict under ``telemetry_dict`` that the caller has already validated.
    """
    tele = inputs.get("telemetry")
    if isinstance(tele, Telemetry):
        return tele
    raise ValueError("inputs.telemetry (Telemetry) is required")


def _gather_handler(inputs: Dict[str, Any]) -> Dict[str, Any]:
    text = inputs.get("request_text", "") or ""
    hints = inputs.get("hints", {}) or {}
    req = RequirementsGatherer().gather(text, hints)
    req.language = inputs.get("language") or normalize_language(text) or req.language
    return as_dict(req)


def _evidence_handler(inputs: Dict[str, Any]) -> Dict[str, Any]:
    tele = _telemetry_from_inputs(inputs)
    knowledge_available = bool(inputs.get("knowledge_available", True))
    bundle = EvidenceCollector().collect(tele, knowledge_available)
    return as_dict(bundle)


def _analysis_handler(inputs: Dict[str, Any]) -> Dict[str, Any]:
    tele = _telemetry_from_inputs(inputs)
    scope = inputs.get("scope") or list(CHEAT_CATEGORIES)
    result = CoreAnalysis(DEFAULT_THRESHOLDS).analyse(tele, scope=scope)
    return as_dict(result)


def _knowledge_handler(inputs: Dict[str, Any]) -> Dict[str, Any]:
    keywords = inputs.get("keywords") or list(CHEAT_CATEGORIES)
    result = KnowledgeBrain().query(keywords)
    return as_dict(result)


def _advisor_handler(inputs: Dict[str, Any]) -> Dict[str, Any]:
    detection = inputs.get("detection")
    knowledge = inputs.get("knowledge")
    evidence = inputs.get("evidence")
    if isinstance(detection, dict):
        detection = _dict_to_detection(detection)
    if isinstance(knowledge, dict):
        knowledge = _dict_to_knowledge(knowledge)
    if isinstance(evidence, dict):
        evidence = _dict_to_evidence(evidence)
    verdict = Advisor().conclude(detection, knowledge, evidence)
    return as_dict(verdict)


def _dict_to_detection(d: Dict[str, Any]) -> DetectionResult:
    """Reconstruct a DetectionResult from a dict (best-effort, for chaining)."""
    from ..models import Finding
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


def _dict_to_knowledge(d: Dict[str, Any]) -> KnowledgeResult:
    from ..models import KnowledgeCitation
    cits = [KnowledgeCitation(**c) for c in d.get("citations", [])]
    return KnowledgeResult(
        citations=cits, gaps=d.get("gaps", []),
        coverage=d.get("coverage", "Weak"),
    )


def _dict_to_evidence(d: Dict[str, Any]) -> EvidenceBundle:
    from ..models import EvidenceItem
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


# --------------------------------------------------------------------------- #
# Skill declarations
# --------------------------------------------------------------------------- #
_REQ_SCHEMA = {
    "type": "object",
    "properties": {
        "request_text": {"type": "string"},
        "hints": {"type": "object"},
        "language": {"type": "string", "enum": ["en", "vi"]},
    },
    "required": ["request_text"],
}
_REQ_OUT = {
    "type": "object",
    "properties": {
        "object_of_analysis": {"type": "string"},
        "scope": {"type": "string"},
        "timeframe": {"type": "string"},
        "language": {"type": "string"},
        "analysis_type": {"type": "string"},
    },
    "required": ["object_of_analysis", "language"],
}

_TELE_IN = {
    "type": "object",
    "properties": {
        "telemetry": {"type": "object"},
        "scope": {"type": "array", "items": {"type": "string"}},
        "knowledge_available": {"type": "boolean"},
        "keywords": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["telemetry"],
}

_DETECTION_OUT = {
    "type": "object",
    "properties": {
        "player_id": {"type": "string"},
        "categories_detected": {"type": "array", "items": {"type": "string"}},
        "overall_confidence": {"type": "number"},
        "evidence_chain": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["player_id", "categories_detected", "overall_confidence"],
}

_KNOWLEDGE_OUT = {
    "type": "object",
    "properties": {
        "citations": {"type": "array"},
        "gaps": {"type": "array", "items": {"type": "string"}},
        "coverage": {"type": "string", "enum": ["Strong", "Moderate", "Weak"]},
    },
    "required": ["coverage"],
}

_VERDICT_OUT = {
    "type": "object",
    "properties": {
        "conclusion": {"type": "string", "enum": list(VERDICTS)},
        "scenarios": {"type": "object"},
        "disclosure": {"type": "string"},
        "limitations": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["conclusion", "disclosure"],
}


_BUILTIN_SKILLS: List[SkillDef] = [
    SkillDef(
        name="sub-gather-requirements",
        description="Clarify object, constraints, timeframe, inputs, audience, language.",
        handler=_gather_handler,
        inputs_schema=_REQ_SCHEMA,
        outputs_schema=_REQ_OUT,
        tools=["conversation"],
        gate="requirements_gate",
        role="intake specialist",
        keywords=("requirements", "intake", "clarify", "scope", "object", "nguoi choi", "phantich"),
        step=1,
    ),
    SkillDef(
        name="sub-evidence-collector",
        description="Fetch authoritative real-time + reference data for the object.",
        handler=_evidence_handler,
        inputs_schema=_TELE_IN,
        outputs_schema={
            "type": "object",
            "properties": {
                "current_data": {"type": "array"},
                "authoritative_docs": {"type": "array"},
                "degradation_level": {"type": "integer"},
            },
            "required": ["current_data", "authoritative_docs"],
        },
        tools=["websearch", "webfetch", "read"],
        gate="evidence_gate",
        role="data librarian",
        keywords=("evidence", "data", "sources", "telemetry", "fetch", "bang chung"),
        step=2,
    ),
    SkillDef(
        name="sub-core-analysis",
        description="Detect cheating/exploiting behaviour with evidence and FP control.",
        handler=_analysis_handler,
        inputs_schema=_TELE_IN,
        outputs_schema=_DETECTION_OUT,
        tools=["telemetry_loader", "detectors", "knowledge_brain_reader"],
        gate="core_analysis_gate",
        role="anti-cheat analyst",
        keywords=("aimbot", "wallhack", "macro", "memory", "exploit", "detection", "anomaly", "gian lan"),
        step=3,
    ),
    SkillDef(
        name="sub-knowledge-updater",
        description="Query SECOND-KNOWLEDGE-BRAIN.md; surface tiered citations; flag gaps.",
        handler=_knowledge_handler,
        inputs_schema={
            "type": "object",
            "properties": {"keywords": {"type": "array", "items": {"type": "string"}}},
        },
        outputs_schema=_KNOWLEDGE_OUT,
        tools=["read", "websearch", "knowledge_brain_reader"],
        gate="knowledge_gate",
        role="research librarian",
        keywords=("knowledge", "academic", "citation", "research", "doi", "kien thuc"),
        step=4,
    ),
    SkillDef(
        name="sub-advisor",
        description="Synthesise a risk-disclosed conclusion with evidence chain + actions.",
        handler=_advisor_handler,
        inputs_schema={
            "type": "object",
            "properties": {
                "detection": {"type": "object"},
                "knowledge": {"type": "object"},
                "evidence": {"type": "object"},
            },
        },
        outputs_schema=_VERDICT_OUT,
        tools=["reasoning", "sub-knowledge-updater"],
        gate="advisor_gate",
        role="senior advisor",
        keywords=("verdict", "conclusion", "recommendation", "risk", "synthesise", "ket luan"),
        step=5,
    ),
]


def builtin_skills() -> List[SkillDef]:
    """Return a fresh list of built-in skill definitions."""
    return list(_BUILTIN_SKILLS)


def register_builtin_skills(registry: SkillRegistry | None = None,
                             reset: bool = False) -> SkillRegistry:
    """Register all built-in skills into the registry (idempotent)."""
    reg = registry or (reset_registry() if reset else get_registry())
    existing = set(reg.names())
    for skill in _BUILTIN_SKILLS:
        if skill.name not in existing:
            reg.register(skill)
    return reg