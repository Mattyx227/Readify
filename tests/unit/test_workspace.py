from __future__ import annotations

import os
import subprocess
from collections.abc import Callable
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal, cast

import pytest

import readme_agent.workspace as workspace_module
from readme_agent.inventory import inventory_directory
from readme_agent.sources import (
    LocalRepositorySource,
    PublicGitRepositorySource,
    RepositorySource,
)
from readme_agent.workspace import (
    MaterializationLimits,
    RepositoryWorkspace,
    WorkspaceError,
    WorkspaceLimitError,
    WorkspaceTimeoutError,
    materialize,
)


class FakeGitProcess:
    def __init__(self, outcome: Literal["success", "failure", "running"] = "success") -> None:
        self.outcome = outcome
        self.returncode: int | None = 128 if outcome == "failure" else 0
        if outcome == "running":
            self.returncode = None
        self.terminated = False
        self.killed = False

    def communicate(self, timeout: float | None = None) -> tuple[str, str]:
        if self.outcome == "running":
            raise subprocess.TimeoutExpired("git", timeout or 0.0)
        if self.outcome == "failure":
            return "", "fatal: repository is unavailable\n"
        return "", ""

    def poll(self) -> int | None:
        return self.returncode

    def terminate(self) -> None:
        self.terminated = True
        self.returncode = -15

    def wait(self, timeout: float | None = None) -> int:
        assert self.returncode is not None
        return self.returncode

    def kill(self) -> None:
        self.killed = True
        self.returncode = -9


class StubbornGitProcess(FakeGitProcess):
    def __init__(self) -> None:
        super().__init__("running")
        self.wait_calls = 0

    def wait(self, timeout: float | None = None) -> int:
        self.wait_calls += 1
        if self.wait_calls == 1:
            raise subprocess.TimeoutExpired("git", timeout or 0.0)
        assert self.returncode is not None
        return self.returncode


def _track_temporary_directories(
    monkeypatch: pytest.MonkeyPatch, temporary_parent: Path
) -> list[Path]:
    created: list[Path] = []

    def factory(*, prefix: str) -> TemporaryDirectory[str]:
        temporary_directory = TemporaryDirectory(prefix=prefix, dir=temporary_parent)
        created.append(Path(temporary_directory.name))
        return temporary_directory

    monkeypatch.setattr(workspace_module, "TemporaryDirectory", factory)
    return created


def _install_fake_git(
    monkeypatch: pytest.MonkeyPatch,
    process: FakeGitProcess,
    *,
    create_workspace: Callable[[Path], None] | None = None,
) -> dict[str, object]:
    captured: dict[str, object] = {}
    monkeypatch.setattr(
        "readme_agent.workspace.shutil.which", lambda _name: "C:/Git/bin/git.exe"
    )

    def popen(command: list[str], **kwargs: object) -> FakeGitProcess:
        captured["command"] = command
        captured.update(kwargs)
        if create_workspace is not None:
            create_workspace(Path(command[-1]))
        return process

    monkeypatch.setattr("readme_agent.workspace.subprocess.Popen", popen)
    return captured


def test_local_repository_is_copied_in_owned_workspace_and_inventoried(
    tmp_path: Path,
) -> None:
    source_path = tmp_path / "source"
    source_path.mkdir()
    (source_path / "README.md").write_text("# Original", encoding="utf-8")
    (source_path / "src").mkdir()
    (source_path / "src" / "main.py").write_text("pass", encoding="utf-8")

    with materialize(LocalRepositorySource(source_path)) as workspace:
        owned_parent = workspace.root.parent
        assert workspace.root != source_path
        assert (workspace.root / "README.md").read_text(encoding="utf-8") == "# Original"

        (workspace.root / "README.md").write_text("# Workspace", encoding="utf-8")
        inventory = inventory_directory(workspace.root)

        assert [record.path for record in inventory.files] == ["README.md", "src/main.py"]
        assert source_path.joinpath("README.md").read_text(encoding="utf-8") == "# Original"

    assert not owned_parent.exists()


def test_workspace_is_cleaned_up_when_consumer_fails(tmp_path: Path) -> None:
    source_path = tmp_path / "source"
    source_path.mkdir()
    owned_parent: Path | None = None

    with (
        pytest.raises(RuntimeError, match="consumer failed"),
        materialize(LocalRepositorySource(source_path)) as workspace,
    ):
        owned_parent = workspace.root.parent
        raise RuntimeError("consumer failed")

    assert owned_parent is not None
    assert not owned_parent.exists()


