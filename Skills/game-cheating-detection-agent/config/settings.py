"""Type-safe settings loader: YAML defaults + environment overrides.

YAML is parsed with a tiny built-in reader so the project does not require
PyYAML in CI. If PyYAML is installed it is preferred (full YAML support); the
built-in reader supports the flat ``key: value`` subset used by
``settings.yaml``. The intent is resilience: the package must import and load
even in a minimal environment.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field, replace
from pathlib import Path
from threading import RLock
from typing import Any, Dict, Optional

DEFAULTS_PATH = Path(__file__).resolve().parent / "settings.yaml"


class SettingsError(ValueError):
    """Raised when settings cannot be loaded or fail validation."""


# --------------------------------------------------------------------------- #
# Typed settings
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class LoggingSettings:
    level: str = "INFO"
    json: bool = True
    run_id_env: str = "GAMECHEAT_RUN_ID"


@dataclass(frozen=True)
class LLMSettings:
    provider: str = "local"           # local | openai | anthropic | http
    model: str = ""
    api_key_env: str = "GAMECHEAT_LLM_API_KEY"
    base_url_env: str = "GAMECHEAT_LLM_BASE_URL"
    temperature: float = 0.2
    max_tokens: int = 1024
    timeout_seconds: float = 30.0
    max_retries: int = 2
    base_retry_delay_seconds: float = 0.5


@dataclass(frozen=True)
class FeatureFlags:
    enable_router: bool = True
    enable_hooks: bool = True
    enable_tools: bool = True
    enable_llm: bool = False          # off by default: engine is deterministic
    enable_context_budget: bool = True
    enable_knowledge_crawl: bool = True
    enable_structured_logging: bool = True
    enable_agent_team: bool = True


@dataclass(frozen=True)
class Settings:
    """The merged, validated, typed view of all runtime configuration."""

    app_name: str = "game-cheating-exploit-detection"
    version: str = "1.2.0"
    env: str = "production"           # local | ci | staging | production
    data_dir: str = "data"
    logs_dir: str = "logs"
    brain_path: str = "SECOND-KNOWLEDGE-BRAIN.md"
    fixtures_dir: str = "tests/fixtures"
    logging: LoggingSettings = field(default_factory=LoggingSettings)
    llm: LLMSettings = field(default_factory=LLMSettings)
    feature_flags: FeatureFlags = field(default_factory=FeatureFlags)

    def with_overrides(self, **changes: Any) -> "Settings":
        return replace(self, **changes)


# --------------------------------------------------------------------------- #
# Tiny YAML reader (flat key: value subset) - no external dependency
# --------------------------------------------------------------------------- #
def _coerce(raw: str) -> Any:
    s = raw.strip()
    if s == "":
        return ""
    low = s.lower()
    if low in ("true", "yes", "on"):
        return True
    if low in ("false", "no", "off"):
        return False
    if low in ("null", "none", "~"):
        return None
    # int
    try:
        if s.lstrip("-").isdigit():
            return int(s)
    except Exception:
        pass
    # float
    try:
        f = float(s)
        if "." in s or "e" in low:
            return f
    except Exception:
        pass
    # strip quotes
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        return s[1:-1]
    return s


def _parse_flat_yaml(text: str) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for line in text.splitlines():
        line = line.split("#", 1)[0].rstrip()
        if not line.strip() or ":" not in line:
            continue
        key, _, val = line.partition(":")
        out[key.strip()] = _coerce(val)
    return out


def _load_yaml(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore
        loaded = yaml.safe_load(text)
        return loaded if isinstance(loaded, dict) else {}
    except Exception:
        return _parse_flat_yaml(text)


# --------------------------------------------------------------------------- #
# Environment overlay
# --------------------------------------------------------------------------- #
_BOOL_ENV = {
    "GAMECHEAT_FF_ENABLE_ROUTER", "GAMECHEAT_FF_ENABLE_HOOKS",
    "GAMECHEAT_FF_ENABLE_TOOLS", "GAMECHEAT_FF_ENABLE_LLM",
    "GAMECHEAT_FF_ENABLE_CONTEXT_BUDGET", "GAMECHEAT_FF_ENABLE_KNOWLEDGE_CRAWL",
    "GAMECHEAT_FF_ENABLE_STRUCTURED_LOGGING", "GAMECHEAT_FF_ENABLE_AGENT_TEAM",
    "GAMECHEAT_LOG_JSON",
}


def _env_bool(name: str, default: bool) -> bool:
    v = os.environ.get(name)
    if v is None:
        return default
    return v.strip().lower() in ("1", "true", "yes", "on")


def _apply_env(settings: Settings) -> Settings:
    env = os.environ.get("GAMECHEAT_ENV", settings.env)
    logs_dir = os.environ.get("GAMECHEAT_LOGS_DIR", settings.logs_dir)
    data_dir = os.environ.get("GAMECHEAT_DATA_DIR", settings.data_dir)
    brain_path = os.environ.get("GAMECHEAT_BRAIN_PATH", settings.brain_path)

    logging = replace(
        settings.logging,
        level=os.environ.get("GAMECHEAT_LOG_LEVEL", settings.logging.level),
        json=_env_bool("GAMECHEAT_LOG_JSON", settings.logging.json),
    )

    llm = replace(
        settings.llm,
        provider=os.environ.get("GAMECHEAT_LLM_PROVIDER", settings.llm.provider),
        model=os.environ.get("GAMECHEAT_LLM_MODEL", settings.llm.model),
        temperature=float(os.environ.get("GAMECHEAT_LLM_TEMPERATURE", settings.llm.temperature)),
        max_tokens=int(os.environ.get("GAMECHEAT_LLM_MAX_TOKENS", settings.llm.max_tokens)),
        timeout_seconds=float(os.environ.get("GAMECHEAT_LLM_TIMEOUT", settings.llm.timeout_seconds)),
        max_retries=int(os.environ.get("GAMECHEAT_LLM_MAX_RETRIES", settings.llm.max_retries)),
    )

    ff = replace(
        settings.feature_flags,
        enable_router=_env_bool("GAMECHEAT_FF_ENABLE_ROUTER", settings.feature_flags.enable_router),
        enable_hooks=_env_bool("GAMECHEAT_FF_ENABLE_HOOKS", settings.feature_flags.enable_hooks),
        enable_tools=_env_bool("GAMECHEAT_FF_ENABLE_TOOLS", settings.feature_flags.enable_tools),
        enable_llm=_env_bool("GAMECHEAT_FF_ENABLE_LLM", settings.feature_flags.enable_llm),
        enable_context_budget=_env_bool("GAMECHEAT_FF_ENABLE_CONTEXT_BUDGET", settings.feature_flags.enable_context_budget),
        enable_knowledge_crawl=_env_bool("GAMECHEAT_FF_ENABLE_KNOWLEDGE_CRAWL", settings.feature_flags.enable_knowledge_crawl),
        enable_structured_logging=_env_bool("GAMECHEAT_FF_ENABLE_STRUCTURED_LOGGING", settings.feature_flags.enable_structured_logging),
        enable_agent_team=_env_bool("GAMECHEAT_FF_ENABLE_AGENT_TEAM", settings.feature_flags.enable_agent_team),
    )

    return replace(
        settings, env=env, logs_dir=logs_dir, data_dir=data_dir,
        brain_path=brain_path, logging=logging, llm=llm, feature_flags=ff,
    )


# --------------------------------------------------------------------------- #
# Public API
# --------------------------------------------------------------------------- #
def load_settings(path: Optional[Path] = None) -> Settings:
    """Load YAML defaults, apply env overrides, validate, and return Settings."""
    base = Settings()
    raw = _load_yaml(Path(path) if path else DEFAULTS_PATH)
    overrides: Dict[str, Any] = {}
    for key in ("app_name", "version", "env", "data_dir", "logs_dir",
                "brain_path", "fixtures_dir"):
        if key in raw:
            overrides[key] = raw[key]
    # nested sections
    if isinstance(raw.get("logging"), dict):
        overrides["logging"] = replace(base.logging, **raw["logging"])
    if isinstance(raw.get("llm"), dict):
        overrides["llm"] = replace(base.llm, **raw["llm"])
    if isinstance(raw.get("feature_flags"), dict):
        overrides["feature_flags"] = replace(base.feature_flags, **raw["feature_flags"])
    settings = replace(base, **overrides)
    settings = _apply_env(settings)
    _validate(settings)
    return settings


def _validate(s: Settings) -> None:
    if s.llm.temperature < 0.0 or s.llm.temperature > 2.0:
        raise SettingsError(f"llm.temperature out of range: {s.llm.temperature}")
    if s.llm.max_tokens <= 0:
        raise SettingsError("llm.max_tokens must be positive")
    if s.llm.timeout_seconds <= 0:
        raise SettingsError("llm.timeout_seconds must be positive")
    if s.llm.max_retries < 0:
        raise SettingsError("llm.max_retries must be >= 0")
    if s.logging.level.upper() not in ("DEBUG", "INFO", "WARNING", "ERROR"):
        raise SettingsError(f"logging.level invalid: {s.logging.level}")


_SETTINGS: Optional[Settings] = None
_LOCK = RLock()


def get_settings() -> Settings:
    global _SETTINGS
    with _LOCK:
        if _SETTINGS is None:
            _SETTINGS = load_settings()
        return _SETTINGS


def reset_settings() -> Settings:
    global _SETTINGS
    with _LOCK:
        _SETTINGS = None
        return get_settings()