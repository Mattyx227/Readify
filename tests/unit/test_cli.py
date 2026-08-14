import json
from pathlib import Path

import pytest

import readify.cli as cli_module
from readify.analysis import RepositoryAnalysis
from readify.cli import main
from readify.inventory import InventoryError
from readify.models import Inventory, RepositoryClassification
from readify.sources import PublicGitRepositorySource, RepositorySource
from readify.workspace import WorkspaceError


def test_cli_outputs_inventory_json(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "README.md").write_text("# Example", encoding="utf-8")

    exit_code = main(["inventory", str(tmp_path)])

    assert exit_code == 0
    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert payload["file_count"] == 1
    assert payload["files"][0]["path"] == "README.md"


def test_cli_writes_inventory_to_file(tmp_path: Path) -> None:
    repository = tmp_path / "repository"
    repository.mkdir()
    (repository / "main.py").write_text("pass", encoding="utf-8")
    output = tmp_path / "result.json"

    exit_code = main(["inventory", str(repository), "--output", str(output)])

    assert exit_code == 0
    assert json.loads(output.read_text(encoding="utf-8"))["file_count"] == 1


def test_cli_reports_inventory_errors(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    file_path = tmp_path / "file.txt"
    file_path.write_text("content", encoding="utf-8")

    with pytest.raises(SystemExit) as exc_info:
        main(["inventory", str(file_path)])

    assert exc_info.value.code == 2
    assert "not a directory" in capsys.readouterr().err


def test_cli_analyzes_local_repository_with_json_stdout_and_progress_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repository = tmp_path / "repository"
    repository.mkdir()
    (repository / "main.py").write_text("pass", encoding="utf-8")
    (repository / "pyproject.toml").write_text("[project]", encoding="utf-8")

    exit_code = main(["analyze", str(repository)])

    assert exit_code == 0
    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert payload["source"] == {"type": "local", "path": repository.as_posix()}
    assert [item["language"] for item in payload["classification"]["languages"]] == [
        "Python"
    ]
    assert [item["name"] for item in payload["classification"]["signals"]] == [
        "Python project"
    ]
    assert payload["inventory"] == {
        "file_count": 2,
        "total_size_bytes": 13,
        "excluded_count": 0,
    }
    assert captured.err.splitlines() == [
        "Readify",
        "",
        "[ok] Source validated",
        "[ok] Workspace acquired",
        "[ok] Inventory complete",
        "[ok] Classification complete",
    ]


def test_cli_dispatches_public_github_source_without_network(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    received: list[RepositorySource] = []

    def fake_analyze(source: RepositorySource, **_kwargs: object) -> RepositoryAnalysis:
        received.append(source)
        return RepositoryAnalysis(
            source=source,
            inventory=Inventory(
                root="C:/temporary/repository",
                file_count=0,
                total_size_bytes=0,
                files=(),
                excluded=(),
            ),
            classification=RepositoryClassification(languages=(), signals=()),
        )

    monkeypatch.setattr(cli_module, "analyze_repository", fake_analyze)

    exit_code = main(["analyze", "https://github.com/owner/project"])

    assert exit_code == 0
    assert received == [PublicGitRepositorySource("https://github.com/owner/project")]
    payload = json.loads(capsys.readouterr().out)
    assert payload["source"] == {
        "type": "public-git",
        "url": "https://github.com/owner/project.git",
    }


def test_cli_reports_invalid_analysis_source(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing"

    with pytest.raises(SystemExit) as exc_info:
        main(["analyze", str(missing)])

    captured = capsys.readouterr()
    assert exc_info.value.code == 2
    assert captured.out == ""
    assert "error: invalid repository source:" in captured.err


@pytest.mark.parametrize(
    ("failure", "message"),
    [
        (WorkspaceError("controlled failure"), "repository acquisition failed"),
        (InventoryError("controlled failure"), "inventory failed"),
    ],
)
def test_cli_reports_analysis_stage_failure(
    failure: Exception,
    message: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repository = tmp_path / "repository"
    repository.mkdir()

    def fail_analysis(*_args: object, **_kwargs: object) -> RepositoryAnalysis:
        raise failure

    monkeypatch.setattr(cli_module, "analyze_repository", fail_analysis)

    with pytest.raises(SystemExit) as exc_info:
        main(["analyze", str(repository)])

    captured = capsys.readouterr()
    assert exc_info.value.code == 2
    assert captured.out == ""
    assert f"error: {message}: controlled failure" in captured.err
