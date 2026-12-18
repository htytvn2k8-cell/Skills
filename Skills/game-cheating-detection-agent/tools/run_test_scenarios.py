"""run_test_scenarios.py -- Skill 212: game-cheating-exploit-detection

Production-grade validator with two layers:
1. Structural & content validation of the markdown skill (8-File Contract).
2. Behavioural validation: runs the executable engine over the JSON fixtures
   in tests/fixtures and asserts expected verdicts + all quality gates pass.

Exit code 0 = all checks pass, non-zero = failures.  Run::

    python tools/run_test_scenarios.py
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from gamecheat.harness import Harness  # noqa: E402
from gamecheat.skills import register_builtin_skills  # noqa: E402
from gamecheat.tools import register_builtin_tools  # noqa: E402
from gamecheat.router import Router  # noqa: E402
from gamecheat.orchestrator import Orchestrator  # noqa: E402
sys.path.insert(0, str(ROOT))
from config import get_settings  # noqa: E402

checks_passed = 0
checks_failed = 0
failures: list[str] = []


def ok(label: str, detail: str = "") -> None:
    global checks_passed
    checks_passed += 1


def fail(label: str, detail: str = "") -> None:
    global checks_failed
    checks_failed += 1
    failures.append(f"{label}: {detail}")


def require(cond: bool, label: str, detail: str = "") -> None:
    (ok if cond else fail)(label, detail)


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8") if p.exists() else ""


# --------------------------------------------------------------------------- #
# Layer 1: structural validation
# --------------------------------------------------------------------------- #
def validate_structure() -> None:
    REQUIRED = [
        "CLAUDE.md", "PROJECT-detail.md", "PROJECT-DEVELOPMENT-PHASE-TRACKING.md",
        "README.md", "SECOND-KNOWLEDGE-BRAIN.md", "skills/main.md",
        "tools/knowledge_updater.py", "tools/test_knowledge_updater.py",
        "tools/run_test_scenarios.py", "tools/validate_project.py",
        "tests/test-scenarios.md", "tests/TEST_RESULTS.md",
    ]
    for f in REQUIRED:
        require((ROOT / f).exists(), f"file present: {f}")

    subs = sorted((ROOT / "skills").glob("sub-*.md"))
    require(len(subs) >= 5, "at least 5 sub-skills", f"found {len(subs)}")
    expected = {"sub-gather-requirements", "sub-evidence-collector", "sub-core-analysis",
                "sub-knowledge-updater", "sub-advisor"}
    require({s.stem for s in subs} == expected, "sub-skill set")

    fm = re.compile(r"^---\s*\n(.*?\n)---", re.S)
    for s in subs:
        txt = read(s)
        m = fm.search(txt)
        require(bool(m), f"{s.name}: frontmatter")
        if m:
            require("name:" in m.group(1) and "description:" in m.group(1), f"{s.name}: name+description")
        for sec in ["Role & Persona", "Workflow", "Output Format", "Quality Gates"]:
            require(sec in txt, f"{s.name}: section {sec}")

    main_txt = read(ROOT / "skills/main.md")
    for sec in ["Role & Persona", "Quality Gates", "Graceful Degradation", "Pre-Flight"]:
        require(sec in main_txt, f"main.md: section {sec}")
    require("limitation" in main_txt.lower(), "main.md: limitation banner")
    for g in ["U1", "U2", "U3", "U4", "U5", "U6", "G1", "G2", "G3", "G4"]:
        require(g in main_txt, f"main.md: gate {g}")

    adv = read(ROOT / "skills/sub-advisor.md")
    for v in ["Confirmed Cheat/Exploit", "Suspicious (needs review)", "No Evidence", "Inconclusive"]:
        require(v in adv or v in main_txt, f"verdict present: {v}")

    brain = read(ROOT / "SECOND-KNOWLEDGE-BRAIN.md")
    require("Tier 1" in brain and "Tier 4" in brain, "brain: evidence tiers")
    dois = re.findall(r"10\.\d{4,9}/[^\s|?#]+", brain)
    require(len(dois) >= 4, "brain: >=4 valid DOI refs", f"found {len(dois)}")
    require("## 4. Authoritative Data Sources" in brain, "brain: data sources section")
    require("## 6. Self-Update Protocol" in brain, "brain: self-update protocol")

    sc = read(ROOT / "tests/test-scenarios.md")
    require(sc.count("Scenario") >= 5, "scenarios: >=5")
    require("degraded" in sc.lower() or "missing" in sc.lower(), "scenarios: degraded case")
    require("conflict" in sc.lower() or "compare" in sc.lower() or "comparison" in sc.lower(), "scenarios: comparison/conflict case")
    for g in ["G1", "G2", "G3"]:
        require(g in sc, f"scenarios: gate {g}")

    pdpt = read(ROOT / "PROJECT-DEVELOPMENT-PHASE-TRACKING.md")
    require("100%" in pdpt, "PDPT: 100% markers")
    pd = read(ROOT / "PROJECT-detail.md")
    require("Harness Architecture" in pd and "Idea (Vietnamese)" in pd, "PROJECT-detail: key sections")
    readme = read(ROOT / "README.md")
    require("Usage" in readme, "README: usage")


# --------------------------------------------------------------------------- #
# Layer 1b: flexible agent architecture validation
# --------------------------------------------------------------------------- #
def validate_architecture() -> None:
    # modular skill registry mirrors the markdown sub-skills
    reg = register_builtin_skills()
    require(set(reg.names()) == {
        "sub-gather-requirements", "sub-evidence-collector", "sub-core-analysis",
        "sub-knowledge-updater", "sub-advisor",
    }, "registry: 5 built-in skills", f"got {sorted(reg.names())}")
    issues = reg.validate_against_markdown(ROOT / "skills")
    require(not issues, "registry: markdown parity", "; ".join(issues))

    # rich tool registry
    treg = register_builtin_tools()
    require(set(treg.names()) == {
        "telemetry_loader", "knowledge_brain_reader", "gate_runner", "report_writer",
    }, "tools: 4 built-in tools", f"got {sorted(treg.names())}")

    # router plans the canonical 5-step chain
    plan = Router().plan("check player for aimbot")
    require(plan.skill_names() == [
        "sub-gather-requirements", "sub-evidence-collector",
        "sub-core-analysis", "sub-knowledge-updater", "sub-advisor",
    ], "router: canonical plan", f"got {plan.skill_names()}")

    # orchestrator produces a valid, gate-passing report identical to the harness
    tele = load_telemetry(ROOT / "tests" / "fixtures" / "aimbot.json")
    from gamecheat.logging_utils import StructuredLogger
    import io as _io
    _quiet = StructuredLogger(stream=_io.StringIO(), level="ERROR")
    o_report = Orchestrator(logger=_quiet).run(tele, request_text="aimbot")
    require(o_report.verdict.conclusion == "Confirmed Cheat/Exploit",
            "orchestrator: aimbot verdict", o_report.verdict.conclusion)
    require(o_report.all_gates_passed(), "orchestrator: gates pass",
            [g.gate_id for g in o_report.gates if not g.passed])

    # top-level config loads and exposes typed settings
    s = get_settings()
    require(s.app_name == "game-cheating-exploit-detection", "config: app_name")
    require(s.feature_flags.enable_router is True, "config: router flag")

    # new modular directories exist
    for d in ["config", "scripts", "references", "assets", "SKILL.md"]:
        require((ROOT / d).exists(), f"structure present: {d}")
    for f in ["src/gamecheat/router.py", "src/gamecheat/hooks.py",
              "src/gamecheat/orchestrator.py", "src/gamecheat/context.py",
              "src/gamecheat/llm.py", "src/gamecheat/logging_utils.py",
              "src/gamecheat/skills/registry.py", "src/gamecheat/agents/specialized.py",
              "src/gamecheat/tools/builtin.py",
              "assets/schemas/telemetry.schema.json",
              "assets/schemas/report.schema.json",
              "references/rag_context.md",
              "scripts/setup_local.py"]:
        require((ROOT / f).exists(), f"architecture file present: {f}")


# --------------------------------------------------------------------------- #
# Layer 2: behavioural validation over fixtures
# --------------------------------------------------------------------------- #
EXPECTED = {
    "aimbot": "Confirmed Cheat/Exploit",
    "clean": "No Evidence",
    "wallhack": "Confirmed Cheat/Exploit",
    "macro": ("Confirmed Cheat/Exploit", "Suspicious (needs review)"),
    "memory": "Confirmed Cheat/Exploit",
    "dupe": "Confirmed Cheat/Exploit",
    "oob": "Confirmed Cheat/Exploit",
    "economy": "Confirmed Cheat/Exploit",
    "minimal": "Inconclusive",
}


def load_telemetry(path: Path):
    from gamecheat.__main__ import _load_telemetry
    return _load_telemetry(path)


def validate_behaviour() -> None:
    harness = Harness()
    fixtures_dir = ROOT / "tests" / "fixtures"
    for name, expected in EXPECTED.items():
        fp = fixtures_dir / f"{name}.json"
        require(fp.exists(), f"fixture present: {name}")
        if not fp.exists():
            continue
        tele = load_telemetry(fp)
        report = harness.run(tele, request_text=name)
        verdict = report.verdict.conclusion
        ok_expected = verdict == expected if isinstance(expected, str) else verdict in expected
        require(ok_expected, f"fixture {name}: verdict", f"got {verdict}, expected {expected}")
        failed_gates = [g.gate_id for g in report.gates if not g.passed]
        # minimal may surface limitations but no hard gate failure
        require(not failed_gates, f"fixture {name}: gates pass", f"failed {failed_gates}")
        # every gate id present
        gate_ids = {g.gate_id for g in report.gates}
        require(gate_ids == {"U1", "U2", "U3", "U4", "U5", "U6", "G1", "G2", "G3", "G4", "ADV"},
                f"fixture {name}: all gates run", f"got {gate_ids}")


def main() -> int:
    print("[run_test_scenarios] layer 1: structure ...")
    validate_structure()
    print("[run_test_scenarios] layer 1b: agent architecture ...")
    validate_architecture()
    print("[run_test_scenarios] layer 2: behaviour over fixtures ...")
    validate_behaviour()
    total = checks_passed + checks_failed
    print(f"[run_test_scenarios] {checks_passed}/{total} checks passed")
    if failures:
        for f in failures:
            print("  - FAIL " + f)
        return 1
    print("[OK] all checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())