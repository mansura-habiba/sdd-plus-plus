# AI Lounge contribution readiness

Baseline: 2026-12-19. Status records documentary evidence, not executed verification. Reassess on each release.

| Criterion | Baseline evidence / remaining work |
|---|---|
| Problem statement | README: spec-driven development and executable governance |
| Verified installation | Pending clean Python 3.11–3.13 installation; pyproject.toml and README provide instructions |
| Five-minute example | README sdd init; time and verify in an empty temporary Git repo |
| License | Apache-2.0 declared in LICENSE and pyproject.toml; check abbreviated LICENSE against canonical full text |
| Architecture | README system overview link; verify link and diagram against current code |
| CONTRIBUTING.md | Proposed in this PR |
| Tests and CI | tests/test_e2e.py and other tests exist; verify actual workflow and passing run |
| Good first issues | Publish bounded issue with acceptance criteria |
| Help wanted | Publish a focused reproducibility request |
| Evaluation | examples/worked-example/tests/contract/test_rate_limiter.py exists; document clean run and results |
| Releases | pyproject version 0.3.0; verify tags, published artifacts and release notes |
| Security | SECURITY.md proposed; verify private reporting channel |

## Reproducibility challenge

In a disposable local Git repo, use the documented installation, run sdd init and sdd validate, then intentionally introduce a malformed governance YAML fixture and verify validation rejects it. Record OS, Python version, commit, elapsed time, exit codes and sanitized output. Restore the fixture. Expected behavior is a hypothesis until executed. Never perform this in a production repository.

## Suggested contributions

- Newcomer: validate the README quickstart on a fresh environment and submit a focused docs correction with exact commands and output.
- Help wanted: design a deterministic comparison of valid vs invalid acceptance artifacts using the worked example. Report false accepts/rejects; do not change the expected contract to obtain a pass.
