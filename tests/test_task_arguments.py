# SPDX-License-Identifier: copyleft-next-0.3.1
"""Test the one form tasks/common/task reads from a task's usage line."""

import subprocess
import tempfile
import unittest
from pathlib import Path

COMMON = Path(__file__).resolve().parents[1] / "tasks" / "common" / "task"
TASK = """#!/usr/bin/env bash
## Usage: task --directory DIR{form}
. "{common}"
printf '%s\\n' "$directory" "${{arguments[@]}}"
"""
TAKES = " [-- ARGUMENT...]"
# The usage line's end, the arguments, the exit status and the output.
RUNS = (
    (TAKES, ("--directory", "a"), 0, "a\n"),
    (TAKES, ("--directory", "a", "--"), 0, "a\n"),
    (
        TAKES,
        ("--directory", "a", "--", "V=1", "b c", "--", "$x"),
        0,
        "a\nV=1\nb c\n--\n$x\n",
    ),
    (TAKES, ("--directory", "--", "--", "x"), 0, "--\nx\n"),
    (TAKES, ("--directory", "a", "V=1"), 2, ""),
    (TAKES, ("--", "--directory", "a"), 2, ""),
    (TAKES, ("--directory", "a", "--other", "b", "--", "x"), 2, ""),
    ("", ("--directory", "a"), 0, "a\n"),
    ("", ("--directory", "a", "--"), 2, ""),
    ("", ("--directory", "a", "--", "x"), 2, ""),
)


class TaskArguments(unittest.TestCase):
    """Each test runs a task of one option on a command line."""

    def test_runs(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for form, arguments, status, output in RUNS:
            with self.subTest(form=form, arguments=arguments):
                task = root / "task"
                task.write_text(TASK.format(form=form, common=COMMON))
                run = subprocess.run(
                    ["bash", task, *arguments],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(run.returncode, status, run.stderr)
                self.assertEqual(run.stdout, output)


if __name__ == "__main__":
    unittest.main()
