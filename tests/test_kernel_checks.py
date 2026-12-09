# SPDX-License-Identifier: copyleft-next-0.3.1
"""Test that a check of tasks/kernel ends well where its tool ran.

A stand-in for make, and for each script of the tree that a task runs,
prints what the tool would and exits with its status, so each task judges
lines a real run printed.
"""

import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

TASKS = Path(__file__).resolve().parents[1] / "tasks" / "kernel"
STAND_IN = """#!/bin/sh
printf %s "$FAKE_STDOUT"
printf %s "$FAKE_STDERR" >&2
exit "$FAKE_STATUS"
"""
# The scripts of a Linux tree that a task runs from the tree's top.
SCRIPTS = ("checkpatch.pl", "check-uapi.sh", "kernel-doc")
DROPPED = (
    "/linux/Makefile:1292: C=2 specified, but sparse is not available or not"
    " up to date\n"
)
# make's line for a target the tree lacks.
ABSENT = "make[2]: *** No rule to make target '{}'.  Stop.\n"
OBJECT = ("--file", "block/bio.o")
# The task, its options, the tool's status, standard output and standard
# error, and the status the task ends with.
RUNS = (
    ("w1", OBJECT, 0, "", "", 0),
    ("w1", OBJECT, 2, "", "block/bio.c:9:5: error: no previous prototype for 'x'\n", 0),
    ("w1", OBJECT, 2, "", ABSENT.format("block/bio.o"), 0),
    (
        "sparse",
        OBJECT,
        2,
        "  CHECK   block/bio.c\n",
        "block/bio.c:9:5: warning: x\n",
        0,
    ),
    # A compile error comes before kbuild's CHECK line.
    ("sparse", OBJECT, 2, "  CC      block/bio.o\n", "block/bio.c:9:5: error: x\n", 2),
    ("sparse", OBJECT, 0, "", DROPPED, 0),
    ("smatch", OBJECT, 2, "block/bio.c:12 bio_put() warn: x\n", "", 0),
    ("smatch", OBJECT, 2, "", "block/bio.c:9:5: error: x\n", 2),
    ("smatch", OBJECT, 0, "", DROPPED, 0),
    ("coccicheck", OBJECT, 0, "../block/bio.c:9:2-8: WARNING: x\n", "", 0),
    ("coccicheck", OBJECT, 0, "", DROPPED, 0),
    ("coccicheck", OBJECT, 2, "coccicheck failed\n", "", 2),
    ("kernel-doc", ("--file", "block/bio.c"), 3, "", "Warning: block/bio.c:9 x\n", 0),
    ("kernel-doc", ("--file", "block/bio.c"), 1, "", "", 1),
    (
        "headercheck",
        ("--header-check", "include/linux/bio.h"),
        2,
        "",
        "Warning: include/linux/bio.h:9 x\n",
        0,
    ),
    (
        "headercheck",
        ("--header-check", "include/linux/none.h"),
        2,
        "",
        "make: ***\n",
        2,
    ),
    (
        "check-uapi",
        ("--past-ref", "HEAD"),
        1,
        "",
        (
            "error - 8/962 UAPI headers compatible with x86 appear _not_ to be"
            " backwards compatible\n"
        ),
        0,
    ),
    ("check-uapi", ("--past-ref", "HEAD"), 1, "", "error - abidiff did not run\n", 1),
    (
        "checkpatch",
        ("--range", "HEAD"),
        1,
        "total: 0 errors, 1 warnings, 9 lines\n",
        "",
        0,
    ),
    ("checkpatch", ("--range", "HEAD"), 2, "", "No such file\n", 2),
    ("kconfig-sym-check", (), 2, "make[1]: Entering directory '/x'\nFOO_BAR\n", "", 0),
    ("kconfig-sym-check", (), 2, "make[1]: Entering directory '/x'\n", "", 2),
    ("testdocs", (), 2, "", "Ran 122 tests in 0.336s\n\nFAILED (failures=1)\n", 0),
    ("testdocs", (), 2, "", "ModuleNotFoundError: x\n", 2),
    (
        "rustavailable",
        (),
        2,
        "",
        "***\n*** Rust compiler 'rustc' could not be found.\n",
        0,
    ),
    ("rustavailable", (), 2, "", "make: *** No rule to make target\n", 2),
    ("rustfmtcheck", (), 2, "Diff in /linux/rust/kernel/str.rs:9:\n", "", 0),
    ("rustfmtcheck", (), 2, "", "rustfmt: not found\n", 2),
    ("rusttest", (), 2, "test result: FAILED. 5 passed; 1 failed;\n", "", 0),
    ("rusttest", (), 2, "", "error[E0425]: cannot find value\n", 2),
    # A tool that reports and exits 0 has no verdict to tell from a failure.
    ("includecheck", (), 2, "", "make: ***\n", 2),
    # A check the tree has no target for did not run, and that is no failure.
    ("includecheck", (), 2, "", ABSENT.format("includecheck"), 0),
    (
        "headercheck",
        ("--header-check", "include/linux/bio.h"),
        2,
        "",
        ABSENT.format("headercheck"),
        0,
    ),
    ("coccicheck", OBJECT, 2, "", ABSENT.format("block/bio.o"), 0),
    ("clang-tidy", (), 2, "", "clang-tidy requires CC=clang\n", 2),
)


