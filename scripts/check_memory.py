#!/usr/bin/env python3
"""Validate the structure and links of a local-memory directory."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path


DEFAULT_MAX_SUMMARY_BYTES = 16 * 1024
SUMMARY_REF_RE = re.compile(r"rollout_summaries/([^\s)|,\]]+\.md)")
REQUIRED_FILES = ("memory_summary.md", "MEMORY.md")
REQUIRED_DIRS = ("rollout_summaries", "extensions/ad_hoc/notes")


@dataclass
class AuditResult:
    root: str
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    stats: dict[str, int] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors

    def as_dict(self) -> dict[str, object]:
        return {
            "root": self.root,
            "ok": self.ok,
            "errors": self.errors,
            "warnings": self.warnings,
            "stats": self.stats,
        }


def _read_utf8(path: Path, result: AuditResult) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        result.errors.append(f"{path.name}: not valid UTF-8 ({exc})")
    except OSError as exc:
        result.errors.append(f"{path.name}: cannot read ({exc})")
    return None


def audit_memory(root: Path, max_summary_bytes: int = DEFAULT_MAX_SUMMARY_BYTES) -> AuditResult:
    root = root.expanduser().resolve()
    result = AuditResult(root=str(root))

    if not root.is_dir():
        result.errors.append(f"memory root does not exist or is not a directory: {root}")
        return result

    for filename in REQUIRED_FILES:
        path = root / filename
        if not path.is_file():
            result.errors.append(f"missing required file: {filename}")

    for dirname in REQUIRED_DIRS:
        path = root / dirname
        if not path.is_dir():
            result.errors.append(f"missing required directory: {dirname}")

    summary_path = root / "memory_summary.md"
    if summary_path.is_file():
        result.stats["summary_bytes"] = summary_path.stat().st_size
        if result.stats["summary_bytes"] > max_summary_bytes:
            result.errors.append(
                "memory_summary.md exceeds the configured limit "
                f"({result.stats['summary_bytes']} > {max_summary_bytes} bytes)"
            )
        summary = _read_utf8(summary_path, result)
        if summary is not None and not summary.lstrip().startswith("v"):
            result.warnings.append("memory_summary.md does not begin with a version marker")

    index_path = root / "MEMORY.md"
    references: set[str] = set()
    if index_path.is_file():
        index = _read_utf8(index_path, result)
        if index is not None:
            references = set(SUMMARY_REF_RE.findall(index))
            result.stats["indexed_summaries"] = len(references)
            for reference in sorted(references):
                if not (root / "rollout_summaries" / reference).is_file():
                    result.errors.append(
                        f"MEMORY.md references a missing summary: {reference}"
                    )

    summaries_dir = root / "rollout_summaries"
    if summaries_dir.is_dir():
        actual = {path.name for path in summaries_dir.glob("*.md") if path.is_file()}
        result.stats["summary_files"] = len(actual)
        for filename in sorted(actual - references):
            result.warnings.append(f"summary is not referenced by MEMORY.md: {filename}")

    notes_dir = root / "extensions" / "ad_hoc" / "notes"
    if notes_dir.is_dir():
        result.stats["correction_notes"] = sum(
            1 for path in notes_dir.glob("*.md") if path.is_file()
        )

    return result


def _print_text(result: AuditResult) -> None:
    status = "OK" if result.ok else "FAILED"
    print(f"Memory audit: {status}")
    print(f"Root: {result.root}")
    for key in sorted(result.stats):
        print(f"  {key}: {result.stats[key]}")
    for warning in result.warnings:
        print(f"warning: {warning}")
    for error in result.errors:
        print(f"error: {error}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path, help="Memory root directory.")
    parser.add_argument(
        "--max-summary-bytes",
        type=int,
        default=DEFAULT_MAX_SUMMARY_BYTES,
        help=f"Maximum summary size in bytes (default: {DEFAULT_MAX_SUMMARY_BYTES}).",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings as failures.",
    )
    parser.add_argument("--json", action="store_true", help="Print JSON output.")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    result = audit_memory(args.root, max_summary_bytes=args.max_summary_bytes)
    if args.json:
        print(json.dumps(result.as_dict(), indent=2, ensure_ascii=False))
    else:
        _print_text(result)
    if not result.ok:
        return 1
    if args.strict and result.warnings:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
