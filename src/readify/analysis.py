"""Application-level composition of Readify's deterministic repository pipeline."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import assert_never

from readify.classifier import classify_repository
from readify.inventory import InventoryLimits, inventory_directory
from readify.models import Inventory, RepositoryClassification
from readify.sources import (
    LocalRepositorySource,
    PublicGitRepositorySource,
    RepositorySource,
)
from readify.workspace import MaterializationLimits, materialize

type ProgressReporter = Callable[[str], None]


@dataclass(frozen=True, slots=True)
class RepositoryAnalysis:
    """Complete deterministic result for one validated repository source."""

    source: RepositorySource
    inventory: Inventory
    classification: RepositoryClassification

    def to_dict(self) -> dict[str, object]:
        """Convert the analysis to a stable JSON-serializable representation."""

        return {
            "source": _source_to_dict(self.source),
            "inventory": {
                "file_count": self.inventory.file_count,
                "total_size_bytes": self.inventory.total_size_bytes,
                "excluded_count": len(self.inventory.excluded),
            },
            "classification": self.classification.to_dict(),
        }


def analyze_repository(
    source: RepositorySource,
    *,
    materialization_limits: MaterializationLimits | None = None,
    inventory_limits: InventoryLimits | None = None,
    progress: ProgressReporter | None = None,
) -> RepositoryAnalysis:
    """Run the current deterministic pipeline for an already validated source."""

    with materialize(source, materialization_limits) as workspace:
        _report(progress, "Workspace acquired")
        inventory = inventory_directory(workspace.root, inventory_limits)
        _report(progress, "Inventory complete")
        classification = classify_repository(inventory)
        _report(progress, "Classification complete")

    return RepositoryAnalysis(
        source=source,
        inventory=inventory,
        classification=classification,
    )


def _source_to_dict(source: RepositorySource) -> dict[str, str]:
    if isinstance(source, LocalRepositorySource):
        return {"type": "local", "path": source.path.as_posix()}
    if isinstance(source, PublicGitRepositorySource):
        return {"type": "public-git", "url": source.url}
    assert_never(source)


def _report(progress: ProgressReporter | None, message: str) -> None:
    if progress is not None:
        progress(message)
