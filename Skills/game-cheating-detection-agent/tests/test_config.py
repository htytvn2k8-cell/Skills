"""Tests for the top-level config package (settings + env overrides + flags)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config.settings import (  # noqa: E402
    Settings, SettingsError, load_settings, reset_settings,
)


def test_default_settings_load():
    s = load_settings()
    assert isinstance(s, Settings)
    assert s.app_name == "game-cheating-exploit-detection"
    assert s.feature_flags.enable_router is True
    assert s.llm.provider == "local"


def test_env_overrides():
    os.environ["GAMECHEAT_FF_ENABLE_LLM"] = "true"
    os.environ["GAMECHEAT_LOG_LEVEL"] = "DEBUG"
    os.environ["GAMECHEAT_LLM_PROVIDER"] = "openai"
    try:
        s = load_settings()
        assert s.feature_flags.enable_llm is True
        assert s.logging.level == "DEBUG"
        assert s.llm.provider == "openai"
    finally:
        del os.environ["GAMECHEAT_FF_ENABLE_LLM"]
        del os.environ["GAMECHEAT_LOG_LEVEL"]
        del os.environ["GAMECHEAT_LLM_PROVIDER"]


def test_validation_rejects_bad_temperature():
    os.environ["GAMECHEAT_LLM_TEMPERATURE"] = "5.0"
    try:
        with pytest.raises(SettingsError):
            load_settings()
    finally:
        del os.environ["GAMECHEAT_LLM_TEMPERATURE"]


def test_with_overrides_immutable():
    s = load_settings()
    s2 = s.with_overrides(env="ci")
    assert s2.env == "ci"
    assert s.env != "ci"  # original unchanged


def test_reset_settings_reloads():
    reset_settings()


def test_get_settings_caches():
    from config import get_settings
    a = get_settings()
    b = get_settings()
    assert a is b