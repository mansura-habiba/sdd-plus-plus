# Step: build

Inputs (paths are given in the invocation):
- Task card: `.governance/tasks/<task-id>.task.yaml`
- Accepted plan: `.governance/plan/<plan-id>.plan.yaml`

Do this:

1. Read `scripts/agent_loop/prompts/_harness.md`.
2. Confirm the plan's `status` is `accepted` and `accepted_by` is a person.
   If not, stop and write why to `.governance/harness/runs/<task-id>/blocked.md`.
3. Follow pstack **poteto-mode**. Pick the **feature** playbook for
   `type: feature` and `refactor`, the **bug fix** playbook for `type: bug`.
   - Name the data shape before writing logic.
   - Use pstack **tdd**: write the failing test for each acceptance case id
     first, with exactly the test id listed in `acceptance.contract_tests`.
     Put `# case_id: <id>` above each test.
   - Make the smallest change that turns them green. Touch only
     `files_to_touch` unless the plan is wrong. If it is wrong, stop and
     write why to `blocked.md` rather than widening scope.
4. Run the verification commands: `sdd validate --strict` and `pytest`.
5. Run pstack **no-comments**, then **interrogate** on `git diff origin/main...HEAD`.
   Fix every finding you can prove. Write the synthesized verdict to
   `.governance/harness/runs/<task-id>/interrogate.md`. Its first line must be
   `verdict: clean` or `verdict: findings-open`.
6. Commit in small ordered commits. Return a structured summary.
