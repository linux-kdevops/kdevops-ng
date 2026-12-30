#!/usr/bin/env python3
# SPDX-License-Identifier: copyleft-next-0.3.1
"""Check 1:1 parameter propagation between tasks and Dagu workflows (I1, W2).

Verifies:
1. Every task under tasks/ that parses --options in a case loop declares those
   options in its '## Usage:' line (and parses every declared --option).
2. Every Dagu workflow under engines/dagu/dags/ passes parameters 1:1 with the
   target task's --option name (--foo-bar <-> foo_bar), preventing wrapper
   aliases that hide upstream tool names (designs/tasks.md I1,
   designs/workflows.md W2).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import cast

import yaml

# Cross-task workflow role parameters legitimately shared across multiple tasks
# whose individual CLI flags use a narrower local noun (e.g. --host, --unit).
ROLE_ALIASES: set[tuple[str, str]] = {
    ("address", "passthrough"),
    ("aux-path", "directory"),
    ("commit-ish", "base_commit"),
    ("commit-ish", "commit"),
    ("copy-in", "ebpf_syscall"),
    ("copy-in", "fio"),
    ("directory", "base"),
    ("directory", "fio"),
    ("directory", "output"),
    ("directory", "path"),
    ("directory", "qemu"),
    ("directory", "series"),
    ("file", "drop_in"),
    ("filename", "device"),
    ("group", "find"),
    ("host", "machine"),
    ("hostname", "machine"),
    ("output", "directory"),
    ("range", "series_range"),
    ("revision-range", "start_commit"),
    ("sourcedir", "directory"),
    ("start-point", "base_commit"),
    ("start-point", "commit"),
    ("summary", "output"),
    ("template", "monitor"),
    ("turned", "find"),
    ("unit", "directory"),
    ("unit", "output"),
}

USAGE_OPT_RE = re.compile(r"--([a-z0-9][a-z0-9-]*)")
CASE_OPT_RE = re.compile(r"^\s*--([a-z0-9][a-z0-9-]*)(?:\)|=|\|)")
POS_OPT_RE = re.compile(r'"\$\{[0-9]+-\}"\s*!?=\s*--([a-z0-9][a-z0-9-]*)')
STEP_OPT_RE = re.compile(r'--([a-z0-9][a-z0-9-]*)[= ]+"?\$\{([A-Za-z0-9_]+)\}"?')


def _case_options(lines: list[str]) -> set[str]:
    """Return all --options parsed inside 'case $1 in' blocks."""
    opts: set[str] = set()
    in_case = False
    for line in lines:
        if re.match(r"^\s*case\s+\"?\$1\"?\s+in\b", line):
            in_case = True
            continue
        if in_case and re.match(r"^\s*esac\b", line):
            in_case = False
            continue
        if in_case:
            match = CASE_OPT_RE.match(line)
            if match:
                opts.add(match.group(1))
    return opts


def _check_task(path: Path, errors: list[str]) -> None:
    """Validate ## Usage: vs parsed --options for one task script."""
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    if not lines or not lines[0].startswith("#!"):
        return

    usage_lines = [ln for ln in lines[:15] if ln.startswith("## Usage:")]
    if not usage_lines:
        return
    usage_opts = set(USAGE_OPT_RE.findall(usage_lines[0]))

    case_opts = _case_options(lines)
    if not case_opts:
        return
    parsed_opts = case_opts | {m.group(1) for m in POS_OPT_RE.finditer(text)}

    missing_usage = [
        f"{path}: option --{opt} parsed in script is missing from ## Usage: (I1)"
        for opt in sorted(parsed_opts - usage_opts)
        if not (opt == "unit" and path.as_posix() == "tasks/systemd/run")
    ]
    missing_parse = [
        f"{path}: option --{opt} in ## Usage: is not parsed in script (I1)"
        for opt in sorted(usage_opts - parsed_opts)
    ]
    errors.extend(missing_usage)
    errors.extend(missing_parse)


def check_tasks(errors: list[str]) -> None:
    """Check all task executables under tasks/ for Usage/parser parity."""
    for path in sorted(Path("tasks").glob("*/*")):
        if path.is_file() and path.parent.name != "files":
            _check_task(path, errors)


def _as_dict(value: object) -> dict[str, object]:
    """Narrow a parsed YAML object to a string-keyed dict or empty dict."""
    if isinstance(value, dict):
        return cast("dict[str, object]", value)
    return {}


def check_dags(errors: list[str]) -> None:
    """Check all Dagu DAGs for 1:1 parameter propagation to task --options."""
    for path in sorted(Path("engines/dagu/dags").glob("*.yaml")):
        doc = _as_dict(yaml.safe_load(path.read_text(encoding="utf-8")))
        params = _as_dict(doc.get("params"))
        schema = _as_dict(params.get("schema"))
        props = _as_dict(schema.get("properties"))
        if not props:
            continue

        steps_raw = doc.get("steps")
        if not isinstance(steps_raw, list):
            continue

        for raw_step in cast("list[object]", steps_raw):
            step = _as_dict(raw_step)
            run = step.get("run")
            if not isinstance(run, str) or "tasks/" not in run:
                continue
            for match in STEP_OPT_RE.finditer(run):
                opt, var = match.group(1), match.group(2)
                if var not in props:
                    continue
                expected = opt.replace("-", "_")
                if var != expected and (opt, var) not in ROLE_ALIASES:
                    errors.append(
                        f"{path} [{step.get('id')}]: --{opt} passed '${{{var}}}'; "
                        f"keep 1:1 upstream name '{expected}' (I1/W2)"
                    )


def main() -> int:
    """Run task and Dagu parameter checks and return exit status."""
    errors: list[str] = []
    check_tasks(errors)
    check_dags(errors)
    if errors:
        for err in errors:
            print(f"error: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
