# Readify

Readify is an evidence-driven tool for inspecting software repositories and, in later milestones,
generating trustworthy README files. The current foundation validates supported repository
sources, materializes them in bounded temporary workspaces, and implements a passive, deterministic
inventory. It does not execute repository code or call an LLM.

## Current capabilities

- Validate existing local directories and public GitHub repository URLs over HTTPS.
- Copy local repositories or shallow-clone remote repositories into Readify-owned workspaces.
- Bound acquisition by elapsed time and total materialized size, with cleanup on success or failure.
- Walk a local directory without following symbolic links.
- Exclude common secret files, dependency directories, VCS metadata, and build output.
- Enforce configurable limits for file count and individual file size.
- Detect likely binary files using a small content sample.
- Emit a stable, structured JSON report to standard output or a file.
- Classify common implementation languages by text-file extension, preserving file and byte
  counts for polyglot repositories.
- Detect evidence-backed repository signals, including ecosystems, package managers, project
  configuration, and build systems, from inventoried filenames.

The current CLI remains limited to inventorying an existing local directory. Classification is
available as a typed Python boundary but is not yet exposed through the CLI. Framework detection,
specialized analyzers, README generation, API endpoints, and GitHub pull requests are intentionally
deferred to later slices and milestones.

## Prerequisites

- Python 3.12 or newer
- Git

## Development setup (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

If PowerShell execution policy prevents activation, call the virtual-environment executables
directly, for example `.\.venv\Scripts\python.exe`.

## Usage

Inventory a local repository:

```powershell
readify inventory C:\path\to\repository
```

Write JSON to a file and override safety limits:

```powershell
readify inventory C:\path\to\repository `
  --output inventory.json `
  --max-files 5000 `
  --max-file-size 1048576
```

The command exits with a non-zero status and a concise error if the path is invalid, a limit is
exceeded, or the output cannot be written.

## Output shape

```json
{
  "root": "C:/path/to/repository",
  "file_count": 2,
  "total_size_bytes": 1250,
  "files": [
    {
      "path": "pyproject.toml",
      "size_bytes": 900,
      "extension": ".toml",
      "kind": "text"
    }
  ],
  "excluded": [
    {"path": ".env", "reason": "sensitive file"}
  ]
}
```

Paths inside the report use forward slashes for portability. Results are sorted by relative path.

## Quality checks

```powershell
python -m pytest --cov=readify --cov-branch --cov-report=term-missing --cov-fail-under=90
python -m ruff check .
python -m mypy
```

## Safety model

Acquisition copies a local source or performs a shallow, non-interactive Git clone without
submodules or hooks. The context-managed workspace is removed after success or failure, and its
timeout and total-size limits are separate from inventory limits. Inventory is passive: it never
runs builds, scripts, package managers, or code from the inspected directory. Directory symlinks
are not traversed, file symlinks are excluded, secret-like files are excluded by name, and file
content reads are limited to a small binary-detection sample. Future stages must preserve this
boundary and select evidence explicitly before sending anything to an LLM.

## Roadmap

1. Add rule-based repository classification.
2. Add specialized, structured analyzers.
3. Add deterministic README planning and evidence-bounded LLM generation.
4. Add an API only after the local workflow is stable.
5. Add a dry-run-first GitHub pull-request workflow.
