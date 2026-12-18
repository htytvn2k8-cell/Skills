"""Type-safe, environment-driven configuration for the whole project.

This top-level ``config`` package is the single source of truth for *runtime*
configuration: environment variables, LLM parameters, logging, and
system-wide feature flags. Domain detection thresholds still live in
``gamecheat.config`` (the engine's own calibration constants); this package
governs *how the system runs*, not *what it detects*.

Layers
------
* ``settings.yaml`` - checked-in defaults (safe to ship).
* environment variables - override defaults at deploy time (12-factor).
* :class:`Settings` - the merged, validated, typed view consumed by the engine,
  scripts, and the agent harness.

Importing the package never fails: missing optional values fall back to safe
defaults, so the engine stays importable in CI with zero configuration.
"""
from __future__ import annotations

from .settings import (
    DEFAULTS_PATH,
    FeatureFlags,
    LLMSettings,
    LoggingSettings,
    Settings,
    SettingsError,
    get_settings,
    load_settings,
    reset_settings,
)

__all__ = [
    "DEFAULTS_PATH",
    "FeatureFlags",
    "LLMSettings",
    "LoggingSettings",
    "Settings",
    "SettingsError",
    "get_settings",
    "load_settings",
    "reset_settings",
]