"""Skill registry core: declarative skill definitions, resolution, execution,
and validation.

A :class:`SkillDef` is a frozen declaration::

    SkillDef(
        name="sub-core-analysis",
        description="...",
        inputs_schema={ "type": "object", "properties": {...}, "required": [...] },
        outputs_schema={ "type": "object", "properties": {...} },
        tools=["telemetry_loader", "knowledge_brain_reader", "gate_runner"],
        gate="core_analysis_gate",
        handler=callable,
    )

Resolution is keyword/role-based: the router asks the registry for skills whose
name or keywords match the request, ranked by an overlap score.  Execution
hands the typed inputs to the handler and validates the output against the
declared output schema (soft validation: missing optional keys are tolerated,
type mismatches are reported).

This module has **no dependency on the rest of the engine** except the data
models in :mod:`gamecheat.models`, so it can be reused and tested in isolation.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from threading import RLock
from typing import Any, Callable, Dict, List, Optional, Sequence

from ..models import as_dict


# --------------------------------------------------------------------------- #
# Exceptions
# --------------------------------------------------------------------------- #
class SkillValidationError(ValueError):
    """A skill definition or its inputs/outputs failed validation."""


class SkillExecutionError(RuntimeError):
    """A skill handler raised or returned an invalid result."""


# --------------------------------------------------------------------------- #
# Lightweight JSON-schema-ish validator (no external dependency)
# --------------------------------------------------------------------------- #
_PRIMITIVES = {
    "string": str,
    "integer": int,
    "number": (int, float),
    "boolean": bool,
    "object": dict,
    "array": list,
    "null": type(None),
}


def _validate_node(value: Any, schema: Dict[str, Any], path: str = "$") -> List[str]:
    """Return a list of human-readable validation errors (empty == valid)."""
    if not isinstance(schema, dict):
        return [f"{path}: schema must be an object"]
    stype = schema.get("type")
    errors: List[str] = []
    if stype is not None:
        py_types = _PRIMITIVES.get(stype)
        if py_types is None:
            errors.append(f"{path}: unknown schema type {stype!r}")
        elif not isinstance(value, py_types):
            # Accept dataclass instances as JSON "object" values so typed
            # engine objects (Telemetry, DetectionResult, ...) can flow through
            # the registry without being flattened to dicts first.
            import dataclasses as _dc
            if stype == "object" and _dc.is_dataclass(value) and not isinstance(value, type):
                pass  # treat as a valid object; property checks skipped below
            elif stype in ("number", "integer") and isinstance(value, bool):
                errors.append(f"{path}: expected {stype}, got bool")
            elif stype != "boolean" and isinstance(value, bool):
                errors.append(f"{path}: expected {stype}, got bool")
            else:
                errors.append(f"{path}: expected {stype}, got {type(value).__name__}")
            if errors:
                return errors
    # Properties / items apply whenever the value is the right container shape,
    # regardless of whether an explicit top-level "type" was declared (mirrors
    # JSON Schema semantics where keywords are independent of "type").
    if isinstance(value, dict):
        required = schema.get("required", []) or []
        for r in required:
            if r not in value:
                errors.append(f"{path}: missing required key {r!r}")
        props = schema.get("properties", {}) or {}
        for key, subschema in props.items():
            if key in value:
                errors.extend(_validate_node(value[key], subschema, f"{path}.{key}"))
    if isinstance(value, list):
        item_schema = schema.get("items")
        if item_schema is not None:
            for i, item in enumerate(value):
                errors.extend(_validate_node(item, item_schema, f"{path}[{i}]"))
    enum = schema.get("enum")
    if enum is not None and value not in enum:
        errors.append(f"{path}: value {value!r} not in enum {enum!r}")
    return errors


def validate_against_schema(value: Any, schema: Dict[str, Any]) -> None:
    errors = _validate_node(value, schema)
    if errors:
        raise SkillValidationError("; ".join(errors))


# --------------------------------------------------------------------------- #
# Skill definition + result
# --------------------------------------------------------------------------- #
HandlerType = Callable[[Dict[str, Any]], Any]


@dataclass(frozen=True)
class SkillDef:
    """A declarative skill definition."""

    name: str
    description: str
    handler: HandlerType
    inputs_schema: Dict[str, Any] = field(default_factory=lambda: {"type": "object"})
    outputs_schema: Dict[str, Any] = field(default_factory=lambda: {"type": "object"})
    tools: Sequence[str] = field(default_factory=tuple)
    gate: str = ""
    role: str = ""
    keywords: Sequence[str] = field(default_factory=tuple)
    step: int = 0
    version: str = "1.0.0"

    def __post_init__(self) -> None:
        if not self.name or not self.name.strip():
            raise SkillValidationError("skill name is required")
        if not self.description or not self.description.strip():
            raise SkillValidationError(f"skill {self.name}: description required")
        if not callable(self.handler):
            raise SkillValidationError(f"skill {self.name}: handler must be callable")
        if not isinstance(self.inputs_schema, dict):
            raise SkillValidationError(f"skill {self.name}: inputs_schema must be a dict")
        if not isinstance(self.outputs_schema, dict):
            raise SkillValidationError(f"skill {self.name}: outputs_schema must be a dict")

    def matches(self, query: str) -> int:
        """Overlap score between the query text and this skill keywords/role."""
        q = (query or "").lower()
        tokens = [k.lower() for k in self.keywords] + [self.name.lower(), self.role.lower()]
        return sum(1 for t in tokens if t and t in q)

    def validate_inputs(self, inputs: Dict[str, Any]) -> None:
        validate_against_schema(inputs, self.inputs_schema)

    def validate_outputs(self, outputs: Any) -> None:
        validate_against_schema(as_dict(outputs) if not isinstance(outputs, dict) else outputs,
                                 self.outputs_schema)


@dataclass
class SkillResult:
    """The outcome of running a single skill."""

    skill_name: str
    ok: bool
    outputs: Any = None
    error: str = ""
    duration_ms: float = 0.0
    gate_passed: bool = True


# --------------------------------------------------------------------------- #
# Registry
# --------------------------------------------------------------------------- #
class SkillRegistry:
    """A thread-safe registry of declarative skills."""

    def __init__(self) -> None:
        self._skills: Dict[str, SkillDef] = {}
        self._lock = RLock()

    def register(self, skill: SkillDef) -> SkillDef:
        with self._lock:
            if skill.name in self._skills:
                raise SkillValidationError(f"skill {skill.name!r} already registered")
            self._skills[skill.name] = skill
        return skill

    def unregister(self, name: str) -> None:
        with self._lock:
            self._skills.pop(name, None)

    def get(self, name: str) -> Optional[SkillDef]:
        with self._lock:
            return self._skills.get(name)

    def all(self) -> List[SkillDef]:
        with self._lock:
            return sorted(self._skills.values(), key=lambda s: s.step)

    def names(self) -> List[str]:
        with self._lock:
            return sorted(self._skills)

    def resolve(self, query: str, limit: int = 5) -> List[SkillDef]:
        """Return the skills whose keywords best match the query, ranked."""
        ranked = [(s.matches(query), s) for s in self.all()]
        ranked = [r for r in ranked if r[0] > 0]
        ranked.sort(key=lambda r: (-r[0], r[1].step))
        return [s for _, s in ranked[:limit]]

    def execute(self, name: str, inputs: Dict[str, Any], validate: bool = True) -> SkillResult:
        import time
        skill = self.get(name)
        if skill is None:
            return SkillResult(skill_name=name, ok=False, error=f"unknown skill {name!r}")
        start = time.perf_counter()
        try:
            if validate:
                skill.validate_inputs(inputs)
            outputs = skill.handler(inputs)
            if validate:
                skill.validate_outputs(outputs)
            return SkillResult(
                skill_name=name,
                ok=True,
                outputs=outputs,
                duration_ms=round((time.perf_counter() - start) * 1000.0, 3),
                gate_passed=True,
            )
        except SkillValidationError as exc:
            return SkillResult(
                skill_name=name, ok=False, error=str(exc),
                duration_ms=round((time.perf_counter() - start) * 1000.0, 3),
                gate_passed=False,
            )
        except Exception as exc:  # noqa: BLE001 - surfaced as a skill failure
            return SkillResult(
                skill_name=name, ok=False, error=f"{type(exc).__name__}: {exc}",
                duration_ms=round((time.perf_counter() - start) * 1000.0, 3),
                gate_passed=False,
            )

    def validate_against_markdown(self, skills_dir) -> List[str]:
        """Check every ``skills/sub-*.md`` has a registered skill of matching name."""
        from pathlib import Path
        skills_dir = Path(skills_dir)
        issues: List[str] = []
        if not skills_dir.is_dir():
            return [f"skills dir not found: {skills_dir}"]
        for md in sorted(skills_dir.glob("sub-*.md")):
            if md.stem not in self.names():
                issues.append(f"{md.name}: no registered skill {md.stem!r}")
        return issues


# --------------------------------------------------------------------------- #
# Module-level default registry
# --------------------------------------------------------------------------- #
_REGISTRY = SkillRegistry()


def get_registry() -> SkillRegistry:
    return _REGISTRY


def register(skill: SkillDef) -> SkillDef:
    return _REGISTRY.register(skill)


def reset_registry() -> SkillRegistry:
    global _REGISTRY
    _REGISTRY = SkillRegistry()
    return _REGISTRY