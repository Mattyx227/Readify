from pathlib import Path
from typing import cast

import pytest

from readme_agent.sources import (
    LocalRepositorySource,
    PublicGitRepositorySource,
    RepositorySourceError,
    parse_repository_source,
)


def test_local_repository_source_resolves_an_existing_directory(tmp_path: Path) -> None:
    source = LocalRepositorySource(tmp_path)

    assert source.path == tmp_path.resolve()


def test_local_repository_source_rejects_missing_path(tmp_path: Path) -> None:
    missing = tmp_path / "missing"

    with pytest.raises(RepositorySourceError, match="does not exist"):
        LocalRepositorySource(missing)


def test_local_repository_source_rejects_file(tmp_path: Path) -> None:
    file_path = tmp_path / "README.md"
    file_path.write_text("# Example", encoding="utf-8")

    with pytest.raises(RepositorySourceError, match="not a directory"):
        LocalRepositorySource(file_path)


def test_local_repository_source_requires_path_instance(tmp_path: Path) -> None:
    with pytest.raises(TypeError, match=r"pathlib\.Path"):
        LocalRepositorySource(cast(Path, str(tmp_path)))


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        (
            "https://github.com/Mattyx227/Readify",
            "https://github.com/Mattyx227/Readify.git",
        ),
        (
            "HTTPS://GITHUB.COM/pallets/itsdangerous.git",
            "https://github.com/pallets/itsdangerous.git",
        ),
        (
            "https://github.com/actions/.github",
            "https://github.com/actions/.github.git",
        ),
    ],
)
def test_public_git_repository_source_accepts_and_normalizes_supported_urls(
    url: str, expected: str
) -> None:
    source = PublicGitRepositorySource(url)

    assert source.url == expected


@pytest.mark.parametrize(
    ("url", "message"),
    [
        ("", "empty"),
        (" https://github.com/owner/repo", "whitespace"),
        ("https://github.com/owner/re po", "whitespace"),
        ("http://github.com/owner/repo", "only HTTPS"),
        ("ssh://github.com/owner/repo", "only HTTPS"),
        ("git@github.com:owner/repo.git", "only HTTPS"),
        ("https://user@github.com/owner/repo", "credentials"),
        ("https://gitlab.com/owner/repo", "only github.com"),
        ("https://github.com:443/owner/repo", "must not specify a port"),
        ("https://github.com:invalid/owner/repo", "invalid port"),
        ("https://github.com/owner/repo?tab=readme", "query or fragment"),
        ("https://github.com/owner/repo#readme", "query or fragment"),
        ("https://github.com/owner", "/owner/repository"),
        ("https://github.com/owner/repo/extra", "/owner/repository"),
        ("https://github.com/owner/repo/", "/owner/repository"),
        ("https://github.com/owner//repo", "/owner/repository"),
        ("https://github.com/owner/%2e%2e", "path encoding"),
        ("https://github.com/owner/repo\\extra", "path encoding"),
        ("https://github.com/owner/.git", "invalid owner or repository"),
        ("https://github.com/owner/repo!", "invalid owner or repository"),
    ],
)
def test_public_git_repository_source_rejects_unsupported_urls(
    url: str, message: str
) -> None:
    with pytest.raises(RepositorySourceError, match=message):
        PublicGitRepositorySource(url)


def test_public_git_repository_source_requires_string() -> None:
    with pytest.raises(TypeError, match="url must be a string"):
        PublicGitRepositorySource(cast(str, Path("repository")))


def test_parse_repository_source_dispatches_by_input_type(tmp_path: Path) -> None:
    local = parse_repository_source(tmp_path)
    remote = parse_repository_source("https://github.com/Mattyx227/Readify")

    assert isinstance(local, LocalRepositorySource)
    assert isinstance(remote, PublicGitRepositorySource)


def test_parse_repository_source_rejects_other_input_types() -> None:
    with pytest.raises(TypeError, match=r"pathlib\.Path or URL string"):
        parse_repository_source(cast(Path | str, 42))
