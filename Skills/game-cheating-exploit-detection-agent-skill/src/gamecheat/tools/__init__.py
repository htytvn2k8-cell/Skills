"""Rich tool registry: declarative tool definitions with JSON schemas and
execution handlers that agents can dynamically invoke.

A :class:`Tool` carries:
* ``name`` - stable identifier (e.g. ``telemetry_loader``);
* ``description`` - what it does, for routing/grounding;
* ``parameters_schema`` - JSON-schema describing the call arguments;
* ``result_schema`` - JSON-schema describing the returned value;
* ``handler`` - the executable that turns validated arguments into a result.

The :class:`ToolRegistry` resolves tools by name, validates arguments before
invocation, and isolates handler failures into a :class:`ToolResult` (never
raises to the caller). This is the programmatic counterpart to the WebSearch /
WebFetch / Read / Write / Bash / Skill tools referenced by the markdown harness:
here they are real, schema-validated, testable callables.
"""
from __future__ import annotations

from .base import Tool, ToolExecutionError, ToolRegistry, ToolResult, ToolValidationError
from .builtin import (
    GateRunnerTool,
    KnowledgeBrainReaderTool,
    ReportWriterTool,
    TelemetryLoaderTool,
    builtin_tools,
    register_builtin_tools,
)

__all__ = [
    "GateRunnerTool",
    "KnowledgeBrainReaderTool",
    "ReportWriterTool",
    "TelemetryLoaderTool",
    "Tool",
    "ToolExecutionError",
    "ToolRegistry",
    "ToolResult",
    "ToolValidationError",
    "builtin_tools",
    "register_builtin_tools",
]