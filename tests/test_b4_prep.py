# SPDX-License-Identifier: copyleft-next-0.3.1
"""Test tasks/b4/files/prep.sed on what b4 prep --show-info prints."""

import subprocess
import unittest
from pathlib import Path

PROGRAM = Path(__file__).resolve().parents[1] / "tasks/b4/files/prep.sed"
PRINTED = """branch: b4/topic
cover-subject: A topic
base-commit: 1111111111111111111111111111111111111111
start-commit: 2222222222222222222222222222222222222222
end-commit: 3333333333333333333333333333333333333333
prefixes: RFC
change-id: 20260101-topic-0123456789ab
revision: 2
commit-333333333333: base-commit: is a word of this subject
"""


class PrepTest(unittest.TestCase):
    """The program prints the facts of a series and nothing else."""

    def test_the_facts(self) -> None:
        """Each fact is its line of b4's, and a subject is none."""
        command = ["sed", "--quiet", "--regexp-extended", "--file", str(PROGRAM)]
        printed = subprocess.check_output(command, input=PRINTED, text=True)
        self.assertEqual(
            printed.splitlines(),
            [
                "branch=b4/topic",
                "base_commit=1111111111111111111111111111111111111111",
                "start_commit=2222222222222222222222222222222222222222",
                "end_commit=3333333333333333333333333333333333333333",
                "change_id=20260101-topic-0123456789ab",
            ],
        )


if __name__ == "__main__":
    unittest.main()
