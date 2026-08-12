# Session handoff

Update this file after meaningful work changes the repository's operational state. Keep stable
architecture and rationale in `project-context.md`.

## Current repository state

- Python 3.12 package `readme_agent`, distributed as `ai-readme-agent` version `0.1.0`.
- CLI command `readme-agent inventory` inventories an existing local directory and emits JSON.
- Implemented modules: typed repository sources, immutable inventory models, passive bounded
  scanner, and CLI serialization.
- Repository-source validation accepts existing local directories and public GitHub HTTPS URLs;
  cloning, workspaces, revisions, and CLI integration do not exist.
- Unit tests cover repository-source validation, inventory, and CLI behavior.
- A lightweight GitHub Actions gate enforces 90% branch-aware coverage, Ruff linting, and strict
  mypy checks on Python 3.12.
- No acquisition/workspace abstraction, classifier, analyzer registry, evidence bundle, README
  generation or validation, LLM integration, API, or Git delivery exists.

## Latest completed milestone

Deterministic local inventory foundation.

## Active milestone

Repository source and safe workspace. See `roadmap.md` for scope and exit criteria.

## Latest session decisions

- Added frozen, slotted `LocalRepositorySource` and `PublicGitRepositorySource` models plus a
  type-directed parsing boundary. Remote policy is intentionally limited to unauthenticated GitHub
  HTTPS URLs and does not validate remote availability.
- Kept acquisition, workspace lifecycle, revision selection, CLI integration, and provider
  abstractions out of the repository-source change.
- Added a concise root instruction file for future coding agents.
- Combined current architecture and lightweight durable decision records in
  `project-context.md`; the repository is too small to benefit from separate files yet.
- Kept roadmap state and changing session state separate from durable project context.
- Recorded broader repository intelligence as strategic context only; README generation remains
  the MVP.

## Validation status

Checks after adding typed repository sources on 2026-08-08:

- `python -m pytest --cov=readme_agent --cov-branch --cov-report=term-missing
  --cov-fail-under=90`: 39 passed, 1 skipped because this Windows environment did not permit
  symlink creation; total coverage was 94.31%.
- `python -m ruff check .`: passed.
- `python -m mypy`: passed with 11 source files checked.
- `git diff --check`: passed.

The local virtual environment used Python 3.14.7; CI remains configured for Python 3.12.

Checks after adding the lightweight quality gate on 2026-08-06:

- `python -m pytest --basetemp <workspace-temp> --cov=readme_agent --cov-branch
  --cov-report=term-missing --cov-fail-under=90`: 9 passed, 1 skipped because this Windows
  environment did not permit symlink creation; total coverage was 91.11%.
- `python -m ruff check .`: passed.
- `python -m mypy`: passed with 9 source files checked.
- `git diff --check`: passed.

## Known issues and open questions

- The repository/project is called Readify in planning context, while package, CLI, and README
  names use AI README Agent. No rename decision has been made.
- The symlink-specific unit test is skipped when the host cannot create symlinks.

## Recommended next action

Design and implement the Readify-owned `RepositoryWorkspace` materialization boundary as a separate
change, consuming the repository-source models without changing inventory semantics.
