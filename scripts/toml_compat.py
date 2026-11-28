"""Small TOML reader compatible with the subset used by Codex config.

Python 3.11+ uses the standard-library parser. Python 3.10 falls back to a
scalar-only parser sufficient for reading model/provider and memories settings.
"""

from __future__ import annotations

import json
import re

try:
    import tomllib as _tomllib
except ModuleNotFoundError:  # Python 3.10
    _tomllib = None


SECTION_RE = re.compile(r"^\s*\[([^\]]+)\]\s*$")
KEY_RE = re.compile(r"^\s*([A-Za-z0-9_.-]+)\s*=\s*(.*?)\s*$")


def _strip_comment(value: str) -> str:
    quote = None
    escaped = False
    for index, char in enumerate(value):
        if escaped:
            escaped = False
            continue
        if char == "\\" and quote == '"':
            escaped = True
            continue
        if char in ("'", '"'):
            if quote is None:
                quote = char
            elif quote == char:
                quote = None
            continue
        if char == "#" and quote is None:
            return value[:index].rstrip()
    return value.rstrip()


def _parse_scalar(value: str):
    value = _strip_comment(value)
    if not value:
        return ""
    if value.startswith('"') and value.endswith('"'):
        return json.loads(value)
    if value.startswith("'") and value.endswith("'"):
        return value[1:-1]
    if value == "true":
        return True
    if value == "false":
        return False
    if re.fullmatch(r"[+-]?\d+", value):
        return int(value)
    if re.fullmatch(r"[+-]?(?:\d+\.\d*|\d*\.\d+)", value):
        return float(value)
    return value


def _loads_fallback(text: str) -> dict:
    result: dict = {}
    current = result
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        section = SECTION_RE.match(line)
        if section:
            current = result
            for part in section.group(1).split("."):
                key = part.strip().strip("'\"")
                value = current.get(key)
                if not isinstance(value, dict):
                    value = {}
                    current[key] = value
                current = value
            continue
        match = KEY_RE.match(line)
        if match:
            current[match.group(1)] = _parse_scalar(match.group(2))
    return result


def loads(text: str) -> dict:
    if _tomllib is not None:
        return _tomllib.loads(text)
    return _loads_fallback(text)
