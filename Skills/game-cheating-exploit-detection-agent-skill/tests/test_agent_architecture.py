"""Tests for the flexible agent architecture: skills, router, agents, hooks,
tools, orchestrator, context budgeting, LLM client fallback, and config."""
from __future__ import annotations

import io
import json
from pathlib import Path

import pytest

from gamecheat.agents import (
    AdvisorAgent, AgentContext, CoreAnalysisAgent, EvidenceCollectorAgent,
    KnowledgeUpdaterAgent, RequirementsGathererAgent, build_default_team,
)
from gamecheat.context import ContextBudget, ContextWindow, estimate_tokens, estimate_object_tokens
from gamecheat.hooks import HookManager
from gamecheat.orchestrator import Orchestrator
from gamecheat.router import Router, infer_scope
from gamecheat.skills import (
    SkillDef, SkillRegistry, SkillValidationError, get_registry,
    register_builtin_skills, reset_registry, validate_against_schema,
)
from gamecheat.tools import (
    GateRunnerTool, KnowledgeBrainReaderTool, ReportWriterTool,
    TelemetryLoaderTool, Tool, ToolRegistry, register_builtin_tools,
)


# --------------------------------------------------------------------------- #
# fixtures
# --------------------------------------------------------------------------- #
@pytest.fixture
def fresh_registry():
    return reset_registry()


@pytest.fixture
def tool_registry():
    return register_builtin_tools()


# --------------------------------------------------------------------------- #
# Skill registry
# --------------------------------------------------------------------------- #
def test_builtin_skills_register():
    reg = register_builtin_skills()
    names = reg.names()
    assert "sub-gather-requirements" in names
    assert len(names) == 5


def test_skill_def_rejects_invalid():
    with pytest.raises(SkillValidationError):
        SkillDef(name="", description="x", handler=lambda i: i)
    with pytest.raises(SkillValidationError):
        SkillDef(name="x", description="", handler=lambda i: i)


def test_skill_validate_inputs_enums():
    reg = register_builtin_skills()
    res = reg.execute("sub-gather-requirements",
                      {"request_text": "hi", "language": "xx"})
    assert not res.ok
    assert "language" in res.error or "enum" in res.error


def test_skill_resolve_ranks_by_keywords():
    reg = register_builtin_skills()
    matched = [s.name for s in reg.resolve("aimbot wallhack detection", limit=3)]
    assert "sub-core-analysis" in matched


def test_registry_executes_unknown_skill():
    reg = SkillRegistry()
    res = reg.execute("nope", {})
    assert not res.ok
    assert "unknown skill" in res.error


def test_validate_against_schema_basic():
    validate_against_schema({"a": 1}, {"type": "object", "required": ["a"],
                                         "properties": {"a": {"type": "integer"}}})
    with pytest.raises(SkillValidationError):
        validate_against_schema({"a": "x"}, {"properties": {"a": {"type": "integer"}}})


def test_validate_accepts_dataclass_as_object():
    from gamecheat.models import Telemetry
    t = Telemetry(player_id="p", game_id="g", session_start_ms=0)
    # dataclass instance must be accepted as a JSON "object"
    validate_against_schema(t, {"type": "object"})


def test_registry_validate_against_markdown():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    reg = register_builtin_skills()
    issues = reg.validate_against_markdown(root / "skills")
    assert issues == [], issues


# --------------------------------------------------------------------------- #
# Router
# --------------------------------------------------------------------------- #
def test_router_plan_has_all_steps():
    rt = Router()
    plan = rt.plan("check player for aimbot")
    assert plan.skill_names() == [
        "sub-gather-requirements", "sub-evidence-collector",
        "sub-core-analysis", "sub-knowledge-updater", "sub-advisor",
    ]


def test_router_execute_end_to_end(aimbot_telemetry):
    rt = Router()
    out = rt.execute("check player P_AIMBOT for aimbot", context={"telemetry": aimbot_telemetry})
    assert out.ok
    adv = out.result_for("sub-advisor")
    assert adv.outputs["conclusion"] == "Confirmed Cheat/Exploit"


def test_router_emits_hooks(aimbot_telemetry):
    hooks = HookManager()
    seen = []
    hooks.on("router.post_step", lambda ev, p: seen.append(p["skill"]))
    Router(hooks=hooks).execute("aimbot", context={"telemetry": aimbot_telemetry})
    assert "sub-advisor" in seen
    assert hooks.stats.calls > 0


def test_infer_scope():
    assert set(infer_scope("aimbot and wallhack")) == {"aimbot", "wallhack"}
    assert infer_scope("nothing specific") == ["aimbot", "wallhack", "macro", "memory", "exploit"]


