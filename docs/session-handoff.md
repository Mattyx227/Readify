# Session handoff

Update this file after meaningful work changes the repository's operational state. Keep stable
architecture and rationale in `project-context.md`.

## Current repository state

- Python 3.12 package `readme_agent`, distributed as `ai-readme-agent` version `0.1.0`.
- CLI command `readme-agent inventory` inventories an existing local directory and emits JSON.
- Implemented modules: typed repository sources, context-managed workspace materialization,
  immutable inventory models, passive bounded scanner, and CLI serialization.
- Repository-source validation accepts existing local directories and public GitHub HTTPS URLs.
  Materialization copies local sources or performs guarded shallow Git clones into isolated,
  size-limited temporary workspaces with an acquisition timeout and unconditional cleanup.
- Unit tests cover repository-source validation, workspace acquisition and cleanup, inventory, and
  CLI behavior.
- A lightweight GitHub Actions gate enforces 90% branch-aware coverage, Ruff linting, and strict
  mypy checks on Python 3.12.
- The CLI is not yet wired to the source and workspace APIs. No classifier, analyzer registry,
  evidence bundle, README generation or validation, LLM integration, API, or Git delivery exists.

## Latest completed milestone

Repository source and safe workspace.

## Active milestone

Classification. See `roadmap.md` for scope and exit criteria.

## Latest session decisions

- Standardized human-facing project wording on Readify. The installed distribution, Python import
  package, and CLI keep their existing technical identifiers pending a separately scoped migration.
- Added a frozen, slotted `RepositoryWorkspace` containing only its owned root path, with lifecycle
  controlled by the `materialize` context manager.
- Added acquisition limits of 60 seconds and 500 MiB. These apply to the complete workspace and
  remain separate from inventory limits.
- Local materialization streams a copy without following links, preserves symlinks as links, and
  rejects junctions and unsupported filesystem entries. Public Git materialization is shallow,
  non-interactive, unauthenticated, hook-disabled, and does not initialize submodules.
- Kept CLI integration, revision selection, provider abstractions, classification, and later
  pipeline stages outside the workspace change.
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

Checks after standardizing human-facing product wording on 2026-08-12:

- A case-insensitive repository scan found no remaining legacy human-facing product-name variants.
  Remaining related matches are intentional distribution, import-package, CLI, test, and CI
  identifiers.
- `python -m pytest --basetemp <external-temp> -o cache_dir=<external-cache>
  --cov=readme_agent --cov-branch --cov-report=term-missing --cov-fail-under=90`: 59 passed,
  2 skipped because this Windows environment did not permit symlink creation; total coverage was
  92.56%.
- `python -m ruff check .`: passed.
- `python -m mypy`: passed with 13 source files checked.
- `git diff --check`: passed.

Checks after adding safe workspace materialization on 2026-08-12:

- `python -m pytest --basetemp <external-temp> -o cache_dir=<external-cache>
  --cov=readme_agent --cov-branch --cov-report=term-missing --cov-fail-under=90`: 59 passed,
  2 skipped because this Windows environment did not permit symlink creation; total coverage was
  92.56%.
- Focused workspace tests: 20 passed, 1 skipped for the same symlink restriction.
- `python -m ruff check .`: passed.
- `python -m mypy`: passed with 13 source files checked.
- A live smoke test shallow-cloned `octocat/Hello-World`, inventoried its one file, and confirmed
  the owned workspace was removed after context exit.
- `git diff --check`: passed.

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

- The distribution, import package, and CLI retain legacy technical identifiers. Changing them
  requires an explicit compatibility and migration plan; it is not part of the wording cleanup.
- The symlink-specific unit test is skipped when the host cannot create symlinks.

## Recommended next action

Design the deterministic repository-classification boundary using normalized inventory output;
do not give the classifier unrestricted workspace access.
