"""Modular skill registry for the game-cheating-exploit-detection harness.

A *skill* is a declarative, self-describing unit of agent work: it carries a
name, description, typed input/output JSON schemas, a list of tools it is
allowed to invoke, a quality gate, and an execution handler.  Skills are
registered into a :class:`SkillRegistry` which the chain-of-thought router
consults to resolve which skill(s) to run for a given request.

This package is the programmatic mirror of the markdown skills under
``skills/``: the markdown is the human-readable contract, the registry is the
machine-executable contract.  Keeping both in sync is the responsibility of
``SkillRegistry.validate_against_markdown``.
"""
from __future__ import annotations

from .registry import (
    SkillDef,
    SkillExecutionError,
    SkillRegistry,
    SkillResult,
    SkillValidationError,
    get_registry,
    register,
    reset_registry,
    validate_against_schema,
)
from .builtin import (
    builtin_skills,
    register_builtin_skills,
)

__all__ = [
    "SkillDef",
    "SkillExecutionError",
    "SkillRegistry",
    "SkillResult",
    "SkillValidationError",
    "get_registry",
    "register",
    "reset_registry",
    "register_builtin_skills",
    "builtin_skills",
    "validate_against_schema",
]