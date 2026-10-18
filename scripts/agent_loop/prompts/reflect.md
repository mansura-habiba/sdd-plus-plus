# Step: reflect

The pull request for this task merged. Inputs: the run records in
`.governance/harness/runs/<task-id>/` and the PR conversation in `.sdd-ci/pr.json`.

1. Read `scripts/agent_loop/prompts/_harness.md`.
2. Use pstack **reflect**'s lenses (judgment, tooling, divergent) on these
   records instead of a chat transcript. One-offs are not lessons.
3. For each durable lesson about this codebase, call `propose_finding` with
   `status: suspected`, the related capability, and evidence pointers. A
   person confirms findings. Do not mark any finding confirmed.
4. For each lesson about the loop itself (a prompt gap, a check that would have
   caught a failure earlier), write it to
   `.governance/harness/runs/<task-id>/loop-lessons.md`. pstack's **correct** skill
   reads these when someone runs it.
5. Call `record_session_end` with a three-line summary. Commit.
