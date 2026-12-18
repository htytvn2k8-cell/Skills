"""Local setup routine for the game-cheating-exploit-detection project.

Idempotent one-shot bootstrap that prepares a fresh checkout for development
and production use:

1. ensure required directories exist (logs, data, .cache);
2. copy the bundled skill markdown into a user skill directory (optional, via
   ``--skills-dir``);
3. verify the engine self-check passes and the knowledge brain parses;
4. print a readiness summary.

Run::

    python scripts/setup_local.py
    python scripts/setup_local.py --skills-dir ~/.claude/skills
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

REQUIRED_DIRS = ("logs", "data", ".cache")


def ensure_dirs() -> list:
    created = []
    for d in REQUIRED_DIRS:
        p = ROOT / d
        if not p.exists():
            p.mkdir(parents=True)
            created.append(str(p))
    return created


def install_skills(target: Path) -> int:
    """Copy skills/*.md into ``target`` (creating it if needed)."""
    src = ROOT / "skills"
    if not src.is_dir():
        return 0
    target.mkdir(parents=True, exist_ok=True)
    n = 0
    for md in sorted(src.glob("*.md")):
        shutil.copy2(md, target / md.name)
        n += 1
    return n


def verify_engine() -> tuple:
    try:
        from gamecheat.hooks import HookManager  # noqa: F401
        from gamecheat.router import Router  # noqa: F401
        from gamecheat.skills import register_builtin_skills  # noqa: F401
        from gamecheat.tools import register_builtin_tools  # noqa: F401
    except Exception as exc:  # noqa: BLE001
        return False, f"engine import failed: {exc}"
    import subprocess
    r = subprocess.run([sys.executable, "-m", "gamecheat", "selfcheck"],
                        capture_output=True, text=True, cwd=str(ROOT))
    if r.returncode != 0:
        return False, f"selfcheck failed: {r.stderr.strip()[:200]}"
    return True, "engine selfcheck OK"


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Bootstrap the project for local use.")
    p.add_argument("--skills-dir", default="", help="optional target dir to install skill .md files into")
    p.add_argument("--quiet", action="store_true")
    args = p.parse_args(argv)

    created = ensure_dirs()
    ok, msg = verify_engine()
    n_skills = 0
    if args.skills_dir:
        n_skills = install_skills(Path(args.skills_dir).expanduser())

    if not args.quiet:
        print(f"[setup] created dirs: {created or 'none'}")
        print(f"[setup] engine: {msg}")
        if args.skills_dir:
            print(f"[setup] installed {n_skills} skill file(s) into {args.skills_dir}")
        print("[setup] ready.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())