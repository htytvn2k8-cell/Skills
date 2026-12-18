"""game-cheating-exploit-detection — production-grade game anti-cheat & exploit detection engine.

This package implements the executable core of the game-cheating-exploit-detection
skill: it ingests game telemetry / log evidence, applies recognised anti-cheat and
anomaly-detection methods with explicit false-positive control, and produces a
risk-disclosed, evidence-chained verdict.

The package is intentionally dependency-light: the detection logic is pure
Python (statistical / rule-based) so it can run deterministically in CI without
pulling or training external models.  Heavy ML models can be plugged in later via
the detector interface without changing the public API.
"""
from __future__ import annotations

__version__ = "1.2.0"
__all__ = ["__version__"]