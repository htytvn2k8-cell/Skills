"""validate_project.py -- Skill 212: game-cheating-exploit-detection

Validates the 8-File Contract and the production-grade structure of the skill.

Exit code 0 = all checks pass, non-zero = failures.  Run::

    python tools/validate_project.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_FILES = [
    "CLAUDE.md",
    "PROJECT-detail.md",
    "PROJECT-DEVELOPMENT-PHASE-TRACKING.md",
    "README.md",
    "SECOND-KNOWLEDGE-BRAIN.md",
    "SKILL.md",
    "LICENSE",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "CODE_OF_CONDUCT.md",
    "requirements.txt",
    "pyproject.toml",
    "skills/main.md",
    "tools/knowledge_updater.py",
    "tools/test_knowledge_updater.py",
    "tools/run_test_scenarios.py",
    "tools/validate_project.py",
    "tests/test-scenarios.md",
    "tests/TEST_RESULTS.md",
]

REQUIRED_SUBS = {
    "sub-gather-requirements",
    "sub-evidence-collector",
    "sub-core-analysis",
    "sub-knowledge-updater",
    "sub-advisor",
}

REQUIRED_ENGINE = [
    "src/gamecheat/__init__.py",
    "src/gamecheat/config.py",
    "src/gamecheat/models.py",
    "src/gamecheat/harness.py",
    "src/gamecheat/analysis.py",
    "src/gamecheat/advisor.py",
    "src/gamecheat/quality_gates.py",
    "src/gamecheat/knowledge.py",
    "src/gamecheat/detectors/aim.py",
    "src/gamecheat/detectors/wallhack.py",
    "src/gamecheat/detectors/macro.py",
    "src/gamecheat/detectors/memory.py",
    "src/gamecheat/detectors/exploit.py",
    "src/gamecheat/router.py",
    "src/gamecheat/hooks.py",
    "src/gamecheat/orchestrator.py",
    "src/gamecheat/context.py",
    "src/gamecheat/llm.py",
    "src/gamecheat/logging_utils.py",
    "src/gamecheat/skills/__init__.py",
    "src/gamecheat/skills/registry.py",
    "src/gamecheat/skills/builtin.py",
    "src/gamecheat/agents/__init__.py",
    "src/gamecheat/agents/base.py",
    "src/gamecheat/agents/specialized.py",
    "src/gamecheat/tools/__init__.py",
    "src/gamecheat/tools/base.py",
    "src/gamecheat/tools/builtin.py",
    "config/__init__.py",
    "config/settings.py",
    "config/settings.yaml",
    "scripts/setup_local.py",
    "scripts/seed_knowledge.py",
    "scripts/ingest_telemetry.py",
    "scripts/run_cron.py",
    "references/domain_glossary.md",
    "references/detection_methods.md",
    "references/rag_context.md",
    "assets/schemas/telemetry.schema.json",
    "assets/schemas/report.schema.json",
    "assets/schemas/tools.schema.json",
    "assets/diagrams/architecture.mmd",
    "assets/diagrams/harness_flow.mmd",
]

passed = 0
failed = 0
failures: list[str] = []


def ok(label: str, detail: str = "") -> None:
    global passed
    passed += 1


def fail(label: str, detail: str = "") -> None:
    global failed
    failed += 1
    failures.append(f"{label}: {detail}")


def require(cond: bool, label: str, detail: str = "") -> None:
    (ok if cond else fail)(label, detail)


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8") if p.exists() else ""


def main() -> int:
    # 1. file presence
    for f in REQUIRED_FILES:
        require((ROOT / f).exists(), f"file present: {f}")
    for f in REQUIRED_ENGINE:
        require((ROOT / f).exists(), f"engine file present: {f}")

    # 2. sub-skills
    subs = sorted((ROOT / "skills").glob("sub-*.md"))
    got = {s.stem for s in subs}
    require(got == REQUIRED_SUBS, "sub-skill set", f"got {got}")

    fm = re.compile(r"^---\s*\n(.*?\n)---", re.S)
    for s in subs:
        txt = read(s)
        m = fm.search(txt)
        require(bool(m), f"{s.name}: frontmatter")
        if m:
            require("name:" in m.group(1) and "description:" in m.group(1), f"{s.name}: name+description")
        for sec in ["Role & Persona", "Workflow", "Output Format", "Quality Gates"]:
            require(sec in txt, f"{s.name}: section {sec}")

    # 3. main harness
    main_txt = read(ROOT / "skills/main.md")
    for sec in ["Role & Persona", "Quality Gates", "Graceful Degradation", "Pre-Flight"]:
        require(sec in main_txt, f"main.md: section {sec}")
    for g in ["U1", "U2", "U3", "U4", "U5", "U6", "G1", "G2", "G3", "G4"]:
        require(g in main_txt, f"main.md: gate {g}")
    require("limitation" in main_txt.lower(), "main.md: limitation banner")

    # 4. verdicts
    adv = read(ROOT / "skills/sub-advisor.md")
    for v in ["Confirmed Cheat/Exploit", "Suspicious (needs review)", "No Evidence", "Inconclusive"]:
        require(v in adv or v in main_txt, f"verdict present: {v}")

    # 5. knowledge brain
    brain = read(ROOT / "SECOND-KNOWLEDGE-BRAIN.md")
    require("Tier 1" in brain and "Tier 4" in brain, "brain: evidence tiers")
    dois = re.findall(r"10\.\d{4,9}/[^\s|?#]+", brain)
    require(len(dois) >= 4, "brain: >=4 valid DOI refs", f"found {len(dois)}")
    require("## 4. Authoritative Data Sources" in brain, "brain: data sources section")
    require("## 6. Self-Update Protocol" in brain, "brain: self-update protocol")

    # 6. knowledge_updater
    ku = read(ROOT / "tools/knowledge_updater.py")
    for token in ["KNOWLEDGE_CONFIG", "compute_hash", "score_entry", "--dry-run", "--selftest"]:
        require(token in ku, f"knowledge_updater: {token}")

    # 7. flexible agent architecture (registry + router + tools)
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "src"))
    try:
        from gamecheat.skills import register_builtin_skills
        from gamecheat.tools import register_builtin_tools
        from gamecheat.router import Router
        sreg = register_builtin_skills()
        require(len(sreg.names()) == 5, "registry: 5 skills", str(sreg.names()))
        treg = register_builtin_tools()
        require(len(treg.names()) == 4, "tools: 4 tools", str(treg.names()))
        plan = Router().plan("aimbot")
        require(len(plan.steps) == 5, "router: 5-step plan", str(plan.skill_names()))
        issues = sreg.validate_against_markdown(ROOT / "skills")
        require(not issues, "registry: markdown parity", "; ".join(issues))
        from config import get_settings
        require(get_settings().app_name == "game-cheating-exploit-detection", "config: loads")
    except Exception as exc:
        require(False, "architecture imports", str(exc))

    # 8. engine importable + selfcheck
    import subprocess, os
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    r = subprocess.run([sys.executable, "-m", "gamecheat", "selfcheck"],
                      capture_output=True, text=True, env=env, cwd=str(ROOT))
    require(r.returncode == 0, "engine selfcheck", r.stderr.strip()[:200])

    # 8. PDPT 100% + PROJECT-detail
    pdpt = read(ROOT / "PROJECT-DEVELOPMENT-PHASE-TRACKING.md")
    require("100%" in pdpt, "PDPT: 100% markers")
    require("Phase 5" in pdpt, "PDPT: Phase 5")
    pd = read(ROOT / "PROJECT-detail.md")
    require("Harness Architecture" in pd and "Idea (Vietnamese)" in pd, "PROJECT-detail: key sections")
    readme = read(ROOT / "README.md")
    require("Usage" in readme, "README: usage")

    total = passed + failed
    print(f"[validate_project] {passed}/{total} checks passed")
    if failures:
        for f in failures:
            print("  - FAIL " + f)
        return 1
    print("[OK] 8-File Contract + production structure validated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())