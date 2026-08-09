import re
import tomllib
from pathlib import Path
from typing import TypedDict, cast

MANIFEST_PATH = Path(__file__).parents[2] / "benchmarks" / "repositories.toml"
FULL_COMMIT = re.compile(r"[0-9a-f]{40}")
KNOWN_PROFILES = {"routine", "milestone"}


class BenchmarkRepository(TypedDict):
    id: str
    clone_url: str
    commit: str
    profiles: list[str]
    size_tier: str
    languages: list[str]
    inventory_expectation: str
    tree_blob_count: int
    tree_blob_bytes: int


def _repositories() -> list[BenchmarkRepository]:
    manifest = tomllib.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest["schema_version"] == 1
    assert manifest["default_profile"] == "routine"
    raw_repositories = manifest["repositories"]
    assert isinstance(raw_repositories, list)
    repositories: list[BenchmarkRepository] = []
    for raw_repository in raw_repositories:
        assert isinstance(raw_repository, dict)
        repositories.append(cast(BenchmarkRepository, raw_repository))
    return repositories


def test_benchmark_manifest_has_valid_unique_pinned_sources() -> None:
    repositories = _repositories()
    ids: set[str] = set()
    urls: set[str] = set()

    for repository in repositories:
        repository_id = repository["id"]
        clone_url = repository["clone_url"]
        commit = repository["commit"]
        profiles = repository["profiles"]

        assert isinstance(repository_id, str)
        assert repository_id not in ids
        assert clone_url not in urls
        assert isinstance(clone_url, str)
        assert clone_url.startswith("https://github.com/")
        assert clone_url.endswith(".git")
        assert isinstance(commit, str)
        assert FULL_COMMIT.fullmatch(commit)
        assert isinstance(profiles, list)
        assert profiles
        assert set(profiles) <= KNOWN_PROFILES

        ids.add(repository_id)
        urls.add(clone_url)


def test_routine_corpus_is_diverse_and_within_normal_inventory_bounds() -> None:
    routine = [repository for repository in _repositories() if "routine" in repository["profiles"]]
    languages = {
        language
        for repository in routine
        for language in repository["languages"]
        if isinstance(language, str)
    }
    size_tiers = {repository["size_tier"] for repository in routine}

    assert len(routine) >= 6
    assert {"Python", "Go", "JavaScript", "Java", "Rust", "C"} <= languages
    assert {"tiny", "small", "medium", "large"} <= size_tiers
    assert all(repository["tree_blob_count"] < 10_000 for repository in routine)
    assert all(repository["tree_blob_bytes"] < 100 * 1_048_576 for repository in routine)
    assert all(repository["inventory_expectation"] != "file_count_limit" for repository in routine)


def test_milestone_corpus_contains_an_explicit_resource_limit_case() -> None:
    stress_cases = [
        repository
        for repository in _repositories()
        if repository["profiles"] == ["milestone"]
    ]

    assert len(stress_cases) == 1
    assert stress_cases[0]["id"] == "typescript"
    assert stress_cases[0]["tree_blob_count"] > 10_000
    assert stress_cases[0]["inventory_expectation"] == "file_count_limit"
