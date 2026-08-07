from pathlib import Path

import pytest

from readme_agent.inventory import (
    InventoryError,
    InventoryLimitError,
    InventoryLimits,
    inventory_directory,
)


def test_inventory_is_sorted_and_records_file_metadata(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "z.txt").write_text("hello", encoding="utf-8")
    (tmp_path / "src" / "app.PY").write_text("print('hi')", encoding="utf-8")
    (tmp_path / "image.bin").write_bytes(b"prefix\x00suffix")

    result = inventory_directory(tmp_path)

    assert [item.path for item in result.files] == ["image.bin", "src/app.PY", "z.txt"]
    assert result.file_count == 3
    assert result.total_size_bytes == sum(item.size_bytes for item in result.files)
    assert result.files[0].kind == "binary"
    assert result.files[1].extension == ".py"


def test_inventory_excludes_sensitive_files_directories_and_large_files(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text("TOKEN=secret", encoding="utf-8")
    (tmp_path / ".env.local").write_text("TOKEN=secret", encoding="utf-8")
    (tmp_path / ".env.example").write_text("A=", encoding="utf-8")
    (tmp_path / "private.pem").write_text("secret", encoding="utf-8")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "package.js").write_text("ignored", encoding="utf-8")
    (tmp_path / "sample.egg-info").mkdir()
    (tmp_path / "sample.egg-info" / "PKG-INFO").write_text("ignored", encoding="utf-8")
    (tmp_path / "large.txt").write_text("12345", encoding="utf-8")

    result = inventory_directory(tmp_path, InventoryLimits(max_file_size=4))

    assert [item.path for item in result.files] == [".env.example"]
    assert {(item.path, item.reason) for item in result.excluded} == {
        (".env", "sensitive file"),
        (".env.local", "sensitive file"),
        ("large.txt", "file size limit"),
        ("node_modules", "excluded directory"),
        ("private.pem", "sensitive file"),
        ("sample.egg-info", "excluded directory"),
    }


def test_inventory_does_not_follow_symlinks(tmp_path: Path) -> None:
    source = tmp_path / "source"
    source.mkdir()
    (source / "data.txt").write_text("data", encoding="utf-8")
    link = tmp_path / "linked"
    try:
        link.symlink_to(source, target_is_directory=True)
    except OSError:
        pytest.skip("creating symlinks is not permitted on this system")

    result = inventory_directory(tmp_path)

    assert [item.path for item in result.files] == ["source/data.txt"]
    assert ("linked", "symbolic link") in {
        (item.path, item.reason) for item in result.excluded
    }


def test_inventory_raises_when_file_count_limit_is_exceeded(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_text("a", encoding="utf-8")
    (tmp_path / "b.txt").write_text("b", encoding="utf-8")

    with pytest.raises(InventoryLimitError, match="file count"):
        inventory_directory(tmp_path, InventoryLimits(max_files=1))


def test_inventory_raises_when_total_size_limit_is_exceeded(tmp_path: Path) -> None:
    (tmp_path / "data.txt").write_text("content", encoding="utf-8")

    with pytest.raises(InventoryLimitError, match="included file size"):
        inventory_directory(tmp_path, InventoryLimits(max_total_size=1))


def test_inventory_limits_must_be_positive() -> None:
    with pytest.raises(ValueError, match="max_total_size must be greater than zero"):
        InventoryLimits(max_total_size=0)


def test_inventory_rejects_a_file_as_root(tmp_path: Path) -> None:
    file_path = tmp_path / "file.txt"
    file_path.write_text("content", encoding="utf-8")

    with pytest.raises(InventoryError, match="not a directory"):
        inventory_directory(file_path)
