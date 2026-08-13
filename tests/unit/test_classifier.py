from typing import Literal

from readify.classifier import classify_repository
from readify.models import FileRecord, Inventory


def _file(
    path: str,
    size_bytes: int,
    extension: str,
    *,
    kind: Literal["text", "binary", "unreadable"] = "text",
) -> FileRecord:
    return FileRecord(
        path=path,
        size_bytes=size_bytes,
        extension=extension,
        kind=kind,
    )


def _inventory(*files: FileRecord) -> Inventory:
    return Inventory(
        root="C:/normalized/repository",
        file_count=len(files),
        total_size_bytes=sum(file.size_bytes for file in files),
        files=files,
        excluded=(),
    )


def test_classifies_python_language_and_project_signals() -> None:
    result = classify_repository(
        _inventory(
            _file("src/app.py", 20, ".py"),
            _file("src/app.pyi", 5, ".pyi"),
            _file("pyproject.toml", 10, ".toml"),
            _file("requirements.txt", 4, ".txt"),
        )
    )

    assert result.languages[0].language == "Python"
    assert result.languages[0].file_count == 2
    assert result.languages[0].total_size_bytes == 25
    assert result.languages[0].extensions == (".py", ".pyi")
    assert [(item.name, item.category) for item in result.signals] == [
        ("Python project", "project-configuration"),
    ]


def test_requirements_file_does_not_imply_pip() -> None:
    result = classify_repository(
        _inventory(_file("requirements.txt", 4, ".txt"))
    )

    assert result.signals == ()


def test_classifies_java_and_maven() -> None:
    result = classify_repository(
        _inventory(
            _file("src/main/java/App.java", 31, ".java"),
            _file("pom.xml", 12, ".xml"),
        )
    )

    assert [item.language for item in result.languages] == ["Java"]
    assert result.signals[0].name == "Maven"
    assert result.signals[0].evidence_paths == ("pom.xml",)


def test_classifies_scala_and_sbt() -> None:
    result = classify_repository(
        _inventory(
            _file("src/main/scala/Main.scala", 40, ".scala"),
            _file("project/Dependencies.scala", 10, ".scala"),
            _file("build.sbt", 7, ".sbt"),
        )
    )

    assert result.languages[0].language == "Scala"
    assert result.languages[0].file_count == 2
    assert [(item.name, item.evidence_paths) for item in result.signals] == [
        ("sbt", ("build.sbt",))
    ]


def test_node_manifest_does_not_imply_npm_for_typescript_and_javascript() -> None:
    result = classify_repository(
        _inventory(
            _file("src/index.ts", 30, ".ts"),
            _file("src/helper.js", 10, ".js"),
            _file("package.json", 8, ".json"),
            _file("yarn.lock", 6, ".lock"),
        )
    )

    assert [item.language for item in result.languages] == ["TypeScript", "JavaScript"]
    assert [item.name for item in result.signals] == ["Node.js", "Yarn"]


def test_classifies_node_package_manager_lockfiles() -> None:
    result = classify_repository(
        _inventory(
            _file("package.json", 8, ".json"),
            _file("package-lock.json", 7, ".json"),
            _file("pnpm-lock.yaml", 6, ".yaml"),
            _file("yarn.lock", 5, ".lock"),
        )
    )

    assert [(item.name, item.category) for item in result.signals] == [
        ("Node.js", "ecosystem"),
        ("npm", "package-manager"),
        ("pnpm", "package-manager"),
        ("Yarn", "package-manager"),
    ]


def test_classifies_go_source_and_module_files() -> None:
    result = classify_repository(
        _inventory(
            _file("cmd/server/main.go", 30, ".go"),
            _file("internal/server.go", 20, ".go"),
            _file("go.mod", 10, ".mod"),
            _file("go.sum", 5, ".sum"),
        )
    )

    assert [item.language for item in result.languages] == ["Go"]
    assert result.languages[0].file_count == 2
    assert [(item.name, item.category, item.evidence_paths) for item in result.signals] == [
        (
            "Go modules",
            "project-configuration",
            ("go.mod", "go.sum"),
        )
    ]


def test_classifies_rust_source_and_cargo_files() -> None:
    result = classify_repository(
        _inventory(
            _file("src/main.rs", 30, ".rs"),
            _file("Cargo.toml", 10, ".toml"),
            _file("Cargo.lock", 5, ".lock"),
        )
    )

    assert [item.language for item in result.languages] == ["Rust"]
    assert [(item.name, item.category, item.evidence_paths) for item in result.signals] == [
        ("Cargo", "build-system", ("Cargo.lock", "Cargo.toml"))
    ]


def test_preserves_polyglot_languages_ordered_by_bytes_then_name() -> None:
    result = classify_repository(
        _inventory(
            _file("main.go", 30, ".go"),
            _file("native.c", 20, ".c"),
            _file("tools/script.rb", 20, ".rb"),
        )
    )

    assert [item.language for item in result.languages] == ["Go", "C", "Ruby"]


def test_preserves_multiple_signals_and_groups_repeated_evidence() -> None:
    result = classify_repository(
        _inventory(
            _file("services/web/package.json", 4, ".json"),
            _file("pom.xml", 3, ".xml"),
            _file("services/api/pom.xml", 2, ".xml"),
            _file("Cargo.toml", 1, ".toml"),
        )
    )

    assert [item.name for item in result.signals] == ["Cargo", "Maven", "Node.js"]
    assert result.signals[1].evidence_paths == (
        "pom.xml",
        "services/api/pom.xml",
    )


def test_unknown_and_configuration_extensions_are_not_languages() -> None:
    result = classify_repository(
        _inventory(
            _file("unknown.xyzzy", 10, ".xyzzy"),
            _file("settings.yaml", 9, ".yaml"),
            _file("data.json", 8, ".json"),
            _file("config.toml", 7, ".toml"),
            _file("README.md", 6, ".md"),
            _file("document.xml", 5, ".xml"),
        )
    )

    assert result.languages == ()
    assert result.signals == ()


def test_binary_and_unreadable_files_do_not_produce_classifications() -> None:
    result = classify_repository(
        _inventory(
            _file("fake.py", 10, ".py", kind="binary"),
            _file("package.json", 8, ".json", kind="unreadable"),
        )
    )

    assert result.languages == ()
    assert result.signals == ()


def test_empty_inventory_produces_empty_classification() -> None:
    result = classify_repository(_inventory())

    assert result.languages == ()
    assert result.signals == ()
    assert result.to_dict() == {"languages": (), "signals": ()}


def test_output_is_deterministic_for_differently_ordered_inventory() -> None:
    files = (
        _file("z/main.py", 10, ".py"),
        _file("a/App.java", 10, ".java"),
        _file("z/pom.xml", 5, ".xml"),
        _file("a/pom.xml", 5, ".xml"),
    )

    first = classify_repository(_inventory(*files))
    second = classify_repository(_inventory(*reversed(files)))

    assert first == second
    assert [item.language for item in first.languages] == ["Java", "Python"]
    assert first.signals[0].evidence_paths == ("a/pom.xml", "z/pom.xml")
