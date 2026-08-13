"""Bounded materialization of repository sources into owned workspaces."""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from readme_agent.sources import (
    LocalRepositorySource,
    PublicGitRepositorySource,
    RepositorySource,
)

COPY_CHUNK_SIZE = 1024 * 1024
GIT_POLL_INTERVAL_SECONDS = 0.25
GIT_TERMINATION_GRACE_SECONDS = 5.0
GIT_ERROR_OUTPUT_LIMIT = 1000
DEFAULT_TIMEOUT_SECONDS = 60.0
DEFAULT_MAX_WORKSPACE_SIZE_BYTES = 500 * 1024 * 1024

UNSAFE_GIT_ENVIRONMENT_VARIABLES = frozenset(
    {
        "GIT_ALTERNATE_OBJECT_DIRECTORIES",
        "GIT_ASKPASS",
        "GIT_CEILING_DIRECTORIES",
        "GIT_COMMON_DIR",
        "GIT_CONFIG_COUNT",
        "GIT_CONFIG_GLOBAL",
        "GIT_CONFIG_NOSYSTEM",
        "GIT_CONFIG_SYSTEM",
        "GIT_DIR",
        "GIT_EXEC_PATH",
        "GIT_INDEX_FILE",
        "GIT_OBJECT_DIRECTORY",
        "GIT_PROXY_COMMAND",
        "GIT_SSH",
        "GIT_SSH_COMMAND",
        "GIT_TEMPLATE_DIR",
        "GIT_WORK_TREE",
    }
)


class WorkspaceError(Exception):
    """Base exception for expected workspace materialization failures."""


class WorkspaceLimitError(WorkspaceError):
    """Raised when a materialization resource limit is exceeded."""


class WorkspaceTimeoutError(WorkspaceLimitError):
    """Raised when materialization exceeds its acquisition timeout."""


@dataclass(frozen=True, slots=True)
class MaterializationLimits:
    """Resource bounds for acquisition, separate from inventory limits."""

    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS
    max_workspace_size_bytes: int = DEFAULT_MAX_WORKSPACE_SIZE_BYTES

    def __post_init__(self) -> None:
        if self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be greater than zero")
        if self.max_workspace_size_bytes <= 0:
            raise ValueError("max_workspace_size_bytes must be greater than zero")


@dataclass(frozen=True, slots=True)
class RepositoryWorkspace:
    """A Readify-owned repository root valid for one materialization context."""

    root: Path

    def __post_init__(self) -> None:
        if not isinstance(self.root, Path):
            raise TypeError("root must be a pathlib.Path")
        try:
            resolved = self.root.resolve(strict=True)
        except OSError as exc:
            raise WorkspaceError(f"workspace root is not a directory: {self.root}") from exc
        if not resolved.is_dir():
            raise WorkspaceError(f"workspace root is not a directory: {resolved}")
        object.__setattr__(self, "root", resolved)


@contextmanager
def materialize(
    source: RepositorySource,
    limits: MaterializationLimits | None = None,
) -> Iterator[RepositoryWorkspace]:
    """Materialize *source* into an owned workspace and always clean it up."""

    limits = limits or MaterializationLimits()
    deadline = time.monotonic() + limits.timeout_seconds

    with TemporaryDirectory(prefix="readify-") as temporary_directory:
        owned_root = Path(temporary_directory).resolve()
        workspace_root = owned_root / "repository"

        try:
            if isinstance(source, LocalRepositorySource):
                if owned_root.is_relative_to(source.path):
                    raise WorkspaceError("owned workspace must not be inside the local source")
                workspace_root.mkdir()
                _copy_local_directory(
                    source.path,
                    workspace_root,
                    limits=limits,
                    deadline=deadline,
                    size_bytes=0,
                )
            elif isinstance(source, PublicGitRepositorySource):
                _clone_public_repository(
                    source,
                    workspace_root,
                    owned_root=owned_root,
                    limits=limits,
                    deadline=deadline,
                )
            else:
                raise TypeError("source must be a supported RepositorySource")
        except OSError as exc:
            raise WorkspaceError(f"could not materialize repository workspace: {exc}") from exc

        yield RepositoryWorkspace(workspace_root)


def _clone_public_repository(
    source: PublicGitRepositorySource,
    destination: Path,
    *,
    owned_root: Path,
    limits: MaterializationLimits,
    deadline: float,
) -> None:
    git_executable = shutil.which("git")
    if git_executable is None:
        raise WorkspaceError("Git is required to materialize a public repository")

    empty_git_directory = owned_root / "git-empty"
    empty_git_directory.mkdir()
    command = [
        git_executable,
        "-c",
        f"core.hooksPath={empty_git_directory}",
        "-c",
        "credential.helper=",
        "-c",
        "filter.lfs.smudge=",
        "-c",
        "filter.lfs.required=false",
        "-c",
        "protocol.file.allow=never",
        "-c",
        "protocol.ext.allow=never",
        "-c",
        "submodule.recurse=false",
        "clone",
        "--depth=1",
        "--single-branch",
        "--no-tags",
        "--no-recurse-submodules",
        f"--template={empty_git_directory}",
        "--quiet",
        "--",
        source.url,
        str(destination),
    ]

    process = subprocess.Popen(
        command,
        cwd=owned_root,
        env=_git_environment(),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        shell=False,
    )
    standard_error = ""
    try:
        while True:
            remaining_seconds = deadline - time.monotonic()
            if remaining_seconds <= 0:
                raise WorkspaceTimeoutError(
                    "repository acquisition exceeded timeout of "
                    f"{limits.timeout_seconds:g} seconds"
                )
            try:
                _, standard_error = process.communicate(
                    timeout=min(GIT_POLL_INTERVAL_SECONDS, remaining_seconds)
                )
                break
            except subprocess.TimeoutExpired:
                _enforce_workspace_size(destination, limits.max_workspace_size_bytes)

        if process.returncode != 0:
            detail = _concise_git_error(standard_error)
            message = f"Git clone failed with exit code {process.returncode}"
            if detail:
                message = f"{message}: {detail}"
            raise WorkspaceError(message)
        _enforce_workspace_size(destination, limits.max_workspace_size_bytes)
    except BaseException:
        _stop_process(process)
        raise


