# SPDX-License-Identifier: copyleft-next-0.3.1
"""Test tasks/blktests/files/ended.awk on what blktests' check prints."""

import subprocess
import tempfile
import unittest
from pathlib import Path

PROGRAM = Path(__file__).resolve().parents[1] / "tasks/blktests/files/ended.awk"
PRINTED = """block/001 (stress device hotplugging)                        [passed]
    runtime  31.548s  ...  30.911s
block/002 (remove a device while running blktrace)           [failed]
    runtime  1.2s  ...  1.3s
nvme/012 (tr=loop) (run mkfs and data verification)          [passed]
nvme/012 (tr=tcp) (run mkfs and data verification)           [passed]
block/005 (switch schedulers while doing IO)
"""


class EndedTest(unittest.TestCase):
    """Each test gives the program a cut run and reads the tests it prints."""

    def ended(
        self, printed: str = PRINTED, crashed: str = "", wedged: str = ""
    ) -> list[str]:
        """Return the tests the program prints for a run."""
        with tempfile.NamedTemporaryFile("w", suffix=".stdout") as file:
            file.write(printed)
            file.flush()
            command = [
                "awk",
                "--assign",
                f"crashed={crashed}",
                "--assign",
                f"wedged={wedged}",
            ]
            command += ["--file", str(PROGRAM), file.name]
            return subprocess.check_output(command, text=True).split()

    def test_a_run_cut_at_a_test(self) -> None:
        # The test that was running runs again.
        self.assertEqual(self.ended(), ["block/001", "block/002", "nvme/012"])

    def test_a_test_that_crashed_the_guest(self) -> None:
        self.assertEqual(self.ended(crashed="nvme/001\nblock/005")[-1], "block/005")

    def test_a_crash_of_a_test_that_ended(self) -> None:
        printed = PRINTED.rsplit("\n", 2)[0] + "\n"
        self.assertEqual(
            self.ended(printed, crashed="nvme/012"), ["block/001", "block/002"]
        )

    def test_a_wedged_device(self) -> None:
        wanted = ["block/001", "block/002", "nvme/012", "block/005", "block/009"]
        self.assertEqual(self.ended(wedged="block/009"), wanted)

    def test_no_run(self) -> None:
        self.assertEqual(self.ended(printed=""), [])


if __name__ == "__main__":
    unittest.main()
