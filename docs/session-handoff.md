# Session handoff

Update this file after meaningful work changes the repository's operational state. Keep stable
architecture and rationale in `project-context.md`.

## Current repository state

- Python 3.12 package `readme_agent`, distributed as `ai-readme-agent` version `0.1.0`.
- CLI command `readme-agent inventory` inventories an existing local directory and emits JSON.
- Implemented modules: immutable inventory models, passive bounded scanner, and CLI serialization.
- Thirteen unit tests cover inventory, CLI behavior, and the offline benchmark-manifest contract.
- A pinned public benchmark manifest defines six routine repositories and one milestone-only
  resource-limit stress case across Python, Go, JavaScript, Java, Rust, C, and TypeScript.
- A lightweight GitHub Actions gate enforces 90% branch-aware coverage, Ruff linting, and strict
  mypy checks on Python 3.12.
- No acquisition/workspace abstraction, classifier, analyzer registry, evidence bundle, README
  generation or validation, LLM integration, API, or Git delivery exists.

## Latest completed milestone

Deterministic local inventory foundation.

## Active milestone

Repository source and safe workspace. See `roadmap.md` for scope and exit criteria.

## Latest session decisions

- Established `benchmarks/repositories.toml` as the durable benchmark source of truth. The routine
  profile runs after meaningful pipeline advancements; the milestone profile adds a large expected
  limit case.
- Pinned every benchmark to an exact commit. Acquisition must use Readify's safe workspace boundary
  and must never execute repository code; no standalone cloning shortcut was added.
- Added a concise root instruction file for future coding agents.
- Combined current architecture and lightweight durable decision records in
  `project-context.md`; the repository is too small to benefit from separate files yet.
- Kept roadmap state and changing session state separate from durable project context.
- Recorded broader repository intelligence as strategic context only; README generation remains
  the MVP.

## Validation status

Checks after establishing the pinned benchmark corpus on 2026-08-08:

- `python -m pytest --cov=readme_agent --cov-branch --cov-report=term-missing
  --cov-fail-under=90`: 12 passed, 1 skipped because this Windows environment did not permit
  symlink creation; total coverage was 91.11%.
- `python -m ruff check .`: passed.
- `python -m mypy`: passed with 10 source files checked.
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

Implement the typed repository-source and safe-workspace milestone, then use it to materialize and
inventory the pinned routine benchmark profile for the first recorded baseline.
