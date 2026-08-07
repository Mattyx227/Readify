import json
from pathlib import Path

import pytest

from readme_agent.cli import main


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
