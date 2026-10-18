"""Shared helpers for the SDD++ agent loop scripts.

Deterministic code only. Nothing in this directory calls a model. The workflow
runs these scripts before and after every agent step so that the agent never
decides its own eligibility, its own scope, or its own acceptance.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

import yaml

ROOT = Path(os.environ.get("GITHUB_WORKSPACE", ".")).resolve()

# Paths an agent run may never change, whatever the ticket says.
ALWAYS_PROTECTED = [
    "AGENTS.md",
    ".governance/instructions.md",
    ".governance/wiki/principles.md",
    ".governance/arch_spec.md",
    ".governance/capabilities/**/spec.yaml",
    ".governance/capabilities/REGISTRY.yaml",
    "src/sdd/_schemas/**",
    ".github/**",
    "scripts/agent_loop/**",
    "CODEOWNERS",
]


def run_paths(task_id: str) -> list[str]:
    """Paths a run for this task may write, because the harness keeps its records there.

    The task card is listed because the workflow (not the agent) writes it. The
    build job regenerates it from the issue, so an agent edit to it never survives.
    """
    return [
        f".governance/tasks/{task_id}.task.yaml",
        f".governance/plan/{task_id}-plan-*.plan.yaml",
        f".governance/harness/runs/{task_id}/**",
        ".governance/progress.md",
        ".governance/.progress-log.yaml",
    ]


def glob_to_regex(pattern: str) -> re.Pattern[str]:
    """Translate a gitignore-style glob (`*`, `**`, `?`) into an anchored regex."""
    pattern = pattern.strip()
    if pattern.startswith("./"):
        pattern = pattern[2:]
    out, i = [], 0
    while i < len(pattern):
        c = pattern[i]
        if pattern.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif c == "*":
            out.append("[^/]*")
            i += 1
        elif c == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(c))
            i += 1
    if pattern.endswith("/"):
        out.append(".*")
    return re.compile("^" + "".join(out) + "$")


def matches_any(path: str, patterns: list[str]) -> bool:
    return any(glob_to_regex(p).match(path) for p in patterns if p.strip())


def load_yaml(path: Path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def dump_yaml(data: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        yaml.safe_dump(data, fh, sort_keys=False, allow_unicode=True, width=100)


def set_output(**values: object) -> None:
    """Write step outputs for GitHub Actions; print them when run locally."""
    target = os.environ.get("GITHUB_OUTPUT")
    lines = []
    for key, value in values.items():
        text = str(value).lower() if isinstance(value, bool) else str(value)
        if "\n" in text:
            lines.append(f"{key}<<__SDD_EOF__\n{text}\n__SDD_EOF__")
        else:
            lines.append(f"{key}={text}")
    if target:
        with open(target, "a", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
    else:
        print("\n".join(lines))


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"^[-*]\s+", "", text.strip())).strip().lower()
