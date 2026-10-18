# Self-healing agent loop: one ticket in, a verified pull request out

> **Status:** Proposed reference implementation for issue #1 (`automated-agent-harness`, v0.4)
> **Runtime:** Claude Code in GitHub Actions (`anthropics/claude-code-action@v1`) with the pstack plugin
> **Files:** `scripts/agent_loop/` and the GitHub files staged in `scripts/agent_loop/github/`
> **Visual walkthrough:** [`docs/index.html`](./index.html), section "One ticket in, a verified pull request out"

A person opens one GitHub issue from the **Agent spec** form. From there the loop
plans, gets the plan accepted, builds, verifies, repairs its own CI failures within
a budget, and leaves a pull request ready for that person to review and merge.

The person's only required action is the ticket. Merging stays a human click.

---

## 1. Who does what

The loop splits the work into three layers. Each one answers a different question.

| Layer | Question it answers | What provides it |
|---|---|---|
| **SDD++** | May this run start? What may it touch? What counts as done? Who signed? | Task card schema, `sdd plan new` and `sdd plan accept`, `governance.yml`, findings, and the deterministic scripts in `scripts/agent_loop/` |
| **pstack** | How does the agent do rigorous work inside one run? | `poteto-mode` playbooks (feature, bug fix, babysit triage), `how`, `architect`, `tdd`, `interrogate`, `no-comments`, `show-me-your-work`, `reflect` |
| **GitHub Actions** | What wakes the next step? | Issue, comment, `workflow_run`, review and schedule events |

pstack was written for Cursor, where `/loop`, Automations and cloud agents keep a
run alive. None of those exist in CI. Here, GitHub events are the loop: every
stage ends, and the next event starts a fresh agent with the records the last one
committed. That matches pstack's own rule of "fresh subagents by default" and
SDD++'s rule that progress lives in files, not in a chat.

The agent never holds push credentials, never runs `gh`, and never calls
`sdd plan accept`. The workflow does those things after deterministic checks.

---

## 2. The loop

```mermaid
stateDiagram-v2
    [*] --> Intake: issue opened (label sdd:spec)
    Intake --> NeedsSpec: fields missing
    NeedsSpec --> Intake: issue edited
    Intake --> Plan: task card valid
    Plan --> Accepted: pre-accepted and scope check passes
    Plan --> PlanReady: otherwise
    PlanReady --> Accepted: owner comments /sdd accept
    PlanReady --> Plan: /sdd revise notes
    Accepted --> Build
    Build --> HumanRequired: diff leaves the fence, or agent blocked
    Build --> Verify: draft PR opened
    Verify --> Heal: a CI workflow fails
    Heal --> Verify: fix pushed, rerun, or rebase
    Heal --> HumanRequired: budget spent, out of scope, unknown
    Verify --> Ready: all checks green, interrogate clean, diff in bounds
    Ready --> Review: owner reviews
    Review --> Verify: changes requested, agent responds
    Review --> Reflect: owner merges
    Reflect --> [*]: suspected findings PR opened
```

Issue labels carry the state, so anyone can see where a ticket is from the issue
list: `sdd:needs-spec`, `sdd:planning`, `sdd:plan-ready`, `sdd:accepted`,
`sdd:building`, `sdd:verifying`, `sdd:verified`, `sdd:human-required`, `sdd:stop`.

### Stage by stage

| Stage | Workflow | Agent? | What happens |
|---|---|---|---|
| Intake | `sdd-agent-plan.yml` | No | `intake.py` parses the issue form into `.governance/tasks/GH-<n>.task.yaml` and validates it against the bundled task-card schema. Each acceptance case gets a fixed contract test id, `tests/contract/test_<capability>.py::test_<case_id>`. Problems are posted as one comment with the exact fields. |
| Plan | `sdd-agent-plan.yml` | Yes | `/pstack:poteto-mode` with `prompts/plan.md`: `how`, then `architect`, then a draft plan with a challenge block, `files_to_touch` and `tests_to_satisfy`, registered with `sdd plan new --file`. |
| Scope check | `sdd-agent-plan.yml` | No | `scope_check.py` confirms the draft repeats every non-goal, protects every protected path, touches only allowed paths and covers every case id. |
| Accept | `sdd-agent-plan.yml` or `sdd-agent-loop.yml` | No | Pre-accepted tickets whose plan fits are signed with the owner's handle. Everything else waits for `/sdd accept` from the owner or an admin. |
| Build | `sdd-agent-build.yml` | Yes | `prompts/build.md`: feature or bug-fix playbook, `tdd` per case id, `no-comments`, then `interrogate` on the diff with the verdict written to the run record. |
| Diff guard | `sdd-agent-build.yml` | No | `diff_guard.py` refuses any change outside the ticket's allowed paths or inside a protected path. Nothing is pushed on a violation. |
| Verify | existing `governance.yml`, `test.yml` | No | The PR body carries `Closes #n` and `Owner handle: @owner`, so the existing governance gate applies unchanged. |
| Heal | `sdd-agent-heal.yml` (`heal`) | Yes | See section 3. |
| Ready | `sdd-agent-heal.yml` (`ready`) | No | When every check run on the head is green, the interrogate verdict is `clean` and the diff is in bounds, the PR leaves draft and the owner is asked to review. |
| Review | `sdd-agent-heal.yml` (`review`) | Yes | On "changes requested", pstack's babysit `threads-only` mode answers each comment and fixes what is right, red test first. |
| Reflect | `sdd-agent-upkeep.yml` (`reflect`) | Yes | After merge, `prompts/reflect.md` files `status: suspected` findings and loop lessons in a separate PR for the owner to confirm. |
| Watchdog | `sdd-agent-upkeep.yml` (`watchdog`) | No | Every 30 minutes, restarts a stage whose run died without updating its labels. Second death hands it to a person. |

