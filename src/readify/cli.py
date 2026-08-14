"""Command-line interface for Readify."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from readify.analysis import analyze_repository
from readify.inventory import InventoryError, InventoryLimits, inventory_directory
from readify.sources import RepositorySource, RepositorySourceError, parse_repository_source
from readify.workspace import WorkspaceError


def build_parser() -> argparse.ArgumentParser:
    """Create the command-line argument parser."""

    parser = argparse.ArgumentParser(prog="readify")
    subparsers = parser.add_subparsers(dest="command", required=True)

    inventory_parser = subparsers.add_parser(
        "inventory", help="inspect a local directory and emit JSON"
    )
    inventory_parser.add_argument("path", type=Path, help="local directory to inspect")
    inventory_parser.add_argument("--output", type=Path, help="write JSON to this file")
    inventory_parser.add_argument("--max-files", type=int, default=10_000)
    inventory_parser.add_argument("--max-file-size", type=int, default=1_048_576)
    inventory_parser.add_argument("--max-total-size", type=int, default=100 * 1_048_576)

    analyze_parser = subparsers.add_parser(
        "analyze", help="analyze a local or public GitHub repository"
    )
    analyze_parser.add_argument("source", help="local directory or public GitHub HTTPS URL")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return a process exit code."""

    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "analyze":
        return _run_analyze(parser, args.source)

    try:
        limits = InventoryLimits(
            max_files=args.max_files,
            max_file_size=args.max_file_size,
            max_total_size=args.max_total_size,
        )
        inventory = inventory_directory(args.path, limits)
        rendered = json.dumps(inventory.to_dict(), indent=2) + "\n"
        if args.output:
            args.output.write_text(rendered, encoding="utf-8")
        else:
            sys.stdout.write(rendered)
    except (InventoryError, OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")
    return 0


def _run_analyze(parser: argparse.ArgumentParser, raw_source: str) -> int:
    try:
        source = _parse_source_argument(raw_source)
    except RepositorySourceError as exc:
        parser.exit(2, f"error: invalid repository source: {exc}\n")

    sys.stderr.write("Readify\n\n")
    _write_progress("Source validated")
    try:
        result = analyze_repository(source, progress=_write_progress)
    except WorkspaceError as exc:
        parser.exit(2, f"error: repository acquisition failed: {exc}\n")
    except InventoryError as exc:
        parser.exit(2, f"error: inventory failed: {exc}\n")

    sys.stdout.write(json.dumps(result.to_dict(), indent=2) + "\n")
    return 0


def _parse_source_argument(raw_source: str) -> RepositorySource:
    source: Path | str
    if "://" in raw_source or raw_source.casefold().startswith("git@"):
        source = raw_source
    else:
        source = Path(raw_source)
    return parse_repository_source(source)


def _write_progress(message: str) -> None:
    sys.stderr.write(f"[ok] {message}\n")


if __name__ == "__main__":
    raise SystemExit(main())
