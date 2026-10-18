# Step: plan

Inputs (paths are given in the invocation):
- Task card: `.governance/tasks/<task-id>.task.yaml` (task ids look like `GH-57`)
- Revision notes, if any: `.governance/harness/runs/<task-id>/revise.md`

Do this:

1. Read `scripts/agent_loop/prompts/_harness.md`.
2. Load the task card, the parent capability spec (`get_capability`), findings
   for that capability (`list_findings`), and the coding standards.
3. Run pstack's **how** over the code the task touches, then **architect** if
   the change crosses a function boundary. Stop there. This step writes no code.
4. Challenge first, as AGENTS.md section 1 requires. Restate the ask, raise at
   least one real concern, and name at least one alternative.
5. Write the draft plan as YAML to
   `.governance/harness/runs/<task-id>/plan-draft.yaml`, following
   `src/sdd/_schemas/plan.schema.yaml` (or the plan schema `sdd init` installed),
   with `status: draft` and no `accepted_by`. Include:
   - `challenge`: the restatement, concerns and alternatives from step 4.
   - `files_to_touch`: every file you expect to change. Each must be inside
     `x-agent-loop.allowed_paths`.
   - `tests_to_satisfy`: one entry per acceptance case id, `<case-id>: <test id>`,
     using the test ids listed in the task card's `acceptance.contract_tests`.
   - `scope.non_goals`: every non-goal from the task card, copied word for
     word, plus any you add.
   - `ai_context.do_not_modify`: every path in the task card's
     `ai_context.do_not_modify`, plus any you add.
   Then register it:
   `sdd plan new --task <task-id> --capability <capability> --tool claude-code --file <that path>`.
   Do not use the MCP `propose_plan` tool here. It writes a `.plan.md` file that
   `sdd plan accept` cannot read.
6. Run `sdd validate`. Fix the plan until it passes.
7. If revision notes exist, address each one and say how in `notes`.
8. Commit the plan and the run record. Return the plan id in your structured output.