def _git_environment() -> dict[str, str]:
    environment = os.environ.copy()
    for name in tuple(environment):
        normalized_name = name.upper()
        if (
            normalized_name in UNSAFE_GIT_ENVIRONMENT_VARIABLES
            or normalized_name.startswith("GIT_CONFIG_KEY_")
            or normalized_name.startswith("GIT_CONFIG_VALUE_")
        ):
            del environment[name]

    environment.update(
        {
            "GIT_CONFIG_COUNT": "0",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_TERMINAL_PROMPT": "0",
            "GCM_INTERACTIVE": "Never",
        }
    )
    return environment


def _stop_process(process: subprocess.Popen[str]) -> None:
    if process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=GIT_TERMINATION_GRACE_SECONDS)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def _concise_git_error(standard_error: str) -> str:
    return " ".join(standard_error.split())[-GIT_ERROR_OUTPUT_LIMIT:]


def _enforce_workspace_size(root: Path, maximum: int) -> None:
    if not root.exists():
        return
    size_bytes = _workspace_size(root)
    if size_bytes > maximum:
        raise WorkspaceLimitError(f"workspace size exceeds limit of {maximum} bytes")


def _workspace_size(root: Path) -> int:
    total = 0
    pending = [root]
    while pending:
        current = pending.pop()
        try:
            entries = os.scandir(current)
        except FileNotFoundError:
            continue
        with entries:
            for entry in entries:
                path = Path(entry.path)
                if path.is_junction():
                    raise WorkspaceError(f"materialized repository contains a junction: {path}")
                try:
                    if entry.is_dir(follow_symlinks=False):
                        pending.append(path)
                    else:
                        total += entry.stat(follow_symlinks=False).st_size
                except FileNotFoundError:
                    continue
    return total


def _copy_local_directory(
    source: Path,
    destination: Path,
    *,
    limits: MaterializationLimits,
    deadline: float,
    size_bytes: int,
) -> int:
    _check_deadline(deadline, limits.timeout_seconds)

    with os.scandir(source) as entries:
        for entry in sorted(entries, key=lambda item: item.name.casefold()):
            _check_deadline(deadline, limits.timeout_seconds)
            source_path = Path(entry.path)
            destination_path = destination / entry.name

            if source_path.is_junction():
                raise WorkspaceError(f"local repository contains a junction: {source_path}")
            if entry.is_symlink():
                target = os.readlink(source_path)
                metadata = entry.stat(follow_symlinks=False)
                directory_attribute = getattr(stat, "FILE_ATTRIBUTE_DIRECTORY", 0)
                target_is_directory = bool(
                    getattr(metadata, "st_file_attributes", 0) & directory_attribute
                )
                size_bytes = _add_size(
                    size_bytes,
                    len(os.fsencode(target)),
                    limits.max_workspace_size_bytes,
                )
                os.symlink(target, destination_path, target_is_directory=target_is_directory)
                continue
            if entry.is_dir(follow_symlinks=False):
                destination_path.mkdir()
                size_bytes = _copy_local_directory(
                    source_path,
                    destination_path,
                    limits=limits,
                    deadline=deadline,
                    size_bytes=size_bytes,
                )
                continue

            metadata = entry.stat(follow_symlinks=False)
            if not stat.S_ISREG(metadata.st_mode):
                raise WorkspaceError(
                    f"local repository contains an unsupported filesystem entry: {source_path}"
                )
            size_bytes = _copy_regular_file(
                source_path,
                destination_path,
                limits=limits,
                deadline=deadline,
                size_bytes=size_bytes,
            )

    return size_bytes


def _copy_regular_file(
    source: Path,
    destination: Path,
    *,
    limits: MaterializationLimits,
    deadline: float,
    size_bytes: int,
) -> int:
    open_flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    source_descriptor = os.open(source, open_flags)
    try:
        if not stat.S_ISREG(os.fstat(source_descriptor).st_mode):
            raise WorkspaceError(f"local repository file changed during copying: {source}")
        with (
            os.fdopen(source_descriptor, "rb", closefd=False) as source_stream,
            destination.open("xb") as destination_stream,
        ):
            while chunk := source_stream.read(COPY_CHUNK_SIZE):
                _check_deadline(deadline, limits.timeout_seconds)
                size_bytes = _add_size(
                    size_bytes,
                    len(chunk),
                    limits.max_workspace_size_bytes,
                )
                destination_stream.write(chunk)
    finally:
        os.close(source_descriptor)

    return size_bytes


def _add_size(current: int, added: int, maximum: int) -> int:
    total = current + added
    if total > maximum:
        raise WorkspaceLimitError(f"workspace size exceeds limit of {maximum} bytes")
    return total


def _check_deadline(deadline: float, timeout_seconds: float) -> None:
    if time.monotonic() >= deadline:
        raise WorkspaceTimeoutError(
            f"repository acquisition exceeded timeout of {timeout_seconds:g} seconds"
        )