class KernelChecks(unittest.TestCase):
    """Each test runs the tasks on what a stand-in for their tool leaves."""

    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.tree = self.root / "linux"
        self.tree.mkdir()
        programs = self.root / "bin"
        programs.mkdir()
        scripts = self.tree / "scripts"
        scripts.mkdir()
        for stand_in in (programs / "make", *(scripts / name for name in SCRIPTS)):
            stand_in.write_text(STAND_IN)
            stand_in.chmod(stand_in.stat().st_mode | stat.S_IXUSR)
        self.environ = {
            "PATH": f"{programs}:{os.environ['PATH']}",
            "HOME": str(self.root),
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_SYSTEM": os.devnull,
        }
        git = ("git", "-C", str(self.tree), "-c", "user.name=A Tester")
        git += ("-c", "user.email=tester@example.org")
        for command in (
            ("init", "--quiet"),
            ("commit", "--quiet", "--allow-empty", "-m", "x"),
        ):
            subprocess.run([*git, *command], check=True, env=self.environ)

    def test_a_finding_is_no_failure_and_a_run_that_did_not_happen_is(self) -> None:
        for task, options, status, stdout, stderr, wanted in RUNS:
            with self.subTest(task=task, status=status, stdout=stdout, stderr=stderr):
                fakes = {"FAKE_STATUS": str(status), "FAKE_STDOUT": stdout}
                done = subprocess.run(
                    ["bash", TASKS / task, "--directory", self.tree, *options],
                    env=self.environ | fakes | {"FAKE_STDERR": stderr},
                    capture_output=True,
                    check=False,
                )
                said = done.stderr.decode()
                self.assertEqual(done.returncode, wanted, said)
                # The record takes the tool's status from a line of its own.
                self.assertIn(f"tool: EXIT_STATUS={status}", said.splitlines())

    def test_a_tree_whose_commit_git_cannot_read_is_not_built(self) -> None:
        bare = self.root / "bare"
        bare.mkdir()
        done = subprocess.run(
            ["bash", TASKS / "sparse", "--directory", bare, *OBJECT],
            env=self.environ | {"FAKE_STATUS": "0", "FAKE_STDOUT": "made\n"},
            capture_output=True,
            check=False,
        )
        self.assertNotEqual(done.returncode, 0, done.stderr.decode())
        self.assertNotIn(b"made", done.stdout)


if __name__ == "__main__":
    unittest.main()
