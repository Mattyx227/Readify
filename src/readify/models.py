"""Structured output models for repository inventory."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal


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
