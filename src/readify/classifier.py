"""Deterministic repository classification from normalized inventory facts."""

from __future__ import annotations

from collections import defaultdict
from pathlib import PurePosixPath

from readify.models import (
    Inventory,
    LanguageClassification,
    LanguageName,
    RepositoryClassification,
    RepositorySignal,
    RepositorySignalCategory,
    RepositorySignalName,
)

LANGUAGE_BY_EXTENSION: dict[str, LanguageName] = {
    ".bash": "Shell",
    ".c": "C",
    ".c++": "C++",
    ".cc": "C++",
    ".cjs": "JavaScript",
    ".cpp": "C++",
    ".cs": "C#",
    ".cts": "TypeScript",
    ".cxx": "C++",
    ".go": "Go",
    ".java": "Java",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".kt": "Kotlin",
    ".mjs": "JavaScript",
    ".mts": "TypeScript",
    ".php": "PHP",
    ".py": "Python",
    ".pyi": "Python",
    ".rb": "Ruby",
    ".rs": "Rust",
    ".sc": "Scala",
    ".scala": "Scala",
    ".sh": "Shell",
    ".swift": "Swift",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".zsh": "Shell",
}

type SignalDefinition = tuple[RepositorySignalName, RepositorySignalCategory]

SIGNAL_BY_FILENAME: dict[str, SignalDefinition] = {
    "build.gradle": ("Gradle", "build-system"),
    "build.gradle.kts": ("Gradle", "build-system"),
    "build.sbt": ("sbt", "build-system"),
    "cargo.lock": ("Cargo", "build-system"),
    "cargo.toml": ("Cargo", "build-system"),
    "go.mod": ("Go modules", "project-configuration"),
    "go.sum": ("Go modules", "project-configuration"),
    "package-lock.json": ("npm", "package-manager"),
    "package.json": ("Node.js", "ecosystem"),
    "pipfile": ("Pipenv", "package-manager"),
    "pnpm-lock.yaml": ("pnpm", "package-manager"),
    "poetry.lock": ("Poetry", "package-manager"),
    "pom.xml": ("Maven", "build-system"),
    "pyproject.toml": ("Python project", "project-configuration"),
    "yarn.lock": ("Yarn", "package-manager"),
}


def classify_repository(inventory: Inventory) -> RepositoryClassification:
    """Classify *inventory* without accessing its repository root or file contents."""

    language_counts: dict[LanguageName, int] = defaultdict(int)
    language_sizes: dict[LanguageName, int] = defaultdict(int)
    language_extensions: dict[LanguageName, set[str]] = defaultdict(set)
    signal_evidence: dict[SignalDefinition, list[str]] = defaultdict(list)

    for file in inventory.files:
        if file.kind != "text":
            continue

        language = LANGUAGE_BY_EXTENSION.get(file.extension.casefold())
        if language is not None:
            language_counts[language] += 1
            language_sizes[language] += file.size_bytes
            language_extensions[language].add(file.extension.casefold())

        filename = PurePosixPath(file.path).name.casefold()
        signal = SIGNAL_BY_FILENAME.get(filename)
        if signal is not None:
            signal_evidence[signal].append(file.path)

    languages = tuple(
        sorted(
            (
                LanguageClassification(
                    language=language,
                    file_count=language_counts[language],
                    total_size_bytes=language_sizes[language],
                    extensions=tuple(sorted(language_extensions[language])),
                )
                for language in language_counts
            ),
            key=lambda result: (-result.total_size_bytes, result.language),
        )
    )
    signals = tuple(
        RepositorySignal(
            name=name,
            category=category,
            evidence_paths=tuple(sorted(paths, key=str.casefold)),
        )
        for (name, category), paths in sorted(
            signal_evidence.items(), key=lambda item: item[0][0].casefold()
        )
    )
    return RepositoryClassification(languages=languages, signals=signals)
