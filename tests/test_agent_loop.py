"""Tests for the deterministic agent-loop scripts in scripts/agent_loop/."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

LOOP_DIR = Path(__file__).resolve().parents[1] / "scripts" / "agent_loop"
sys.path.insert(0, str(LOOP_DIR))

import intake  # noqa: E402  (path set above; the scripts are not a package)
import scope_check  # noqa: E402
from loop_lib import matches_any  # noqa: E402

BODY = """### Task type

feature

### Parent capability

example-feature

### Goal, one line

After this ships, operators can see how often each limiter rejects a burst.

### Why it matters (50 characters or more)

On-call cannot tell a misconfigured limiter from real abuse without a rejection count.

### Done looks like

limiter.rejections reports the number of rejected acquire() calls since start.

### Acceptance cases

```text
burst-rejections-counted: each rejected acquire() increments rejections by exactly 1
counter-survives-refill: rejections is not reset when tokens refill
```

### Paths the agent may change

```text
src/rate_limiter/**
tests/contract/test_rate_limiter.py
```

### Non-goals

- Do not change the public acquire() signature.
- Do not add a metrics library dependency.

### Extra protected paths (optional)

_No response_

### Autonomy profile

bounded

### Owner

@octocat

### Plan acceptance

- [X] I pre-accept a plan that repeats every non-goal above

### Before submitting

- [X] I wrote this spec myself.
- [X] I checked existing findings for this capability.
"""


@pytest.fixture(autouse=True)
def _registry(monkeypatch, tmp_path):
    reg = tmp_path / ".governance/capabilities/REGISTRY.yaml"
    reg.parent.mkdir(parents=True)
    reg.write_text("capabilities:\n  - id: example-feature\n    status: active\n"
                   "    spec_path: .governance/capabilities/example-feature/spec.yaml\n")
    monkeypatch.setattr(intake, "ROOT", tmp_path)


def test_glob_matching():
    assert matches_any("src/rate_limiter/limiter.py", ["src/rate_limiter/**"])
    assert matches_any(".governance/capabilities/x/spec.yaml", [".governance/capabilities/**/spec.yaml"])
    assert not matches_any("src/other.py", ["src/rate_limiter/**"])
    assert not matches_any("src/rate_limiter_evil.py", ["src/rate_limiter/**"])


def test_valid_ticket_becomes_task_card():
    card, problems, meta = intake.build(57, "[AGENT] Burst metrics", "octocat", BODY)
    assert problems == []
    assert card["acceptance"]["case_ids"] == ["burst-rejections-counted", "counter-survives-refill"]
    assert card["id"] == "GH-57"
    assert card["x-agent-loop"]["allowed_paths"] == [
        "src/rate_limiter/**", "tests/contract/test_rate_limiter.py", "tests/contract/test_example_feature.py"]
    assert card["acceptance"]["contract_tests"][0] == (
        "tests/contract/test_example_feature.py::test_burst_rejections_counted")
    assert card["scope"]["non_goals"][0] == "Do not change the public acquire() signature."
    assert meta == {"owner": "@octocat", "autonomy": "bounded", "pre_accepted": True, "branch": "agent/57"}


def test_task_card_matches_the_bundled_schema(monkeypatch):
    card, _, _ = intake.build(57, "[AGENT] Burst metrics", "octocat", BODY)
    monkeypatch.setattr(intake, "ROOT", LOOP_DIR.parents[1])
    assert intake.validate_card(card) == []


def test_only_the_owner_can_pre_accept():
    _, problems, _ = intake.build(57, "x", "someone-else", BODY)
    assert any("Only the owner can pre-accept" in p for p in problems)


def test_whole_repo_fence_is_refused():
    body = BODY.replace("src/rate_limiter/**\n", "**\n")
    _, problems, _ = intake.build(57, "x", "octocat", body)
    assert any("covers the whole repository" in p for p in problems)


def test_unknown_capability_is_refused():
    _, problems, _ = intake.build(57, "x", "octocat", BODY.replace("example-feature", "nope"))
    assert any("not an active capability" in p for p in problems)


def _plan(card, **over):
    plan = {
        "plan_id": "GH-57-plan-001", "task_id": "GH-57", "status": "draft",
        "challenge": {"understood_request": "Count rejected acquire calls on the limiter.",
                      "concerns": ["Counter must be updated under the same lock."],
                      "alternatives_considered": ["Emit an event instead. Rejected: new dependency."]},
        "scope": {"in_scope": ["counter"], "non_goals": list(card["scope"]["non_goals"])},
        "files_to_touch": ["src/rate_limiter/limiter.py", "tests/contract/test_rate_limiter.py"],
        "tests_to_satisfy": [f"{c}: tests/contract/test_rate_limiter.py::t" for c in card["acceptance"]["case_ids"]],
        "ai_context": {"do_not_modify": list(card["ai_context"]["do_not_modify"])},
    }
    plan.update(over)
    return plan


def test_plan_inside_ticket_fits():
    card, _, _ = intake.build(57, "x", "octocat", BODY)
    assert scope_check.check(card, _plan(card)) == []


def test_plan_reaching_outside_ticket_does_not_fit():
    card, _, _ = intake.build(57, "x", "octocat", BODY)
    reasons = scope_check.check(card, _plan(card, files_to_touch=["src/logging.py"]))
    assert any("outside the ticket's allowed paths" in r for r in reasons)


def test_plan_dropping_a_non_goal_does_not_fit():
    card, _, _ = intake.build(57, "x", "octocat", BODY)
    plan = _plan(card)
    plan["scope"]["non_goals"] = plan["scope"]["non_goals"][:1]
    assert any("Non-goal missing" in r for r in scope_check.check(card, plan))


def test_accepted_plan_cannot_be_pre_accepted_again():
    card, _, _ = intake.build(57, "x", "octocat", BODY)
    assert any("only a draft" in r for r in scope_check.check(card, _plan(card, status="accepted")))
