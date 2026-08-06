"""Passive and bounded local repository inventory."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from readme_agent.models import ExcludedRecord, FileRecord, Inventory

DEFAULT_EXCLUDED_DIRECTORIES = frozenset(
    {
        ".git",
        ".hg",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        ".svn",
        ".tox",
        ".venv",
        "__pycache__",
        "build",
        "coverage",
        "dist",
        "htmlcov",
        "node_modules",
        "target",
        "vendor",
    }
)
SENSITIVE_FILE_NAMES = frozenset(
    {
        ".env",
        ".npmrc",
        ".pypirc",
        "credentials",
        "credentials.json",
        "id_dsa",
        "id_ed25519",
        "id_rsa",
        "secrets.json",
    }
)
SENSITIVE_SUFFIXES = (".key", ".p12", ".pfx", ".pem")
SAFE_ENV_TEMPLATE_NAMES = frozenset({".env.example", ".env.sample", ".env.template"})
BINARY_SAMPLE_SIZE = 8_192


class InventoryError(Exception):
    """Base exception for expected inventory failures."""


class InventoryLimitError(InventoryError):
    """Raised when a configured inventory limit is exceeded."""


@dataclass(frozen=True, slots=True)
class InventoryLimits:
    """Bounds that keep passive inspection predictable."""

    max_files: int = 10_000
    max_file_size: int = 1_048_576
    max_total_size: int = 100 * 1_048_576

    def __post_init__(self) -> None:
        for field_name in ("max_files", "max_file_size", "max_total_size"):
            if getattr(self, field_name) <= 0:
                raise ValueError(f"{field_name} must be greater than zero")


def inventory_directory(root: Path, limits: InventoryLimits | None = None) -> Inventory:
    """Build a safe inventory of *root* without following symbolic links."""

    limits = limits or InventoryLimits()
    root = root.expanduser().resolve(strict=True)
    if not root.is_dir():
        raise InventoryError(f"not a directory: {root}")

    files: list[FileRecord] = []
    excluded: list[ExcludedRecord] = []
    total_size = 0
    seen_files = 0

    for current_dir, directory_names, file_names in os.walk(root, followlinks=False):
        current = Path(current_dir)
        kept_directories: list[str] = []
        for name in sorted(directory_names):
            path = current / name
            relative = _relative_path(path, root)
            if path.is_symlink() or path.is_junction():
                excluded.append(ExcludedRecord(relative, "symbolic link"))
            elif (
                name.casefold() in DEFAULT_EXCLUDED_DIRECTORIES
                or name.casefold().endswith(".egg-info")
            ):
                excluded.append(ExcludedRecord(relative, "excluded directory"))
            else:
                kept_directories.append(name)
        directory_names[:] = kept_directories

        for name in sorted(file_names):
            path = current / name
            relative = _relative_path(path, root)
            seen_files += 1
            if seen_files > limits.max_files:
                raise InventoryLimitError(f"file count exceeds limit of {limits.max_files}")
            reason = _file_exclusion_reason(path)
            if reason:
                excluded.append(ExcludedRecord(relative, reason))
                continue

            try:
                stat = path.stat(follow_symlinks=False)
            except OSError:
                excluded.append(ExcludedRecord(relative, "metadata unreadable"))
                continue

            if stat.st_size > limits.max_file_size:
                excluded.append(ExcludedRecord(relative, "file size limit"))
                continue
            if total_size + stat.st_size > limits.max_total_size:
                raise InventoryLimitError(
                    f"included file size exceeds limit of {limits.max_total_size} bytes"
                )

            files.append(
                FileRecord(
                    path=relative,
                    size_bytes=stat.st_size,
                    extension=path.suffix.casefold(),
                    kind=_file_kind(path),
                )
            )
            total_size += stat.st_size

    files.sort(key=lambda item: item.path.casefold())
    excluded.sort(key=lambda item: item.path.casefold())
    return Inventory(
        root=root.as_posix(),
        file_count=len(files),
        total_size_bytes=total_size,
        files=tuple(files),
        excluded=tuple(excluded),
    )


def _relative_path(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def _file_exclusion_reason(path: Path) -> str | None:
    name = path.name.casefold()
    if path.is_symlink():
        return "symbolic link"
    if name in SENSITIVE_FILE_NAMES or (
        name.startswith(".env.") and name not in SAFE_ENV_TEMPLATE_NAMES
    ):
        return "sensitive file"
    if name.endswith(SENSITIVE_SUFFIXES):
        return "sensitive file"
    return None


def _file_kind(path: Path) -> Literal["text", "binary", "unreadable"]:
    try:
        with path.open("rb") as stream:
            sample = stream.read(BINARY_SAMPLE_SIZE)
    except OSError:
        return "unreadable"
    return "binary" if b"\x00" in sample else "text"
