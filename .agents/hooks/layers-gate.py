#!/usr/bin/env python3
# SPDX-License-Identifier: copyleft-next-0.3.1
"""PreToolUse hook: block architectural commits until designs/layers.md is read."""

import json
import re
import subprocess
import sys
from pathlib import Path

GIT_COMMIT_RE = re.compile(r"\bgit\b[^\n]*\bcommit\b")
LAYERS_DOC = "designs/layers.md"
LAYER_PREFIXES = (
    "tasks/",
    "engines/",
    "units/",
    "monitors/",
    "scripts/",
    "nix/",
)
LAYER_FILES = {".pre-commit-config.yaml", "checks.nix", "flake.nix"}


def staged_layer_files(cwd: str) -> list[str]:
    """Return staged paths that belong to architectural code or config planes."""
    res = subprocess.run(
        ["git", "-C", cwd, "diff", "--cached", "--name-only"],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        return []
    return [
        path
        for path in res.stdout.splitlines()
        if path in LAYER_FILES or path.startswith(LAYER_PREFIXES)
    ]


def doc_loaded(transcript_path: str) -> bool:
    """Return True if the transcript shows designs/layers.md was read."""
    if not transcript_path:
        return False
    path = Path(transcript_path)
    if not path.is_file():
        return False
    try:
        with path.open(encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if LAYERS_DOC in line and ("read_file" in line or "view_file" in line):
                    return True
    except OSError:
        return False
    return False


def main() -> int:
    """Require designs/layers.md to be read before committing layer changes."""
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except json.JSONDecodeError:
        print(json.dumps({"decision": "allow"}))
        return 0

    tool_call = payload.get("toolCall") or {}
    args = tool_call.get("args") or {}
    cmd = str(args.get("CommandLine") or "")
    if not GIT_COMMIT_RE.search(cmd):
        print(json.dumps({"decision": "allow"}))
        return 0

    cwd = str(payload.get("cwd") or ".")
    if not staged_layer_files(cwd):
        print(json.dumps({"decision": "allow"}))
        return 0

    transcript = str(payload.get("transcriptPath") or "")
    if doc_loaded(transcript):
        print(json.dumps({"decision": "allow"}))
        return 0

    print(
        json.dumps(
            {
                "decision": "deny",
                "reason": (
                    f"Read {LAYERS_DOC} and verify each staged change belongs "
                    "to its layer before committing."
                ),
            }
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