---

## 3. What "self-healing" covers

| Failure | Detected by | Response | Limit |
|---|---|---|---|
| Ticket is incomplete or malformed | `intake.py` | Comment listing each problem; editing the issue re-runs intake | None needed. No model is called. |
| CI fails on the agent branch | `workflow_run` on Governance gate or Tests | Agent classifies first, using pstack babysit step 7. `flake`: one fresh rerun. `stale-base`: workflow rebases, re-guards, pushes with `--force-with-lease` pinned to the failed head. `defect`: red test, root-cause fix, guard, push. `out-of-scope` or `unknown`: hand to a person. | `SDD_AGENT_MAX_HEAL` attempts per PR (default 3). A flake that repeats after its rerun is escalated. |
| Owner requests changes | `pull_request_review` | Babysit `threads-only`: fix with a red test or reply with the concrete reason | One response per review |
| A stage's runner dies | Watchdog | Restart once from the last committed state | Second death escalates |
| Spec edited after acceptance | Build preconditions regenerate the task card from the issue and compare | Stop, label `sdd:needs-replan`, ask for `/sdd revise` | Never builds against a stale spec |
| The same mistake keeps happening | Reflect | Suspected findings that the next plan in this capability loads; loop lessons that pstack `correct` turns into checks | A person confirms every finding |

The loop never weakens a test, skips a check, edits a governance file, or widens
its own fence to get green. Those all end in `sdd:human-required`.

---

## 4. How the SDD++ principles hold

| Principle | How the loop keeps it |
|---|---|
| 1. Governance is embedded | All gates are workflows and scripts in this repo. The existing `governance.yml` runs unchanged on agent PRs. |
| 2. Specs are executable contracts | The ticket's acceptance cases become `case_ids` in the task card. The plan must map each one to a test, and `build.md` requires a `# case_id:` test per case. |
| 3. Authority must be bounded | The ticket's allowed paths are enforced on the diff by `diff_guard.py` before every push and before the PR leaves draft. Protected paths include principles, specs, `AGENTS.md`, `.github/` and the loop's own scripts. |
| 4. Evidence is required for trust | Every run commits a decision trail (`decisions.tsv`), the interrogate verdict, heal records, and an acceptance commit with an `Accepted-by:` trailer. |
| 5. AI is a collaborator, not an author | The spec comes from a person through the issue form with an "I wrote this spec" confirmation. `accepted_by` is always a person's handle, set by a workflow after that person's action: ticking pre-accept on their own ticket, or commenting `/sdd accept`. Findings stay `suspected` until a person merges them. |

### The decision this design makes for you

"All a person needs to do is create a ticket" conflicts with "only humans accept
plans" unless the ticket itself carries the acceptance. The design resolves it with
the **pre-accept** checkbox:

- Ticked by the ticket's owner, on a `bounded` ticket: the owner has signed in
  advance for any plan that fits inside the ticket. `scope_check.py` decides "fits"
  mechanically. A plan that does not fit falls back to `/sdd accept`.
- Unticked, or a `supervised` ticket: the loop waits for `/sdd accept`.

Merge is the second decision. The default keeps merge human, which matches the
SDD-1 plan's non-goal "Do not implement automatic merge". pstack's
`autopilot-full` playbook shows what auto-merge after an independent verdict
looks like, if you later want a `continuous` profile.

---

## 5. pstack inside CI

The workflows install pstack from Cursor's marketplace, which also serves a
Claude Code build of it:

```yaml
plugin_marketplaces: https://github.com/cursor/plugins.git
plugins: pstack@cursor-plugins
```

Each agent step's prompt starts with `/pstack:poteto-mode`, because
`poteto-mode` only runs when invoked by name. `scripts/agent_loop/pstack-models.md`
is copied to `~/.claude/rules/pstack-models.md` so every pstack role has a Claude
model.

What changes compared with pstack in Cursor:

