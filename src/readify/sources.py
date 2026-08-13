"""Typed and validated repository inputs."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

GITHUB_HOST = "github.com"
GITHUB_PATH_COMPONENT_PATTERN = re.compile(r"[A-Za-z0-9_.-]+")


class RepositorySourceError(ValueError):
    """Raised when a repository source is not supported or is invalid."""


@dataclass(frozen=True, slots=True)
class LocalRepositorySource:
    """An existing local directory that can be inventoried without mutation."""

    path: Path

    def __post_init__(self) -> None:
        if not isinstance(self.path, Path):
            raise TypeError("path must be a pathlib.Path")
        try:
            resolved = self.path.expanduser().resolve(strict=True)
        except OSError as exc:
            raise RepositorySourceError(
                f"local repository path does not exist or is inaccessible: {self.path}"
            ) from exc
        if not resolved.is_dir():
            raise RepositorySourceError(f"local repository source is not a directory: {resolved}")
        object.__setattr__(self, "path", resolved)


@dataclass(frozen=True, slots=True)
class PublicGitRepositorySource:
    """A public, unauthenticated GitHub repository available over HTTPS."""

    url: str

    def __post_init__(self) -> None:
        if not isinstance(self.url, str):
            raise TypeError("url must be a string")
        object.__setattr__(self, "url", _normalize_public_git_url(self.url))


type RepositorySource = LocalRepositorySource | PublicGitRepositorySource


def parse_repository_source(source: Path | str) -> RepositorySource:
    """Parse a type-directed local path or public Git URL into a repository source."""

    if isinstance(source, Path):
        return LocalRepositorySource(source)
    if isinstance(source, str):
        return PublicGitRepositorySource(source)
    raise TypeError("repository source must be a pathlib.Path or URL string")


def _normalize_public_git_url(url: str) -> str:
    if not url or url != url.strip() or any(
        character.isspace() or ord(character) < 32 or ord(character) == 127
        for character in url
    ):
        raise RepositorySourceError("repository URL must not be empty or contain whitespace")
    if "\\" in url or "%" in url:
        raise RepositorySourceError("repository URL contains unsupported path encoding")

    parsed = urlsplit(url)
    try:
        port = parsed.port
    except ValueError as exc:
        raise RepositorySourceError("repository URL has an invalid port") from exc

    if parsed.scheme.casefold() != "https":
        raise RepositorySourceError("only HTTPS repository URLs are supported")
    if parsed.username is not None or parsed.password is not None:
        raise RepositorySourceError("repository URLs must not contain credentials")
    if parsed.hostname is None or parsed.hostname.casefold() != GITHUB_HOST:
        raise RepositorySourceError(f"only {GITHUB_HOST} repository URLs are supported")
    if port is not None:
        raise RepositorySourceError("repository URLs must not specify a port")
    if parsed.query or parsed.fragment:
        raise RepositorySourceError("repository URLs must not contain a query or fragment")

    path = parsed.path
    if not path.startswith("/") or path.endswith("/") or "//" in path:
        raise RepositorySourceError("repository URL path must be /owner/repository")
    components = path.removeprefix("/").split("/")
    if len(components) != 2:
        raise RepositorySourceError("repository URL path must be /owner/repository")

    owner, repository = components
    if repository.casefold().endswith(".git"):
        repository = repository[:-4]
    if not _valid_github_component(owner) or not _valid_github_component(repository):
        raise RepositorySourceError("repository URL has an invalid owner or repository name")

    return f"https://{GITHUB_HOST}/{owner}/{repository}.git"


def _valid_github_component(component: str) -> bool:
    return (
        component not in {".", ".."}
        and GITHUB_PATH_COMPONENT_PATTERN.fullmatch(component) is not None
    )
