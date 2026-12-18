"""Tool base classes: schema-validated, failure-isolated executable tools."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from threading import RLock
from typing import Any, Callable, Dict, List, Optional, Sequence

from ..skills.registry import validate_against_schema


class ToolValidationError(ValueError):
    """Tool arguments or result failed schema validation."""


class ToolExecutionError(RuntimeError):
    """A tool handler failed at runtime."""


# Reuse the lightweight JSON-schema validator from the skill registry.
_validate = validate_against_schema


HandlerType = Callable[[Dict[str, Any]], Any]


@dataclass(frozen=True)
class Tool:
    """A declarative tool definition."""

    name: str
    description: str
    handler: HandlerType
    parameters_schema: Dict[str, Any] = field(default_factory=lambda: {"type": "object"})
    result_schema: Optional[Dict[str, Any]] = None
    dangerous: bool = False
    version: str = "1.0.0"

    def __post_init__(self) -> None:
        if not self.name or not self.name.strip():
            raise ToolValidationError("tool name is required")
        if not self.description or not self.description.strip():
            raise ToolValidationError(f"tool {self.name}: description required")
        if not callable(self.handler):
            raise ToolValidationError(f"tool {self.name}: handler must be callable")

    def validate_args(self, args: Dict[str, Any]) -> None:
        _validate(args, self.parameters_schema)

    def validate_result(self, result: Any) -> None:
        if self.result_schema is not None:
            _validate(result, self.result_schema)


@dataclass
class ToolResult:
    """The outcome of a tool invocation."""

    tool: str
    ok: bool
    result: Any = None
    error: str = ""
    duration_ms: float = 0.0
    args: Dict[str, Any] = field(default_factory=dict)


class ToolRegistry:
    """Thread-safe registry of tools."""

    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}
        self._lock = RLock()

    def register(self, tool: Tool) -> Tool:
        with self._lock:
            if tool.name in self._tools:
                raise ToolValidationError(f"tool {tool.name!r} already registered")
            self._tools[tool.name] = tool
        return tool

    def unregister(self, name: str) -> None:
        with self._lock:
            self._tools.pop(name, None)

    def get(self, name: str) -> Optional[Tool]:
        with self._lock:
            return self._tools.get(name)

    def all(self) -> List[Tool]:
        with self._lock:
            return sorted(self._tools.values(), key=lambda t: t.name)

    def names(self) -> List[str]:
        with self._lock:
            return sorted(self._tools)

    def invoke(self, name: str, args: Optional[Dict[str, Any]] = None,
                validate: bool = True) -> ToolResult:
        tool = self.get(name)
        args = args or {}
        if tool is None:
            return ToolResult(tool=name, ok=False, error=f"unknown tool {name!r}", args=args)
        start = time.perf_counter()
        try:
            if validate:
                tool.validate_args(args)
            result = tool.handler(args)
            if validate:
                tool.validate_result(result)
            return ToolResult(
                tool=name, ok=True, result=result, args=args,
                duration_ms=round((time.perf_counter() - start) * 1000.0, 3),
            )
        except ToolValidationError as exc:
            return ToolResult(
                tool=name, ok=False, error=str(exc), args=args,
                duration_ms=round((time.perf_counter() - start) * 1000.0, 3),
            )
        except Exception as exc:  # noqa: BLE001 - surfaced as a tool failure
            return ToolResult(
                tool=name, ok=False, error=f"{type(exc).__name__}: {exc}", args=args,
                duration_ms=round((time.perf_counter() - start) * 1000.0, 3),
            )