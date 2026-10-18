"""Scope check: does a draft plan fit inside the ticket that pre-accepted it?

Usage:
  python scripts/agent_loop/scope_check.py --task .governance/tasks/57.task.yaml \
      --plan .governance/plan/57-plan-001.plan.yaml [--summary plan-summary.md]

A plan fits when all of these hold:
  - it is a draft for this task and has a populated challenge block
  - it repeats every ticket non-goal
  - it lists files_to_touch, and every one is inside the ticket's allowed paths
  - none of files_to_touch is protected
  - its do_not_modify includes every protected path from the ticket
  - tests_to_satisfy mentions every acceptance case id

Step outputs: fits, plan_id, reasons
"""
from __future__ import annotations

import argparse
from pathlib import Path

from loop_lib import load_yaml, matches_any, norm, set_output


def check(task: dict, plan: dict) -> list[str]:
    loop = task.get("x-agent-loop", {})
    allowed = loop.get("allowed_paths", [])
    protected = task.get("ai_context", {}).get("do_not_modify", [])
    reasons: list[str] = []

    if str(plan.get("task_id", "")).lstrip("#") != str(task.get("id")):
        reasons.append(f"Plan task_id `{plan.get('task_id')}` does not match task `{task.get('id')}`.")
    if plan.get("status") != "draft":
        reasons.append(f"Plan status is `{plan.get('status')}`; only a draft can be accepted.")
    ch = plan.get("challenge") or {}
    if not ch.get("concerns") or not ch.get("alternatives_considered") or len(str(ch.get("understood_request", ""))) < 30:
        reasons.append("Challenge block is incomplete (understood_request, concerns, alternatives_considered).")

    plan_ng = {norm(x) for x in (plan.get("scope") or {}).get("non_goals", [])}
    for ng in task.get("scope", {}).get("non_goals", []):
        if norm(ng) not in plan_ng:
            reasons.append(f"Non-goal missing from plan: \"{ng}\"")

    files = plan.get("files_to_touch") or []
    if not files:
        reasons.append("Plan has no files_to_touch, so its reach can't be checked.")
    for f in files:
        if not matches_any(f, allowed):
            reasons.append(f"`{f}` is outside the ticket's allowed paths.")
        if matches_any(f, protected):
            reasons.append(f"`{f}` is a protected path.")

    plan_dnm = set((plan.get("ai_context") or {}).get("do_not_modify", []))
    missing = [p for p in protected if p not in plan_dnm]
    if missing:
        reasons.append("Plan do_not_modify is missing: " + ", ".join(f"`{p}`" for p in missing))

    tests_text = " ".join(map(str, plan.get("tests_to_satisfy") or []))
    for cid in task.get("acceptance", {}).get("case_ids", []):
        if cid not in tests_text:
            reasons.append(f"Acceptance case `{cid}` is not in tests_to_satisfy.")
    return reasons


def summary(plan: dict, reasons: list[str], pre_accepted: bool) -> str:
    ch = plan.get("challenge") or {}
    out = [f"### Plan `{plan.get('plan_id')}` drafted", "",
           f"**Understood request.** {str(ch.get('understood_request', '')).strip()}", "",
           "**Concerns the agent raised**"]
    out += [f"- {c}" for c in ch.get("concerns", [])]
    out += ["", "**Alternatives considered**"] + [f"- {a}" for a in ch.get("alternatives_considered", [])]
    out += ["", "**Files to touch**"] + [f"- `{f}`" for f in plan.get("files_to_touch", [])]
    out += [""]
    if reasons:
        out += ["**Scope check: the plan does not fit inside this ticket**"] + [f"- {r}" for r in reasons]
        out += ["", "Reply `/sdd accept` to accept it anyway, or `/sdd revise <notes>` to re-plan."]
    elif pre_accepted:
        out += ["**Scope check passed.** Recording the owner's pre-acceptance and starting the build."]
    else:
        out += ["**Scope check passed.** Reply `/sdd accept` to start the build, or `/sdd revise <notes>` to re-plan."]
    out.append("<!-- sdd-plan -->")
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--summary", default="plan-summary.md")
    a = ap.parse_args()
    task, plan = load_yaml(Path(a.task)), load_yaml(Path(a.plan))
    reasons = check(task, plan)
    pre = bool(task.get("x-agent-loop", {}).get("pre_accepted"))
    Path(a.summary).write_text(summary(plan, reasons, pre), encoding="utf-8")
    set_output(fits=not reasons, plan_id=plan.get("plan_id", ""), reasons="\n".join(reasons))


if __name__ == "__main__":
    main()
