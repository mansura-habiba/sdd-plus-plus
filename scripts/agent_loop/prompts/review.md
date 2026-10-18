# Step: address review

The owner requested changes on the pull request. Their review comments are in
`.sdd-ci/review.json`.

1. Read `scripts/agent_loop/prompts/_harness.md`.
2. Use pstack's Babysit playbook in `threads-only` mode. For each comment,
   check the claim against the code. Fix what is right with a red test first.
   For anything you disagree with, write the concrete reason.
3. A comment that asks for work outside the ticket's allowed paths cannot be
   done in this loop. Say so in your reply text.
4. Write one reply per comment to `.governance/harness/runs/<task-id>/review-replies.md`
   as `<comment id>: <reply>`. The workflow posts them.
5. Commit fixes. Return a structured summary.
