"""Command-line interface for AI README Agent."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from readme_agent.inventory import InventoryError, InventoryLimits, inventory_directory


def build_parser() -> argparse.ArgumentParser:
    """Create the command-line argument parser."""

    parser = argparse.ArgumentParser(prog="readme-agent")
    subparsers = parser.add_subparsers(dest="command", required=True)

    inventory_parser = subparsers.add_parser(
        "inventory", help="inspect a local directory and emit JSON"
    )
    inventory_parser.add_argument("path", type=Path, help="local directory to inspect")
    inventory_parser.add_argument("--output", type=Path, help="write JSON to this file")
    inventory_parser.add_argument("--max-files", type=int, default=10_000)
    inventory_parser.add_argument("--max-file-size", type=int, default=1_048_576)
    inventory_parser.add_argument("--max-total-size", type=int, default=100 * 1_048_576)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return a process exit code."""

    parser = build_parser()
    args = parser.parse_args(argv)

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


if __name__ == "__main__":
    raise SystemExit(main())
