# SPDX-License-Identifier: copyleft-next-0.3.1
"""Test engines/dagu/facts: a task's facts as the outputs of a Dagu step."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

FACTS = Path(__file__).resolve().parents[1] / "engines" / "dagu" / "facts"
# What a task prints: its log's lines, then its facts among them.
PRINTED = (
    "$ krecord objects\n"
    "object=block/bio.o\n"
    "object=init/main.o\n"
    "unbuilt=arch/arm64/kernel/setup.c\n"
    "objects=2\n"
    "found=no\n"
)


class Facts(unittest.TestCase):
    """Each test reads what a stand-in for a task prints."""

    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.outputs = self.root / "outputs"

    def read(
        self, *names: str, printed: str = PRINTED, status: int = 0
    ) -> tuple[int, str]:
        """Run facts on a task that prints and exits so: its status and outputs."""
        self.outputs.write_text("")
        task = ["bash", "-c", 'printf %s "$0"; exit "$1"', printed, str(status)]
        done = subprocess.run(
            ["bash", FACTS, *names, "--", *task],
            env=os.environ | {"DAGU_OUTPUT_FILE": str(self.outputs)},
            capture_output=True,
            text=True,
            check=False,
        )
        # The step's log has every line the task printed.
        self.assertEqual(done.stdout, printed)
        return done.returncode, self.outputs.read_text()

    def test_a_fact_and_a_list(self) -> None:
        wanted = 'found=no\nobjects=["block/bio.o","init/main.o"]\n'
        self.assertEqual(self.read("found", "object[objects]"), (0, wanted))
        # A list of none is a list.
        printed = "sources=0\n"
        self.assertEqual(
            self.read("source[sources]", printed=printed), (0, "sources=[]\n")
        )

    def test_a_list_its_count_does_not_count_fails(self) -> None:
        for printed in ("object=a.o\n", "object=a.o\nobjects=2\n"):
            with self.subTest(printed=printed):
                self.assertEqual(self.read("object[objects]", printed=printed), (1, ""))

    def test_a_fact_that_was_not_printed_fails(self) -> None:
        self.assertEqual(self.read("reset"), (1, ""))

    def test_a_task_that_fails_gives_no_fact(self) -> None:
        self.assertEqual(self.read("found", status=3), (3, ""))

    def test_no_name_or_no_task_is_a_usage_error(self) -> None:
        for words in (["--", "true"], ["found", "--"], ["found"]):
            with self.subTest(words=words):
                done = subprocess.run(
                    ["bash", FACTS, *words], capture_output=True, check=False
                )
                self.assertEqual(done.returncode, 2)


if __name__ == "__main__":
    unittest.main()
