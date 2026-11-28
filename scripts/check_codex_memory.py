#!/usr/bin/env python3
"""Inspect Codex built-in memory configuration and local storage."""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

try:
    from .toml_compat import loads as load_toml
except ImportError:
    from toml_compat import loads as load_toml


def database_summary(path: Path) -> dict:
    if not path.exists():
        return {"path": str(path), "exists": False}
    connection = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    try:
        result: dict[str, object] = {
            "path": str(path),
            "exists": True,
            "integrity": connection.execute("pragma integrity_check").fetchone()[0],
        }
        tables = {
            row["name"]
            for row in connection.execute(
                "select name from sqlite_master where type = 'table'"
            )
        }
        if "jobs" in tables:
            result["jobs"] = [
                dict(row)
                for row in connection.execute(
                    """
                    select kind, status, count(*) as count
                    from jobs
                    group by kind, status
                    order by kind, status
                    """
                )
            ]
        if "stage1_outputs" in tables:
            result["stage1_outputs"] = connection.execute(
                "select count(*) from stage1_outputs"
            ).fetchone()[0]
        return result
    finally:
        connection.close()


def inspect(config_path: Path) -> tuple[dict, bool]:
    config = load_toml(config_path.read_text(encoding="utf-8"))
    memories = config.get("memories", {})
    features = config.get("features", {})
    root = config_path.parent / "memories"
    required = [root / "memory_summary.md", root / "MEMORY.md"]
    provider = str(config.get("model_provider", "openai"))
    ok = True
    warnings: list[str] = []

    checks = {
        "feature_enabled": features.get("memories") is True,
        "generate_memories": memories.get("generate_memories") is True,
        "use_memories": memories.get("use_memories") is True,
        "dedicated_tools": memories.get("dedicated_tools") is True,
        "memory_summary_exists": required[0].is_file(),
        "memory_index_exists": required[1].is_file(),
    }
    if not all(checks.values()):
        ok = False

    if provider != "openai":
        if not memories.get("extract_model"):
            warnings.append("non-OpenAI provider has no explicit extract_model")
            ok = False
        if not memories.get("consolidation_model"):
            warnings.append("non-OpenAI provider has no explicit consolidation_model")
            ok = False

    db = database_summary(config_path.parent / "memories_1.sqlite")
    if db.get("exists") and db.get("integrity") != "ok":
        ok = False

    result = {
        "config": str(config_path),
        "provider": provider,
        "model": config.get("model"),
        "memory_root": str(root),
        "checks": checks,
        "warnings": warnings,
        "database": db,
    }
    return result, ok


def main() -> int:
    parser = argparse.ArgumentParser(description="Check Codex built-in memory wiring.")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path.home() / ".codex" / "config.toml",
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        result, ok = inspect(args.config.expanduser().resolve())
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps({**result, "ok": ok}, ensure_ascii=False, indent=2))
    else:
        print(f"Codex memory: {'OK' if ok else 'NOT READY'}")
        print(f"Provider: {result['provider']}")
        print(f"Model: {result['model']}")
        print(f"Memory root: {result['memory_root']}")
        for name, passed in result["checks"].items():
            print(f"  {'PASS' if passed else 'FAIL'} {name}")
        for warning in result["warnings"]:
            print(f"  WARN {warning}")
        database = result["database"]
        if database.get("exists"):
            print(f"  PASS sqlite_integrity={database.get('integrity')}")
            if "stage1_outputs" in database:
                print(f"  INFO stage1_outputs={database['stage1_outputs']}")
            for job in database.get("jobs", []):
                print(
                    f"  INFO job {job['kind']} status={job['status']} count={job['count']}"
                )
        else:
            print("  WARN memories database does not exist yet")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
