"""Intake: turn an "Agent spec" issue into a schema-valid task card, or explain why not.

Usage:
  python scripts/agent_loop/intake.py --issue 57 --title "..." --author octocat \
      --body-file body.md [--out .governance/tasks]

Writes:
  .governance/tasks/GH-<issue>.task.yaml when the ticket is runnable
  intake-report.md                       always; the workflow posts it as a comment

Step outputs: ok, pre_accepted, autonomy, owner, branch, task_path
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from loop_lib import ALWAYS_PROTECTED, ROOT, dump_yaml, load_yaml, matches_any, set_output

HEADINGS = {
    "Task type": "type",
    "Parent capability": "capability",
    "Goal, one line": "one_liner",
    "Why it matters (50 characters or more)": "bigger_picture",
    "Done looks like": "done_looks_like",
    "Acceptance cases": "acceptance_cases",
    "Paths the agent may change": "allowed_paths",
    "Non-goals": "non_goals",
    "Extra protected paths (optional)": "do_not_modify",
    "Autonomy profile": "autonomy",
    "Owner": "owner",
    "Plan acceptance": "pre_accept",
    "Before submitting": "confirmations",
}
CASE_LINE = re.compile(r"^\s*([a-z0-9][a-z0-9-]*)\s*:\s*(.{10,})$")
HANDLE = re.compile(r"^@[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")


def parse_form(body: str) -> dict[str, str]:
    """GitHub renders issue forms as `### <label>` sections."""
    fields: dict[str, str] = {}
    for block in re.split(r"^###\s+", body, flags=re.M)[1:]:
        heading, _, value = block.partition("\n")
        key = HEADINGS.get(heading.strip())
        if not key:
            continue
        value = value.strip()
        value = re.sub(r"^```\w*\n|\n```$", "", value).strip()
        fields[key] = "" if value == "_No response_" else value
    return fields


def lines(text: str) -> list[str]:
    return [re.sub(r"^[-*]\s+", "", ln.strip()) for ln in text.splitlines() if ln.strip()]


def checked(text: str) -> list[bool]:
    return [bool(re.match(r"^\s*-\s*\[[xX]\]", ln)) for ln in text.splitlines() if re.match(r"^\s*-\s*\[", ln)]


def active_capabilities() -> dict[str, dict]:
    registry = ROOT / ".governance/capabilities/REGISTRY.yaml"
    if not registry.exists():
        return {}
    caps = load_yaml(registry).get("capabilities") or []
    return {c["id"]: c for c in caps if isinstance(c, dict) and c.get("status") == "active"}


def slug(title: str) -> str:
    title = re.sub(r"^\[AGENT\]\s*", "", title, flags=re.I)
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40] or "task"


def build(issue: int, title: str, author: str, body: str) -> tuple[dict | None, list[str], dict]:
    f = parse_form(body)
    problems: list[str] = []

    for key, label in [(v, k) for k, v in HEADINGS.items()]:
        if key in {"do_not_modify", "pre_accept"}:
            continue
        if not f.get(key):
            problems.append(f"**{label}** is empty.")

    cap_id = f.get("capability", "").strip()
    caps = active_capabilities()
    if cap_id and caps and cap_id not in caps:
        problems.append(f"**Parent capability** `{cap_id}` is not an active capability in REGISTRY.yaml. Active: {', '.join(sorted(caps)) or 'none'}.")

    if f.get("bigger_picture") and len(f["bigger_picture"]) < 50:
        problems.append("**Why it matters** needs at least 50 characters.")

    cases = []
    for ln in lines(f.get("acceptance_cases", "")):
        m = CASE_LINE.match(ln)
        if not m:
            problems.append(f"Acceptance case `{ln[:60]}` is not `case-id: expected behaviour` (id lowercase-hyphenated, behaviour 10+ characters).")
        else:
            cases.append({"id": m.group(1), "expects": m.group(2).strip()})
    if len({c["id"] for c in cases}) != len(cases):
        problems.append("Acceptance case ids must be unique.")

    allowed = lines(f.get("allowed_paths", ""))
    # The agent writes one contract test per case, so the capability's contract test file
    # is always inside the fence. Its test ids are fixed here, from the case ids.
    test_file = f"tests/contract/test_{cap_id.replace('-', '_')}.py"
    if cap_id and allowed and not matches_any(test_file, allowed):
        allowed.append(test_file)
    for p in allowed:
        if p in {"*", "**", "**/*", "/"}:
            problems.append(f"Allowed path `{p}` covers the whole repository. Name the directories instead.")
    protected = ALWAYS_PROTECTED + lines(f.get("do_not_modify", ""))

    owner = f.get("owner", "").strip()
    if owner and not owner.startswith("@"):
        owner = "@" + owner
    if owner and not HANDLE.match(owner):
        problems.append(f"**Owner** `{owner}` is not a GitHub handle.")

    confirmations = checked(f.get("confirmations", ""))
    if confirmations and not all(confirmations):
        problems.append("Both boxes under **Before submitting** must be ticked.")

    autonomy = (f.get("autonomy") or "bounded").strip()
    pre = any(checked(f.get("pre_accept", "")))
    if pre and owner.lower() != f"@{author}".lower():
        problems.append(f"Pre-accept was ticked, but the owner ({owner}) is not the issue author (@{author}). Only the owner can pre-accept. Untick it or file the issue as the owner.")
    pre_accepted = pre and autonomy == "bounded"

    meta = {"owner": owner, "autonomy": autonomy, "pre_accepted": pre_accepted,
            "branch": f"agent/{issue}"}
    if problems:
        return None, problems, meta

    title_clean = re.sub(r"^\[AGENT\]\s*", "", title, flags=re.I).strip()
    card = {
        "id": f"GH-{issue}",
        "title": title_clean,
        "type": f["type"],
        "links": {
            "parent_capability": caps.get(cap_id, {}).get("spec_path", f".governance/capabilities/{cap_id}/spec.yaml"),
            "related_issues": [f"#{issue}"],
        },
        "goal": {
            "one_liner": f["one_liner"],
            "bigger_picture": f["bigger_picture"],
            "done_looks_like": f["done_looks_like"],
        },
        "scope": {
            "in_scope": [f"Change only: {p}" for p in allowed],
            "non_goals": lines(f["non_goals"]),
        },
        "acceptance": {
            "contract_tests": [f"{test_file}::test_{c['id'].replace('-', '_')}" for c in cases],
            "case_ids": [c["id"] for c in cases],
            "manual_checks": [f"{c['id']}: {c['expects']}" for c in cases],
        },
        "ai_context": {
            "required_reading": [
                "AGENTS.md",
                ".governance/wiki/principles.md",
                caps.get(cap_id, {}).get("spec_path", f".governance/capabilities/{cap_id}/spec.yaml"),
            ],
            "do_not_modify": protected,
        },
        "ownership": {"author": owner, "reviewer": owner},
        "status": "ready",
        "x-agent-loop": {
            "allowed_paths": allowed,
            "autonomy": autonomy,
            "pre_accepted": pre_accepted,
            "branch": meta["branch"],
        },
    }
    return card, [], meta


def validate_card(card: dict) -> list[str]:
    """Validate against the bundled task-card schema when jsonschema and the schema are present."""
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        return []
    for candidate in [ROOT / ".governance/task-card.schema.yaml",
                      ROOT / "src/sdd/templates/schemas/task-card.schema.yaml"]:
        if candidate.exists():
            schema = load_yaml(candidate)
            schema.pop("additionalProperties", None)
            errors = sorted(Draft202012Validator(schema).iter_errors(json.loads(json.dumps(card))), key=str)
            return [f"Task card schema: `{'/'.join(map(str, e.path)) or '(root)'}` {e.message}" for e in errors]
    return []


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--issue", type=int, required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--author", required=True)
    ap.add_argument("--body-file", required=True)
    ap.add_argument("--out", default=".governance/tasks")
    ap.add_argument("--report", default="intake-report.md")
    a = ap.parse_args()

    body = Path(a.body_file).read_text(encoding="utf-8")
    card, problems, meta = build(a.issue, a.title, a.author, body)
    if card:
        problems = validate_card(card)

    report = Path(a.report)
    if problems:
        report.write_text(
            "### Intake: this ticket can't run yet\n\n"
            + "\n".join(f"- {p}" for p in problems)
            + "\n\nEdit the issue to fix these and intake will run again.\n<!-- sdd-intake -->\n",
            encoding="utf-8")
        set_output(ok=False, pre_accepted=False, autonomy=meta["autonomy"], owner=meta["owner"],
                   branch=meta["branch"], task_path="")
        return

    task_path = Path(a.out) / f"GH-{a.issue}.task.yaml"
    dump_yaml(card, ROOT / task_path)
    accept_note = ("Pre-accepted by the owner. If the plan fits inside this ticket, acceptance is recorded automatically."
                   if meta["pre_accepted"] else "The plan will wait for the owner to reply `/sdd accept`.")
    report.write_text(
        f"### Intake passed\n\nTask card `{task_path}` is valid. Branch `{meta['branch']}`.\n"
        f"Autonomy `{meta['autonomy']}`. {accept_note}\n\nPlanning starts now.\n<!-- sdd-intake -->\n",
        encoding="utf-8")
    set_output(ok=True, pre_accepted=meta["pre_accepted"], autonomy=meta["autonomy"], owner=meta["owner"],
               branch=meta["branch"], task_path=str(task_path))


if __name__ == "__main__":
    main()
