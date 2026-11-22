#!/usr/bin/env python3
"""Scan text files for common credentials and personal absolute paths."""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path


SKIP_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    "node_modules",
}

PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("github-token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")),
    ("openai-style-key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b")),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    (
        "private-key",
        re.compile(
            r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----"
        ),
    ),
    (
        "windows-user-path",
        re.compile(r"(?i)\b[A-Z]:\\Users\\(?!<user>|USERNAME|USER)[^\\\s\"']+"),
    ),
    (
        "unix-home-path",
        re.compile(r"(?<![\w.-])/(?:home|Users)/(?!<user>|USERNAME|USER)[^/\s\"']+"),
    ),
)


@dataclass(frozen=True)
class Finding:
    path: Path
    line: int
    kind: str


def _is_probably_text(data: bytes) -> bool:
    if b"\x00" in data:
        return False
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return True


def scan_file(path: Path) -> list[Finding]:
    data = path.read_bytes()
    if not _is_probably_text(data):
        return []

    findings: list[Finding] = []
    for line_number, line in enumerate(data.decode("utf-8").splitlines(), start=1):
        for kind, pattern in PATTERNS:
            if pattern.search(line):
                findings.append(Finding(path=path, line=line_number, kind=kind))
    return findings


def scan(root: Path) -> tuple[list[Finding], int]:
    root = root.expanduser().resolve()
    if root.is_file():
        return scan_file(root), 1

    findings: list[Finding] = []
    scanned = 0
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        try:
            findings.extend(scan_file(path))
            scanned += 1
        except OSError as exc:
            print(f"warning: cannot read {path}: {exc}", file=sys.stderr)
    return findings, scanned


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        type=Path,
        help="File or directory to scan (default: current directory).",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Only print findings, not the summary.",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    findings, scanned = scan(args.path)
    for finding in findings:
        try:
            display = finding.path.resolve().relative_to(Path.cwd().resolve())
        except ValueError:
            display = finding.path
        print(f"{display}:{finding.line}: {finding.kind}")
    if not args.quiet:
        print(f"Redaction audit: {'FAILED' if findings else 'OK'}")
        print(f"  files_scanned: {scanned}")
        print(f"  findings: {len(findings)}")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
