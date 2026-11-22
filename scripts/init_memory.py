#!/usr/bin/env python3
"""Initialize a portable local-memory directory from the bundled templates."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = REPO_ROOT / "templates"


def initialize(destination: Path) -> None:
    """Create a memory tree without overwriting existing content."""
    destination = destination.expanduser().resolve()
    home = Path.home().resolve()

    if destination == home or destination == destination.anchor:
        raise ValueError("refusing to initialize memory at a home or filesystem root")

    if destination.exists():
        if not destination.is_dir():
            raise ValueError(f"destination is not a directory: {destination}")
        if any(destination.iterdir()):
            raise ValueError(
                f"destination is not empty: {destination}\n"
                "Choose a new or empty directory."
            )

    destination.mkdir(parents=True, exist_ok=True)
    (destination / "rollout_summaries").mkdir(exist_ok=True)
    notes = destination / "extensions" / "ad_hoc" / "notes"
    notes.mkdir(parents=True, exist_ok=True)

    copies = {
        TEMPLATES / "memory_summary.md": destination / "memory_summary.md",
        TEMPLATES / "MEMORY.md": destination / "MEMORY.md",
    }
    for source, target in copies.items():
        shutil.copyfile(source, target)

    print(f"Initialized local memory at {destination}")
    print("Next:")
    checker = REPO_ROOT / "scripts" / "check_memory.py"
    print(f'  "{sys.executable}" "{checker}" --root "{destination}"')


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Create a local memory tree from the bundled templates."
    )
    parser.add_argument(
        "--destination",
        required=True,
        type=Path,
        help="New or empty directory for the memory tree.",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        initialize(args.destination)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
