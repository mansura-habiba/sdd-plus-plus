# Contributing to SDD++

SDD++ bootstraps executable engineering specifications, acceptance criteria and governance gates for AI-assisted development.

## Start locally

Use Python 3.11–3.13. Fork and clone the repository, then from its root:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[full]'
python -m pytest
```

On Windows activate with .venv\Scripts\activate. These commands are derived from pyproject.toml; clean-environment verification remains open.

## Choose a contribution

Start with an open issue, or propose a bounded change with a reproducible example. Read docs/philosophy.md and docs/how-to-use.md. For capability changes, agree on the human-owned spec and acceptance criteria before implementation. Do not silently weaken governance gates or rewrite specifications to make tests pass. Keep new features separate from unrelated refactors.

## Submit evidence

Include the issue, problem, non-goals, test commands and actual results, and any compatibility impact in your pull request. For a CLI change, include an end-to-end test using a temporary directory. For docs, verify commands against the current CLI and distinguish proposed commands from released functionality. Never include secrets, customer data or private employer material.

Security concerns: see SECURITY.md. See COMMUNITY-READINESS.md for contribution opportunities and verification status.