| pstack feature | In this loop |
|---|---|
| `/loop`, Automations, `watch-pr`, cloud agents | Replaced by GitHub events. `_harness.md` tells the agent never to arm a wake. |
| Bugbot triage | Applies if Bugbot comments on the PR. Otherwise skipped. |
| `deslop` (from cursor-team-kit) | Not in the Claude Code marketplace. Skipped with a logged line. `no-comments` and `unslop` still run. |
| Multi-family reviewer panels (`interrogate`, `arena`) | Claude Code can only spawn Claude models, so the panel is Opus and Sonnet. A Cursor CLI adapter would restore Grok or GPT reviewers. |
| `reflect` reading a chat transcript | Reads the committed run records and PR conversation instead. |

---

## 6. Turn it on

1. **Install the GitHub files.** They are staged because this change was written
   from outside the repo's `.github/` folder:
   ```bash
   scripts/agent_loop/install.sh
   ```
   It copies the six workflows, the `sdd-agent-setup` composite action and the
   Agent spec issue form into `.github/`, and never overwrites a file that differs.
2. **Create a GitHub App for pushes** (Contents, Issues, Pull requests: read and
   write) and install it on the repo. Pushes and PRs made with the default
   `GITHUB_TOKEN` do not trigger other workflows, so without the app the heal and
   ready steps never fire. Save `SDD_BOT_APP_ID` as a variable and
   `SDD_BOT_PRIVATE_KEY` as a secret.
3. **Add secrets and variables.**
   - Secret `ANTHROPIC_API_KEY`.
   - Variable `SDD_AGENT_ALLOWED_BOTS`: the app's bot login, for example
     `sdd-agent-bot[bot]`, so runs triggered by its pushes are accepted.
   - Variable `SDD_AGENT_MAX_HEAL` (optional, default `3`).
   - Variable `SDD_AGENT_LOOP_ENABLED` = `true`. This is the kill switch.
4. **Protect `main`.** Require a pull request review and the Governance gate and
   Tests checks. The loop cannot merge, and branch protection makes sure nothing else can either.
5. **Mark at least one capability `active`** in `REGISTRY.yaml`. Intake refuses
   tickets for roadmap capabilities.
6. **Open a small ticket** from the Agent spec form and watch the labels move.

Human controls, available as issue comments at any time: `/sdd accept`,
`/sdd revise <notes>`, `/sdd stop` (cancels running steps and blocks new ones),
`/sdd resume`. Only repository members, owners and collaborators can trigger the loop.

### Suggested rollout

| Stage | Setting | Exit criterion |
|---|---|---|
| Supervised | Pick `supervised` on every ticket | Five tickets where you would have accepted the plan unchanged |
| Bounded | `bounded` with pre-accept | Heal resolves most red CI without escalation, and no diff-guard refusals that were the guard's fault |
| Continuous | Several tickets in parallel (each issue already has its own concurrency group) | Your call, with the cost data from the Actions usage page |

---

## 7. Relation to issue #1 and `SDD-1-plan-001`

This is the "non-auto-merging GitHub Actions reference workflow" and a first
provider adapter that the plan describes. It keeps the plan's boundaries:

- Nothing vendor-specific enters `src/sdd/`. Claude Code and pstack appear only in
  workflow files and prompts.
- No automatic merge, deploy, secret administration or branch-protection change.
- It does not author `.governance/capabilities/automated-agent-harness/spec.yaml`.
  That spec, with its case ids, is still the owner's to write before the harness
  ships as a released capability.

What it does not yet do from the harness guide: leases as files with heartbeats
(labels plus the watchdog stand in), `sdd harness` CLI commands, and the
append-only override event log (`/sdd stop` and `/sdd resume` stand in). When
`sdd harness` exists, the scripts in `scripts/agent_loop/` are the natural
starting point for `sdd harness intake`, `validate` and the diff guard, and the
workflows move into `src/sdd/templates/github/` for `sdd harness init`.

---

## 8. Known risks

- **Prompt injection through the ticket or CI logs.** Only collaborators can
  start the loop. The agent has no push token, no `gh`, no network tools and no
  `pip`. Every output passes the diff guard and the governance gate before a
  person sees it.
- **Cost.** Each stage has `--max-turns` and a job timeout, each issue runs one
  stage at a time, and heal has a fixed budget.
- **Task card extension.** The card carries the loop's settings under
  `x-agent-loop`. Intake validates everything else against the task-card schema,
  which forbids unknown top-level keys. `sdd validate` does not check
  `.governance/tasks/` today. Before `sdd validate` starts checking task cards,
  add `x-agent-loop` to the schema or move these settings to a sidecar file.
- **`propose_plan` writes the old format.** The MCP `propose_plan` tool saves
  `<id>.plan.md` with frontmatter, while `sdd plan new` and `sdd plan accept` use
  `<id>.plan.yaml`. A plan proposed through MCP cannot be accepted with the CLI.
  The loop avoids the tool for this reason. Fixing `propose_plan` to write YAML
  would let the agent use it again.
- **Workflow identity on acceptance.** The acceptance commit is made by the bot.
  `accepted_by` and the `Accepted-by:` trailer name the person, and the issue
  timeline shows the person's tick or comment that caused it.
