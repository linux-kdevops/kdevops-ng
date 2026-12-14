#!/usr/bin/env python3
# SPDX-License-Identifier: copyleft-next-0.3.1
"""Validate syntax of .awk, .json, .jsonc, and .toml files."""

import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

LINE_COMMENT_RE = re.compile(r"(?m)^\s*//.*$")


def check_awk(path: Path) -> str | None:
    """Validate an awk program with gawk."""
    res = subprocess.run(
        ["gawk", "--pretty-print=/dev/null", "-f", str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        return res.stderr.strip() or f"gawk exited {res.returncode}"
    return None


def check_json(path: Path) -> str | None:
    """Validate a JSON or JSONC file."""
    try:
        text = path.read_text(encoding="utf-8")
        json.loads(LINE_COMMENT_RE.sub("", text))
    except (OSError, json.JSONDecodeError) as exc:
        return str(exc)
    return None


def check_toml(path: Path) -> str | None:
    """Validate a TOML file."""
    try:
        tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        return str(exc)
    return None


CHECKERS = {
    ".awk": check_awk,
    ".json": check_json,
    ".jsonc": check_json,
    ".toml": check_toml,
}


def main(argv: list[str]) -> int:
    """Validate every file passed on the command line."""
    status = 0
    for raw in argv:
        path = Path(raw)
        checker = CHECKERS.get(path.suffix)
        err = f"unsupported suffix: {path.suffix}" if checker is None else checker(path)
        if err is not None:
            print(f"error: {path}: {err}", file=sys.stderr)
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
