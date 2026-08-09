# AI README Agent

AI README Agent is an evidence-driven tool for inspecting software repositories and, in later
milestones, generating trustworthy README files. The current foundation implements a passive,
deterministic inventory of a local directory. It does not execute repository code or call an LLM.

## Current capabilities

- Walk a local directory without following symbolic links.
- Exclude common secret files, dependency directories, VCS metadata, and build output.
- Enforce configurable limits for file count and individual file size.
- Detect likely binary files using a small content sample.
- Emit a stable, structured JSON report to standard output or a file.

Cloning remote repositories, classification, specialized analyzers, README generation, API
endpoints, and GitHub pull requests are intentionally deferred to later milestones.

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
readme-agent inventory C:\path\to\repository
```

Write JSON to a file and override safety limits:

```powershell
readme-agent inventory C:\path\to\repository `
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

## Benchmark corpus

Readify maintains a pinned corpus of public repositories across Python, Go, JavaScript, Java,
Rust, C, and TypeScript. The routine profile is intended for meaningful pipeline advancements;
the milestone profile adds a large resource-limit stress case. See
[`docs/benchmark-corpus.md`](docs/benchmark-corpus.md) for the repositories and execution protocol.

The current inventory-only implementation cannot acquire the remote corpus itself. Repository
materialization must be added through the safe-workspace milestone rather than a standalone clone
script.

## Quality checks

```powershell
python -m pytest --cov=readme_agent --cov-branch --cov-report=term-missing --cov-fail-under=90
python -m ruff check .
python -m mypy
```

## Safety model

Inventory is passive. It never runs builds, scripts, package managers, or code from the inspected
directory. Directory symlinks are not traversed, file symlinks are excluded, secret-like files are
excluded by name, and file content reads are limited to a small binary-detection sample. Future
stages must preserve this boundary and select evidence explicitly before sending anything to an
LLM.

## Roadmap

1. Add safe cloning with repository and timeout limits.
2. Add rule-based repository classification.
3. Add specialized, structured analyzers.
4. Add deterministic README planning and evidence-bounded LLM generation.
5. Add an API only after the local workflow is stable.
6. Add a dry-run-first GitHub pull-request workflow.