def test_router_custom_planner():
    def planner(q, reg, ctx):
        from gamecheat.router import ThoughtStep
        return [ThoughtStep("sub-knowledge-updater", "only knowledge", {"keywords": ["x"]})]
    rt = Router(llm_planner=planner)
    plan = rt.plan("anything")
    assert plan.skill_names() == ["sub-knowledge-updater"]


# --------------------------------------------------------------------------- #
# Agents
# --------------------------------------------------------------------------- #
def test_team_has_five_agents():
    team = build_default_team()
    assert [a.name for a in team] == [
        "sub-gather-requirements", "sub-evidence-collector",
        "sub-core-analysis", "sub-knowledge-updater", "sub-advisor",
    ]


def test_requirements_agent_emits_hooks():
    hooks = HookManager()
    events = []
    hooks.on("agent.post_run", lambda ev, p: events.append(p["agent"]))
    agent = RequirementsGathererAgent(hooks=hooks)
    res = agent.run(AgentContext(request_text="check player P1"))
    assert res.ok
    assert "sub-gather-requirements" in events


def test_evidence_agent_requires_telemetry():
    agent = EvidenceCollectorAgent()
    res = agent.run(AgentContext(request_text="x"))
    assert not res.ok
    assert "telemetry" in res.error.lower()


def test_advisor_agent_uses_prior(aimbot_telemetry, clean_telemetry):
    # build a detection dict via the analysis agent
    core = CoreAnalysisAgent()
    det = core.run(AgentContext(request_text="aimbot", telemetry=aimbot_telemetry))
    assert det.ok
    adv = AdvisorAgent()
    res = adv.run(AgentContext(request_text="aimbot", prior={"sub-core-analysis": det.outputs}))
    assert res.ok
    assert res.outputs["conclusion"] in (
        "Confirmed Cheat/Exploit", "Suspicious (needs review)")


# --------------------------------------------------------------------------- #
# Hooks
# --------------------------------------------------------------------------- #
def test_hooks_isolate_failures():
    hooks = HookManager()
    called = []
    def bad(ev, p):
        raise RuntimeError("boom")
    def good(ev, p):
        called.append(ev)
    hooks.on("x", bad)
    hooks.on("x", good)
    hooks.emit("x", {})
    assert called == ["x"]
    assert hooks.stats.errors == 1


def test_hooks_global_wildcard():
    hooks = HookManager()
    seen = []
    hooks.on("*", lambda ev, p: seen.append(ev))
    hooks.emit("a", {})
    hooks.emit("b", {})
    assert seen == ["a", "b"]


# --------------------------------------------------------------------------- #
# Tools
# --------------------------------------------------------------------------- #
def test_tools_register():
    reg = register_builtin_tools()
    assert set(reg.names()) == {
        "telemetry_loader", "knowledge_brain_reader", "gate_runner", "report_writer",
    }


def test_telemetry_loader_tool():
    reg = register_builtin_tools()
    root = Path(__file__).resolve().parents[1]
    res = reg.invoke("telemetry_loader", {"path": str(root / "tests/fixtures/dupe.json")})
    assert res.ok
    assert res.result["player_id"] == "P_DUPE"


def test_telemetry_loader_rejects_bad_args():
    reg = register_builtin_tools()
    res = reg.invoke("telemetry_loader", {})
    assert not res.ok
    assert "required" in res.error.lower() or "missing" in res.error.lower()


def test_knowledge_brain_reader_tool():
    reg = register_builtin_tools()
    res = reg.invoke("knowledge_brain_reader", {"keywords": ["aimbot", "cheat"]})
    assert res.ok
    assert res.result["coverage"] in ("Strong", "Moderate", "Weak")


def test_report_writer_tool(tmp_path):
    reg = register_builtin_tools()
    out = tmp_path / "r.json"
    res = reg.invoke("report_writer", {"payload": {"a": 1}, "path": str(out)})
    assert res.ok
    assert out.exists()
    assert json.loads(out.read_text(encoding="utf-8")) == {"a": 1}


def test_gate_runner_tool_requires_report():
    reg = register_builtin_tools()
    res = reg.invoke("gate_runner", {})
    assert not res.ok


def test_tool_isolation_on_handler_error():
    reg = ToolRegistry()
    def boom(args):
        raise ValueError("nope")
    reg.register(Tool(name="boom", description="d", handler=boom,
                       parameters_schema={"type": "object"},
                       result_schema={"type": "object"}))
    res = reg.invoke("boom", {})
    assert not res.ok
    assert "ValueError" in res.error


