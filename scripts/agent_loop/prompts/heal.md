# Step: heal

Inputs (paths are given in the invocation):
- Task card and accepted plan for this branch
- Failing CI log excerpt: `.sdd-ci/failed.log`
- Attempt number and budget

Do this:

1. Read `scripts/agent_loop/prompts/_harness.md`.
2. Classify the failure before touching code. Use pstack's Babysit playbook
   step 7 ("Classify CI before any retrigger"):
   - `flake`: infrastructure or a known-flaky test unrelated to the diff.
     Change nothing. The workflow reruns the build once.
   - `stale-base`: the failure is in code the diff never touches and the base
     moved (check with `git merge-base --is-ancestor`). Change nothing. The
     workflow rebases.
   - `defect`: the failure is in code this branch changed. Fix it at the root
     (pstack principle **fix root causes**). First write or adjust a test that
     fails for the right reason, then fix the code.
   - `out-of-scope`: fixing it needs a change outside the allowed paths, a
     governance edit, or a different plan. Change nothing.
   - `unknown`: you cannot tell. Change nothing.
3. Never weaken, skip or delete a test, and never mark a check as allowed to
   fail. If a second identical failure follows a rerun, it was not a flake.
4. Write `.governance/harness/runs/<task-id>/heal-<attempt>.md` with the class, the
   evidence (log line, file:line), and what you changed.
5. Commit any fix. Return the class in your structured output.
