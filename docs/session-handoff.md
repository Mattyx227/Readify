# Session handoff

Update this file after meaningful work changes the repository's operational state. Keep stable
architecture and rationale in `project-context.md`.

## Current repository state

- Python 3.12 package and distribution `readify`, version `0.1.0`.
- CLI command `readify inventory` inventories an existing local directory and emits JSON.
- Implemented modules: typed repository sources, context-managed workspace materialization,
  immutable inventory and classification models, passive bounded scanner, deterministic language
  and repository-signal classifier, and inventory CLI serialization.
- Repository-source validation accepts existing local directories and public GitHub HTTPS URLs.
  Materialization copies local sources or performs guarded shallow Git clones into isolated,
  size-limited temporary workspaces with an acquisition timeout and unconditional cleanup.
- Unit tests cover repository-source validation, workspace acquisition and cleanup, inventory, and
  CLI behavior.
- A lightweight GitHub Actions gate enforces 90% branch-aware coverage, Ruff linting, and strict
  mypy checks on Python 3.12.
- The CLI is not yet wired to the source, workspace, or classifier APIs. No framework or broader
  tooling classification, analyzer registry, evidence bundle, README generation or validation,
  LLM integration, API, or Git delivery exists.

## Latest completed milestone

Repository source and safe workspace.

## Active milestone

Classification. See `roadmap.md` for scope and exit criteria.

## Latest session decisions

- Aligned the distribution, Python package, module entry point, and CLI command on `readify` without
  legacy aliases. The early version makes a clean migration preferable to compatibility scaffolding.
- Added a pure `classify_repository(Inventory) -> RepositoryClassification` boundary. It cannot
  walk the workspace, open files, execute repository content, or invoke an LLM.
- Language classification covers a practical MVP extension set, ignores non-text files and unknown
  or configuration/documentation extensions, preserves polyglot results, and orders them by
  descending source bytes with a language-name tie-breaker.
- Generic repository signals group matching inventory paths under evidence-backed names and
  categories. `package.json` identifies the Node.js ecosystem but does not imply npm; npm, Yarn,
  and pnpm require their respective lockfiles.
- `requirements.txt` does not imply pip because its consumer cannot be proven from its filename.
  Go source and module files and Rust source and Cargo files have direct deterministic coverage;
  related configuration and lock paths are retained as evidence.
- Kept framework detection, broader tooling detection, content parsing, classifier CLI output, an
  analyzer registry, and scoring or confidence systems outside this slice.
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

Checks after refining the first deterministic classifier slice on 2026-08-12:

- Focused classifier tests: 14 passed.
- `python -m pytest --basetemp <external-temp> -o cache_dir=<external-cache>
  --cov=readify --cov-branch --cov-report=term-missing --cov-fail-under=90`: 73 passed,
  2 skipped because this Windows environment did not permit symlink creation; total coverage was
  93.26%, with 100% branch coverage for the classifier.
- `python -m ruff check .`: passed.
- `python -m mypy`: passed with 15 source files checked.
- `git diff --check`: passed.

Checks after aligning all product and technical identifiers on 2026-08-12:

- The `readify` distribution installed successfully in editable mode. Distribution metadata,
  `import readify`, `python -m readify --help`, and `readify --help` all resolved correctly; the
  former import package was not discoverable.
- An exhaustive tracked-workspace scan found no former distribution, package, or CLI identifiers.
- `python -m pytest --basetemp <external-temp> -o cache_dir=<external-cache> --cov=readify
  --cov-branch --cov-report=term-missing --cov-fail-under=90`: 59 passed, 2 skipped because this
  Windows environment did not permit symlink creation; total coverage was 92.56%.
- `python -m ruff check .`: passed.
- `python -m mypy`: passed with 13 source files checked.
- `git diff --check`: passed.

The local virtual environment used Python 3.14.7; CI remains configured for Python 3.12.

## Known issues and open questions

- The symlink-specific unit test is skipped when the host cannot create symlinks.

## Recommended next action

Add the next small classifier slice: conservative framework detection from unambiguous normalized
inventory filenames and paths. Keep dependency-file content parsing and other bounded reads for the
later analyzer/evidence stage, and do not give the classifier workspace access.
