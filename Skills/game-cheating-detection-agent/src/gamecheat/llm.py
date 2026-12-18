"""LLM client abstraction with retry, timeout and graceful fallback.

The skill harness in ``skills/main.md`` references WebSearch / WebFetch / Skill
tools that are provided by the Claude Code runtime. The Python engine itself is
deterministic and does not call an LLM, but production deployments may want to
plug a real model in for the advisory synthesis or for natural-language report
rendering. This module provides a provider-agnostic client with:

* a :class:`LLMRequest` / :class:`LLMResponse` contract;
* a pluggable :class:`BaseLLMProvider` interface;
* a deterministic :class:`LocalProvider` fallback that needs no network and no
  model - it returns the structured engine outputs verbatim, so the harness
  still produces a complete, evidence-backed report when the LLM is unavailable
  (degradation level 2-4, never silent);
* retry with exponential backoff, per-call timeout, and a graceful fallback
  chain.

The network providers (OpenAI / Anthropic / local HTTP) are *not* imported at
module load time; they are loaded lazily inside their provider constructors so
the package stays dependency-light and CI-safe.
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence

from .logging_utils import StructuredLogger, get_logger


# --------------------------------------------------------------------------- #
# Request / response contract
# --------------------------------------------------------------------------- #
@dataclass
class LLMRequest:
    prompt: str
    system: str = ""
    temperature: float = 0.2
    max_tokens: int = 1024
    timeout_seconds: float = 30.0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class LLMResponse:
    text: str
    ok: bool
    provider: str
    latency_ms: float = 0.0
    tokens_in: int = 0
    tokens_out: int = 0
    error: str = ""
    degraded: bool = False
    raw: Any = None


# --------------------------------------------------------------------------- #
# Provider interface
# --------------------------------------------------------------------------- #
class BaseLLMProvider:
    """Provider interface: turn an :class:`LLMRequest` into an :class:`LLMResponse`."""

    name: str = "base"

    def complete(self, request: LLMRequest) -> LLMResponse:  # pragma: no cover - abstract
        raise NotImplementedError


class LocalProvider(BaseLLMProvider):
    """Deterministic, network-free fallback provider.

    It never calls a model. When asked to "complete" a prompt it returns the
    structured engine output that was supplied via ``context_outputs`` (or a
    templated acknowledgement), flagged as ``degraded=True``. This is the
    graceful fallback used when no external LLM is configured or every external
    provider has failed.
    """

    name = "local"

    def __init__(self, context_outputs: Optional[Dict[str, Any]] = None) -> None:
        self.context_outputs = context_outputs or {}

    def complete(self, request: LLMRequest) -> LLMResponse:
        import json
        payload = self.context_outputs.get("verdict") or self.context_outputs
        text = json.dumps(payload, ensure_ascii=False, default=str) if payload else (
            "LLM unavailable; returning deterministic engine output (degraded)."
        )
        return LLMResponse(
            text=text, ok=True, provider=self.name, degraded=True,
            tokens_in=len(request.prompt) // 4, tokens_out=len(text) // 4,
        )


# --------------------------------------------------------------------------- #
# Client with retry + fallback chain
# --------------------------------------------------------------------------- #
class LLMClient:
    """An LLM client with retry, timeout and a graceful fallback chain.

    Parameters
    ----------
    providers:
        Ordered list of providers; the first that succeeds wins. A
        :class:`LocalProvider` is always appended if not already present so the
        client can never hard-fail.
    max_retries:
        Per-provider retry attempts on transient errors.
    base_retry_delay:
        Base delay (seconds) for exponential backoff.
    logger:
        Optional structured logger.
    """

    def __init__(
        self,
        providers: Optional[Sequence[BaseLLMProvider]] = None,
        max_retries: int = 2,
        base_retry_delay: float = 0.5,
        logger: Optional[StructuredLogger] = None,
    ) -> None:
        chain = list(providers or [])
        if not any(isinstance(p, LocalProvider) for p in chain):
            chain.append(LocalProvider())
        self.providers: List[BaseLLMProvider] = chain
        self.max_retries = max(0, int(max_retries))
        self.base_retry_delay = max(0.0, float(base_retry_delay))
        self.logger = logger or get_logger("gamecheat.llm")

    def complete(self, request: LLMRequest) -> LLMResponse:
        last_error = ""
        for provider in self.providers:
            attempt = 0
            while attempt <= self.max_retries:
                start = time.perf_counter()
                try:
                    resp = provider.complete(request)
                    resp.latency_ms = round((time.perf_counter() - start) * 1000.0, 3)
                    if resp.ok:
                        self.logger.info("llm.complete",
                                          provider=resp.provider, ok=True,
                                          attempt=attempt, degraded=resp.degraded)
                        return resp
                    last_error = resp.error or "provider returned ok=False"
                except Exception as exc:  # noqa: BLE001 - surfaced via fallback
                    last_error = f"{type(exc).__name__}: {exc}"
                attempt += 1
                if attempt <= self.max_retries:
                    delay = self.base_retry_delay * (2 ** (attempt - 1))
                    self.logger.warning("llm.retry",
                                         provider=provider.name, attempt=attempt,
                                         delay=delay, error=last_error)
                    time.sleep(delay)
            self.logger.warning("llm.provider_failed",
                                  provider=provider.name, error=last_error)
        # Should be unreachable because LocalProvider always succeeds.
        return LLMResponse(text="", ok=False, provider="none", error=last_error)


def build_default_client(context_outputs: Optional[Dict[str, Any]] = None,
                          logger: Optional[StructuredLogger] = None) -> LLMClient:
    """Build the default client: external providers (if configured) then local."""
    import os
    providers: List[BaseLLMProvider] = []
    api_key = os.environ.get("GAMECHEAT_LLM_API_KEY", "").strip()
    base_url = os.environ.get("GAMECHEAT_LLM_BASE_URL", "").strip()
    provider_kind = os.environ.get("GAMECHEAT_LLM_PROVIDER", "").strip().lower()
    if api_key and provider_kind in ("openai", "anthropic", "http"):
        providers.append(_load_external_provider(provider_kind, api_key, base_url))
    providers.append(LocalProvider(context_outputs=context_outputs))
    return LLMClient(providers=providers, logger=logger)


def _load_external_provider(kind: str, api_key: str,
                             base_url: str) -> BaseLLMProvider:
    """Lazily construct an external provider.

    Network provider implementations are intentionally minimal and import their
    SDK only when actually used, so the engine remains importable without those
    dependencies installed.
    """
    if kind == "http":
        return _HTTPProvider(base_url=base_url, api_key=api_key)
    if kind == "openai":
        return _OpenAICompatibleProvider(base_url=base_url, api_key=api_key,
                                            model=os.environ.get("GAMECHEAT_LLM_MODEL", "gpt-4o-mini"))
    if kind == "anthropic":
        return _AnthropicProvider(api_key=api_key,
                                    model=os.environ.get("GAMECHEAT_LLM_MODEL", "claude-3-5-sonnet-latest"))
    raise ValueError(f"unknown LLM provider kind {kind!r}")


# --------------------------------------------------------------------------- #
# Minimal network providers (lazy deps, used only in production)
# --------------------------------------------------------------------------- #
class _HTTPProvider(BaseLLMProvider):
    name = "http"

    def __init__(self, base_url: str, api_key: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key

    def complete(self, request: LLMRequest) -> LLMResponse:
        import json as _json
        import requests  # type: ignore
        payload = {
            "prompt": request.prompt,
            "system": request.system,
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
        }
        headers = {"Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"}
        r = requests.post(f"{self.base_url}/complete", json=payload,
                            headers=headers, timeout=request.timeout_seconds)
        r.raise_for_status()
        data = r.json()
        return LLMResponse(text=str(data.get("text", "")), ok=True,
                            provider=self.name,
                            tokens_in=int(data.get("tokens_in", 0)),
                            tokens_out=int(data.get("tokens_out", 0)))


class _OpenAICompatibleProvider(BaseLLMProvider):
    name = "openai"

    def __init__(self, base_url: str, api_key: str, model: str) -> None:
        self.base_url = base_url or "https://api.openai.com/v1"
        self.api_key = api_key
        self.model = model

    def complete(self, request: LLMRequest) -> LLMResponse:
        import requests  # type: ignore
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": request.system or "You are a precise assistant."},
                {"role": "user", "content": request.prompt},
            ],
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
        }
        headers = {"Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"}
        r = requests.post(f"{self.base_url}/chat/completions", json=payload,
                            headers=headers, timeout=request.timeout_seconds)
        r.raise_for_status()
        data = r.json()
        text = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        return LLMResponse(text=text, ok=True, provider=self.name,
                            tokens_in=int(usage.get("prompt_tokens", 0)),
                            tokens_out=int(usage.get("completion_tokens", 0)))


class _AnthropicProvider(BaseLLMProvider):
    name = "anthropic"

    def __init__(self, api_key: str, model: str) -> None:
        self.api_key = api_key
        self.model = model

    def complete(self, request: LLMRequest) -> LLMResponse:
        import requests  # type: ignore
        payload = {
            "model": self.model,
            "max_tokens": request.max_tokens,
            "temperature": request.temperature,
            "system": request.system or "You are a precise assistant.",
            "messages": [{"role": "user", "content": request.prompt}],
        }
        headers = {"x-api-key": self.api_key, "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json"}
        r = requests.post("https://api.anthropic.com/v1/messages", json=payload,
                            headers=headers, timeout=request.timeout_seconds)
        r.raise_for_status()
        data = r.json()
        text = "".join(b.get("text", "") for b in data.get("content", []))
        usage = data.get("usage", {})
        return LLMResponse(text=text, ok=True, provider=self.name,
                            tokens_in=int(usage.get("input_tokens", 0)),
                            tokens_out=int(usage.get("output_tokens", 0)))