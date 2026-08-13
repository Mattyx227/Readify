"""Structured output models for deterministic repository analysis."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal

type LanguageName = Literal[
    "C",
    "C#",
    "C++",
    "Go",
    "Java",
    "JavaScript",
    "Kotlin",
    "PHP",
    "Python",
    "Ruby",
    "Rust",
    "Scala",
    "Shell",
    "Swift",
    "TypeScript",
]
type BuildSystemName = Literal[
    "Cargo",
    "Go modules",
    "Gradle",
    "Maven",
    "Node.js",
    "Pipenv",
    "Poetry",
    "Python project",
    "Yarn",
    "npm",
    "pip",
    "pnpm",
    "sbt",
]
type BuildSystemCategory = Literal[
    "build-system",
    "ecosystem",
    "package-manager",
    "project-configuration",
]


@dataclass(frozen=True, slots=True)
class FileRecord:
    """Metadata collected for one safe, regular file."""

    path: str
    size_bytes: int
    extension: str
    kind: Literal["text", "binary", "unreadable"]


@dataclass(frozen=True, slots=True)
class ExcludedRecord:
    """A path intentionally omitted from the inventory."""

    path: str
    reason: str


@dataclass(frozen=True, slots=True)
class Inventory:
    """Portable representation of an inventory run."""

    root: str
    file_count: int
    total_size_bytes: int
    files: tuple[FileRecord, ...]
    excluded: tuple[ExcludedRecord, ...]

    def to_dict(self) -> dict[str, object]:
        """Convert the inventory to JSON-serializable built-in types."""

        return asdict(self)


@dataclass(frozen=True, slots=True)
class LanguageClassification:
    """Aggregated inventory evidence for one implementation language."""

    language: LanguageName
    file_count: int
    total_size_bytes: int
    extensions: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class BuildSystemClassification:
    """Filename-backed evidence for an ecosystem, package manager, or build system."""

    name: BuildSystemName
    category: BuildSystemCategory
    evidence_paths: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class RepositoryClassification:
    """Deterministic classification derived only from normalized inventory facts."""

    languages: tuple[LanguageClassification, ...]
    build_systems: tuple[BuildSystemClassification, ...]

    def to_dict(self) -> dict[str, object]:
        """Convert the classification to JSON-serializable built-in types."""

        return asdict(self)
