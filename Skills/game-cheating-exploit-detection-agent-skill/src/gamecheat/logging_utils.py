"""Structured logging for the game-cheating-exploit-detection engine.

Provides a JSON line logger that emits one structured record per event with a
stable schema, plus a small in-memory ring buffer for tests/observability.
Logging is opt-in: the engine never *requires* a logger to function, but every
public entry point (harness, router, agents, tools) accepts an optional logger
and emits structured events when one is present.

Record schema::

    {
      "ts": "2026-07-21T08:00:00.123456+00:00",
      "level": "INFO",
      "event": "harness.post_run",
      "logger": "gamecheat.harness",
      "run_id": "uuid4",
      "skill": "sub-core-analysis",     # optional
      "fields": { ...arbitrary structured payload... }
    }
"""
from __future__ import annotations

import io
import json
import logging
import sys
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, TextIO


_LEVELS = {"DEBUG": 10, "INFO": 20, "WARNING": 30, "ERROR": 40}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class StructuredLogger:
    """A JSON-line structured logger.

    Parameters
    ----------
    stream:
        Output stream (defaults to stderr). Use :class:`io.StringIO` in tests.
    level:
        Minimum level to emit (DEBUG/INFO/WARNING/ERROR).
    run_id:
        Optional correlation id; a new one is generated if absent.
    sink:
        Optional list to append records to (for in-memory capture in tests).
    """

    stream: TextIO = field(default_factory=lambda: sys.stderr)
    level: str = "INFO"
    run_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    logger_name: str = "gamecheat"
    sink: Optional[List[Dict[str, Any]]] = None

    def __post_init__(self) -> None:
        self._level_num = _LEVELS.get(self.level.upper(), 20)

    def log(self, level: str, event: str, fields: Optional[Dict[str, Any]] = None,
            skill: str = "", logger: str = "") -> None:
        lvl = level.upper()
        if _LEVELS.get(lvl, 20) < self._level_num:
            return
        record = {
            "ts": _now_iso(),
            "level": lvl,
            "event": event,
            "logger": logger or self.logger_name,
            "run_id": self.run_id,
            "fields": dict(fields or {}),
        }
        if skill:
            record["skill"] = skill
        line = json.dumps(record, ensure_ascii=False, default=str)
        try:
            self.stream.write(line + "\n")
            self.stream.flush()
        except Exception:
            # logging must never break the engine
            pass
        if self.sink is not None:
            self.sink.append(record)

    def debug(self, event: str, **kwargs: Any) -> None:
        self.log("DEBUG", event, kwargs)

    def info(self, event: str, **kwargs: Any) -> None:
        self.log("INFO", event, kwargs)

    def warning(self, event: str, **kwargs: Any) -> None:
        self.log("WARNING", event, kwargs)

    def error(self, event: str, **kwargs: Any) -> None:
        self.log("ERROR", event, kwargs)

    def child(self, logger_name: str) -> "StructuredLogger":
        return StructuredLogger(
            stream=self.stream, level=self.level, run_id=self.run_id,
            logger_name=logger_name, sink=self.sink,
        )


def get_logger(name: str = "gamecheat", level: str = "INFO",
                stream: Optional[TextIO] = None) -> StructuredLogger:
    """Build a structured logger, honouring the ``GAMECHEAT_LOG_LEVEL`` env var."""
    import os
    env_level = os.environ.get("GAMECHEAT_LOG_LEVEL", "").strip().upper()
    if env_level in _LEVELS:
        level = env_level
    return StructuredLogger(stream=stream or sys.stderr, level=level,
                              logger_name=name)


def bridge_to_logging(logger: StructuredLogger) -> logging.Handler:
    """Bridge structured records to the stdlib logging module.

    Useful when integrating into a host application that already configures
    stdlib logging. Returns a Handler that forwards structured records as plain
    log lines.
    """

    class _Bridge(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:  # noqa: D401
            try:
                logger.log(
                    record.levelname,
                    record.getMessage(),
                    {"module": record.module, "lineno": record.lineno},
                )
            except Exception:
                pass

    return _Bridge()