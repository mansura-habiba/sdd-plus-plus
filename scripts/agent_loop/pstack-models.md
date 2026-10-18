# pstack model configuration for the SDD++ agent loop (Claude Code in GitHub Actions).
# Copied to ~/.claude/rules/pstack-models.md before each agent step.
# Format per pstack docs/harness/claude-code.md: "<model> <effort>", or inherit-parent.
# Non-Claude defaults (grok, gpt) have no Claude Code equivalent, so every role is mapped here.
# budget: medium (high)
feature, refactoring: sonnet high
bug-fix: sonnet high
perf-issue: sonnet high
hillclimb: sonnet high
judgment and prose: opus high
hardest tasks: opus xhigh
how explorer: sonnet high
how explainer: opus high
why investigators: sonnet high
why synthesizer: opus high
reflect tooling: sonnet high
reflect judgment, divergent, synthesizer: opus high
arena runners: opus high, sonnet high
arena cross-judge pool: opus high, sonnet high
swarm workers: sonnet high
architect runners: opus high, sonnet high
interrogate reviewers: opus high, sonnet high