def test_local_size_limit_removes_partial_workspace(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_path = tmp_path / "source"
    source_path.mkdir()
    (source_path / "large.txt").write_bytes(b"12345")
    temporary_parent = tmp_path / "temporary"
    temporary_parent.mkdir()
    created = _track_temporary_directories(monkeypatch, temporary_parent)

    with (
        pytest.raises(WorkspaceLimitError, match="workspace size"),
        materialize(
            LocalRepositorySource(source_path),
            MaterializationLimits(max_workspace_size_bytes=4),
        ),
    ):
        pytest.fail("an oversized workspace must not be yielded")

    assert len(created) == 1
    assert not created[0].exists()
    assert source_path.joinpath("large.txt").read_bytes() == b"12345"


def test_local_timeout_removes_partial_workspace(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_path = tmp_path / "source"
    source_path.mkdir()
    (source_path / "file.txt").write_text("content", encoding="utf-8")
    temporary_parent = tmp_path / "temporary"
    temporary_parent.mkdir()
    created = _track_temporary_directories(monkeypatch, temporary_parent)
    monotonic_values = iter((0.0, 2.0))
    monkeypatch.setattr(
        "readme_agent.workspace.time.monotonic", lambda: next(monotonic_values)
    )

    with (
        pytest.raises(WorkspaceTimeoutError, match="timeout of 1 seconds"),
        materialize(
            LocalRepositorySource(source_path), MaterializationLimits(timeout_seconds=1)
        ),
    ):
        pytest.fail("a timed-out workspace must not be yielded")

    assert len(created) == 1
    assert not created[0].exists()


def test_local_symlink_is_preserved_without_copying_its_target(tmp_path: Path) -> None:
    source_path = tmp_path / "source"
    source_path.mkdir()
    external = tmp_path / "external.txt"
    external.write_text("outside", encoding="utf-8")
    link = source_path / "external-link"
    try:
        link.symlink_to(external)
    except OSError:
        pytest.skip("creating symlinks is not permitted on this system")

    with materialize(LocalRepositorySource(source_path)) as workspace:
        copied_link = workspace.root / link.name

        assert copied_link.is_symlink()
        assert os.readlink(copied_link) == os.readlink(link)
        inventory = inventory_directory(workspace.root)
        assert [(item.path, item.reason) for item in inventory.excluded] == [
            ("external-link", "symbolic link")
        ]


@pytest.mark.parametrize(
    "limits",
    [
        MaterializationLimits(timeout_seconds=1),
        MaterializationLimits(max_workspace_size_bytes=1),
    ],
)
def test_materialization_limits_are_independent_from_inventory_limits(
    limits: MaterializationLimits,
) -> None:
    assert limits.timeout_seconds > 0
    assert limits.max_workspace_size_bytes > 0


@pytest.mark.parametrize(
    ("argument", "message"),
    [
        ({"timeout_seconds": 0}, "timeout_seconds"),
        ({"max_workspace_size_bytes": 0}, "max_workspace_size_bytes"),
    ],
)
def test_materialization_limits_must_be_positive(
    argument: dict[str, int], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        MaterializationLimits(**argument)


def test_repository_workspace_requires_an_existing_directory(tmp_path: Path) -> None:
    with pytest.raises(WorkspaceError, match="not a directory"):
        RepositoryWorkspace(tmp_path / "missing")
    file_path = tmp_path / "file.txt"
    file_path.write_text("content", encoding="utf-8")
    with pytest.raises(WorkspaceError, match="not a directory"):
        RepositoryWorkspace(file_path)
    with pytest.raises(TypeError, match=r"pathlib\.Path"):
        RepositoryWorkspace(cast(Path, str(tmp_path)))


def test_materialize_rejects_an_unsupported_source() -> None:
    with pytest.raises(TypeError, match="supported RepositorySource"), materialize(
        cast(RepositorySource, object())
    ):
        pytest.fail("an unsupported source must not yield a workspace")


def test_local_acquisition_error_is_actionable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_path = tmp_path / "source"
    source_path.mkdir()

    def fail_copy(*_args: object, **_kwargs: object) -> int:
        raise PermissionError("access denied")

    monkeypatch.setattr("readme_agent.workspace._copy_local_directory", fail_copy)

    with pytest.raises(WorkspaceError, match=r"could not materialize.*access denied"), materialize(
        LocalRepositorySource(source_path)
    ):
        pytest.fail("an inaccessible source must not yield a workspace")


def test_owned_workspace_cannot_be_created_inside_local_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_path = tmp_path / "source"
    source_path.mkdir()
    created = _track_temporary_directories(monkeypatch, source_path)

    with pytest.raises(WorkspaceError, match="must not be inside"), materialize(
        LocalRepositorySource(source_path)
    ):
        pytest.fail("a recursively nested workspace must not be yielded")

    assert not created[0].exists()


def test_public_repository_uses_guarded_shallow_clone_and_cleans_up(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    process = FakeGitProcess()

    def create_workspace(root: Path) -> None:
        root.mkdir()
        (root / "README.md").write_text("# Remote", encoding="utf-8")

    monkeypatch.setenv("GIT_DIR", "unsafe")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "filter.bad.smudge")
    captured = _install_fake_git(
        monkeypatch, process, create_workspace=create_workspace
    )

    with materialize(
        PublicGitRepositorySource("https://github.com/owner/repository")
    ) as workspace:
        owned_parent = workspace.root.parent
        assert workspace.root.joinpath("README.md").read_text(encoding="utf-8") == "# Remote"

    command = cast(list[str], captured["command"])
    environment = cast(dict[str, str], captured["env"])
    assert command[0] == "C:/Git/bin/git.exe"
    assert command[-2:] == [
        "https://github.com/owner/repository.git",
        str(owned_parent / "repository"),
    ]
    assert {
        "--depth=1",
        "--single-branch",
        "--no-tags",
        "--no-recurse-submodules",
        "--quiet",
    }.issubset(command)
    assert "credential.helper=" in command
    assert "protocol.file.allow=never" in command
    assert "protocol.ext.allow=never" in command
    assert any(item.startswith("core.hooksPath=") for item in command)
    assert any(item.startswith("--template=") for item in command)
    assert captured["shell"] is False
    assert captured["stdin"] == subprocess.DEVNULL
    assert environment["GIT_TERMINAL_PROMPT"] == "0"
    assert environment["GIT_CONFIG_GLOBAL"] == os.devnull
    assert environment["GIT_CONFIG_NOSYSTEM"] == "1"
    assert "GIT_DIR" not in environment
    assert "GIT_CONFIG_KEY_0" not in environment
    assert not owned_parent.exists()


def test_public_repository_reports_missing_git(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    temporary_parent = tmp_path / "temporary"
    temporary_parent.mkdir()
    created = _track_temporary_directories(monkeypatch, temporary_parent)
    monkeypatch.setattr("readme_agent.workspace.shutil.which", lambda _name: None)

    with (
        pytest.raises(WorkspaceError, match="Git is required"),
        materialize(PublicGitRepositorySource("https://github.com/owner/repository")),
    ):
        pytest.fail("a missing Git executable must not yield a workspace")

    assert len(created) == 1
    assert not created[0].exists()


def test_public_repository_reports_clone_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    process = FakeGitProcess("failure")
    _install_fake_git(monkeypatch, process)
    created = _track_temporary_directories(monkeypatch, tmp_path)

    with (
        pytest.raises(
            WorkspaceError, match=r"exit code 128.*repository is unavailable"
        ),
        materialize(PublicGitRepositorySource("https://github.com/owner/repository")),
    ):
        pytest.fail("a failed clone must not yield a workspace")

    assert not created[0].exists()


def test_public_repository_timeout_terminates_git_and_cleans_up(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    process = FakeGitProcess("running")
    _install_fake_git(monkeypatch, process)
    created = _track_temporary_directories(monkeypatch, tmp_path)
    monotonic_values = iter((0.0, 2.0))
    monkeypatch.setattr(
        "readme_agent.workspace.time.monotonic", lambda: next(monotonic_values)
    )

    with (
        pytest.raises(WorkspaceTimeoutError, match="timeout of 1 seconds"),
        materialize(
            PublicGitRepositorySource("https://github.com/owner/repository"),
            MaterializationLimits(timeout_seconds=1),
        ),
    ):
        pytest.fail("a timed-out clone must not yield a workspace")

    assert process.terminated
    assert not created[0].exists()


def test_public_repository_size_limit_terminates_git_and_cleans_up(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    process = FakeGitProcess("running")

    def create_oversized_workspace(root: Path) -> None:
        root.mkdir()
        (root / "large.bin").write_bytes(b"12345")

    _install_fake_git(
        monkeypatch, process, create_workspace=create_oversized_workspace
    )
    created = _track_temporary_directories(monkeypatch, tmp_path)
    monotonic_values = iter((0.0, 0.1))
    monkeypatch.setattr(
        "readme_agent.workspace.time.monotonic", lambda: next(monotonic_values)
    )

    with (
        pytest.raises(WorkspaceLimitError, match="workspace size"),
        materialize(
            PublicGitRepositorySource("https://github.com/owner/repository"),
            MaterializationLimits(max_workspace_size_bytes=4),
        ),
    ):
        pytest.fail("an oversized clone must not yield a workspace")

    assert process.terminated
    assert not created[0].exists()


def test_completed_clone_is_rejected_when_final_workspace_is_oversized(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    process = FakeGitProcess()

    def create_oversized_workspace(root: Path) -> None:
        root.mkdir()
        (root / "large.bin").write_bytes(b"12345")

    _install_fake_git(
        monkeypatch, process, create_workspace=create_oversized_workspace
    )
    created = _track_temporary_directories(monkeypatch, tmp_path)

    with pytest.raises(WorkspaceLimitError, match="workspace size"), materialize(
        PublicGitRepositorySource("https://github.com/owner/repository"),
        MaterializationLimits(max_workspace_size_bytes=4),
    ):
        pytest.fail("an oversized completed clone must not yield a workspace")

    assert not process.terminated
    assert not created[0].exists()


def test_size_check_allows_a_workspace_that_does_not_exist(tmp_path: Path) -> None:
    workspace_module._enforce_workspace_size(tmp_path / "missing", maximum=1)


def test_process_is_killed_when_it_does_not_terminate() -> None:
    process = StubbornGitProcess()

    workspace_module._stop_process(cast(subprocess.Popen[str], process))

    assert process.terminated
    assert process.killed