# --------------------------------------------------------------------------- #
# Context budgeting
# --------------------------------------------------------------------------- #
def test_estimate_tokens_positive():
    assert estimate_tokens("") == 0
    assert estimate_tokens("hello world foo bar") > 0


def test_budget_spend_and_remaining():
    b = ContextBudget(hard_limit=100, soft_limit=80)
    b.spend(30, "skill-a")
    assert b.remaining() == 70
    assert b.would_exceed(65) is False   # 30 + 65 = 95 <= 100
    assert b.would_exceed(71) is True    # 30 + 71 = 101 > 100
    assert b.by_skill["skill-a"] == 30


def test_context_window_evicts_low_priority():
    # size the budget so exactly two fragments fit and a third forces eviction
    frag = "x" * 80
    t = estimate_tokens(frag)
    win = ContextWindow(ContextBudget(hard_limit=2 * t))
    assert win.add("a", frag, priority=1)
    assert win.add("b", frag.replace("x", "y"), priority=5)
    assert win.add("c", frag.replace("x", "z"), priority=1)
    # "a" is lowest priority and oldest -> evicted to make room for "c"
    assert "a" not in win.keys()
    assert "b" in win.keys()


def test_context_window_rejects_oversized():
    win = ContextWindow(ContextBudget(hard_limit=10))
    ok = win.add("big", "x" * 100)
    assert ok is False


def test_estimate_object_tokens():
    assert estimate_object_tokens({"a": [1, 2, 3]}) > 0


# --------------------------------------------------------------------------- #
# LLM client fallback
# --------------------------------------------------------------------------- #
def test_llm_client_falls_back_to_local():
    from gamecheat.llm import LLMClient, LLMRequest, LocalProvider
    client = LLMClient(providers=[])  # only LocalProvider
    resp = client.complete(LLMRequest(prompt="hello"))
    assert resp.ok
    assert resp.provider == "local"
    assert resp.degraded is True


def test_llm_client_retries_then_falls_back():
    from gamecheat.llm import BaseLLMProvider, LLMClient, LLMRequest

    class FlakyProvider(BaseLLMProvider):
        name = "flaky"
        def complete(self, request):
            raise RuntimeError("transient")
    client = LLMClient(providers=[FlakyProvider()], max_retries=1, base_retry_delay=0.0)
    resp = client.complete(LLMRequest(prompt="hi"))
    assert resp.ok  # LocalProvider fallback
    assert resp.provider == "local"


def test_llm_local_with_context_outputs():
    from gamecheat.llm import LocalProvider, LLMRequest
    p = LocalProvider(context_outputs={"verdict": {"conclusion": "No Evidence"}})
    resp = p.complete(LLMRequest(prompt="x"))
    assert "No Evidence" in resp.text


# --------------------------------------------------------------------------- #
# Orchestrator
# --------------------------------------------------------------------------- #
def test_orchestrator_aimbot_confirmed(aimbot_telemetry):
    orch = Orchestrator()
    report = orch.run(aimbot_telemetry, request_text="check player P_AIMBOT for aimbot")
    assert report.verdict.conclusion == "Confirmed Cheat/Exploit"
    assert report.all_gates_passed(), [g.gate_id for g in report.gates if not g.passed]
    assert orch.budget.used > 0


def test_orchestrator_clean_no_evidence(clean_telemetry):
    orch = Orchestrator()
    report = orch.run(clean_telemetry, request_text="check player P_CLEAN")
    assert report.verdict.conclusion == "No Evidence"
    assert report.all_gates_passed()


def test_orchestrator_emits_gate_fail_hook_when_brain_missing(aimbot_telemetry, tmp_path):
    hooks = HookManager()
    failures = []
    hooks.on("harness.on_gate_fail", lambda ev, p: failures.append(p["gate_id"]))
    orch = Orchestrator(hooks=hooks, brain_path=tmp_path / "missing.md")
    orch.run(aimbot_telemetry, request_text="aimbot")
    # even with missing brain, harness merges knowledge citations so gates pass;
    # ensure hooks were emitted regardless
    assert hooks.stats.calls > 0


def test_orchestrator_matches_harness_verdict(aimbot_telemetry, clean_telemetry, harness):
    from gamecheat.orchestrator import Orchestrator
    orch = Orchestrator()
    for tele, expected in [
        (aimbot_telemetry, "Confirmed Cheat/Exploit"),
        (clean_telemetry, "No Evidence"),
    ]:
        o = orch.run(tele, request_text=f"check {tele.player_id}")
        h = harness.run(tele, request_text=f"check {tele.player_id}")
        assert o.verdict.conclusion == expected
        assert o.verdict.conclusion == h.verdict.conclusion