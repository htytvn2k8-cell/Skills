"""Cron-friendly wrapper for the periodic knowledge crawl.

Wraps ``tools/knowledge_updater.py`` with sane defaults for unattended runs:
writes a timestamped line to the configured log, captures exit status, and
rotates logs by appending the date. Designed for the schedule documented in
``CLAUDE.md``.

Run::

    python scripts/run_cron.py                  # full crawl
    python scripts/run_cron.py --news-only      # daily news-only crawl
    python scripts/run_cron.py --dry-run        # preview, no writes
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from config import get_settings  # noqa: E402


def run(argv=None) -> int:
    settings = get_settings()
    logs_dir = (ROOT / settings.logs_dir)
    logs_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    updater = ROOT / "tools" / "knowledge_updater.py"
    if not updater.exists():
        print(f"[cron] {updater} not found", file=sys.stderr)
        return 2

    cmd = [sys.executable, str(updater)]
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("--news-only", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--keywords", default="")
    known, _ = p.parse_known_args(argv)
    if known.news_only:
        cmd.append("--news-only")
    if known.dry_run:
        cmd.append("--dry-run")
    if known.keywords:
        cmd += ["--keywords", known.keywords]

    mode = "news" if known.news_only else ("dry-run" if known.dry_run else "full")
    log_path = logs_dir / ("knowledge_news.log" if known.news_only else "knowledge_update.log")
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT))

    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(f"\n=== [{ts}] cron {mode} exit={proc.returncode} ===\n")
        fh.write(proc.stdout)
        if proc.stderr:
            fh.write("\n--- stderr ---\n")
            fh.write(proc.stderr)

    print(f"[cron] {mode} exit={proc.returncode} log={log_path}")
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(run())