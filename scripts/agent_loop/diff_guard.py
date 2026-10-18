"""Diff guard: refuse an agent branch whose changes leave the ticket's fence.

Runs after every agent step and before any push, and again as a CI check on
agent pull requests. The agent never holds push credentials, so a diff that
fails here never reaches the remote.

Usage:
  python scripts/agent_loop/diff_guard.py --task .governance/tasks/57.task.yaml --base origin/main

Step outputs: ok, violations
Exit code 1 on a violation when --strict is passed (for use as a CI check).
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from loop_lib import load_yaml, matches_any, run_paths, set_output


def changed_files(base: str) -> list[str]:
    merge_base = subprocess.run(["git", "merge-base", base, "HEAD"], check=True,
                                capture_output=True, text=True).stdout.strip()
    committed = subprocess.run(["git", "diff", "--name-only", merge_base, "HEAD"], check=True,
                               capture_output=True, text=True).stdout.split()
    pending = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], check=True,
                             capture_output=True, text=True).stdout.splitlines()
    return sorted(set(committed) | {ln[3:].split(" -> ")[-1] for ln in pending if ln.strip()})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--base", default="origin/main")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()

    task = load_yaml(Path(a.task))
    records = run_paths(str(task.get("id")))
    allowed = task.get("x-agent-loop", {}).get("allowed_paths", [])
    protected = task.get("ai_context", {}).get("do_not_modify", [])

    violations = []
    for f in changed_files(a.base):
        if matches_any(f, records):
            continue
        if matches_any(f, protected):
            violations.append(f"`{f}` is protected.")
        elif not matches_any(f, allowed):
            violations.append(f"`{f}` is outside the ticket's allowed paths.")

    set_output(ok=not violations, violations="\n".join(violations))
    for v in violations:
        print(f"::error::{v}")
    if violations and a.strict:
        sys.exit(1)


if __name__ == "__main__":
    main()
