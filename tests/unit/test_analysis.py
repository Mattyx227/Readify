from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import cast

import pytest

import readify.analysis as analysis_module
from readify.analysis import analyze_repository
from readify.inventory import InventoryError, InventoryLimits
from readify.models import Inventory
from readify.sources import (
    LocalRepositorySource,
    PublicGitRepositorySource,
    RepositorySource,
)
from readify.workspace import (
    MaterializationLimits,
    RepositoryWorkspace,
    WorkspaceError,
)


def test_analyze_local_repository_composes_pipeline_and_cleans_workspace(
    tmp_path: Path,
) -> None:
    repository = tmp_path / "source"
    repository.mkdir()
    (repository / "main.py").write_text("print('hello')", encoding="utf-8")
    (repository / "pyproject.toml").write_text("[project]", encoding="utf-8")
    progress: list[str] = []

    result = analyze_repository(LocalRepositorySource(repository), progress=progress.append)

    assert result.source == LocalRepositorySource(repository)
    assert [language.language for language in result.classification.languages] == ["Python"]
    assert [signal.name for signal in result.classification.signals] == ["Python project"]
    assert progress == [
        "Workspace acquired",
        "Inventory complete",
        "Classification complete",
    ]
    assert not Path(result.inventory.root).exists()


def test_analysis_output_is_json_serializable_with_compact_inventory_summary(
    tmp_path: Path,
) -> None:
    repository = tmp_path / "source"
    repository.mkdir()
    (repository / "main.go").write_text("package main", encoding="utf-8")

    result = analyze_repository(LocalRepositorySource(repository))
    payload = result.to_dict()
    decoded = json.loads(json.dumps(payload))
    inventory_payload = cast(dict[str, object], payload["inventory"])

    assert decoded["source"] == {"type": "local", "path": repository.as_posix()}
    assert decoded["classification"]["languages"][0]["language"] == "Go"
    assert inventory_payload == {
        "file_count": 1,
        "total_size_bytes": 12,
        "excluded_count": 0,
    }


def test_analyze_public_source_uses_controlled_materialization(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace_root = tmp_path / "workspace"
    workspace_root.mkdir()
    (workspace_root / "go.mod").write_text("module example.com/project", encoding="utf-8")
    source = PublicGitRepositorySource("https://github.com/owner/project")
    captured: list[RepositorySource] = []

    @contextmanager
    def fake_materialize(
        received: RepositorySource,
        _limits: MaterializationLimits | None = None,
    ) -> Iterator[RepositoryWorkspace]:
        captured.append(received)
        yield RepositoryWorkspace(workspace_root)

    monkeypatch.setattr(analysis_module, "materialize", fake_materialize)

    result = analyze_repository(source)

    assert captured == [source]
    assert result.to_dict()["source"] == {
        "type": "public-git",
        "url": "https://github.com/owner/project.git",
    }
    assert [signal.name for signal in result.classification.signals] == ["Go modules"]


def test_analysis_propagates_materialization_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = PublicGitRepositorySource("https://github.com/owner/project")

    @contextmanager
    def fail_materialize(
        _source: RepositorySource,
        _limits: MaterializationLimits | None = None,
    ) -> Iterator[RepositoryWorkspace]:
        raise WorkspaceError("controlled acquisition failure")
        yield  # pragma: no cover

    monkeypatch.setattr(analysis_module, "materialize", fail_materialize)

    with pytest.raises(WorkspaceError, match="controlled acquisition failure"):
        analyze_repository(source)


def test_analysis_cleans_workspace_when_inventory_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repository = tmp_path / "source"
    repository.mkdir()
    (repository / "main.py").write_text("pass", encoding="utf-8")
    observed_workspace_roots: list[Path] = []

    def fail_inventory(
        root: Path, _limits: InventoryLimits | None = None
    ) -> Inventory:
        observed_workspace_roots.append(root)
        raise InventoryError("controlled inventory failure")

    monkeypatch.setattr(analysis_module, "inventory_directory", fail_inventory)

    with pytest.raises(InventoryError, match="controlled inventory failure"):
        analyze_repository(LocalRepositorySource(repository))

    assert len(observed_workspace_roots) == 1
    assert not observed_workspace_roots[0].exists()
