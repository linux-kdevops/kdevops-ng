# SPDX-License-Identifier: copyleft-next-0.3.1
"""Test which of the tests krecord says turned tasks/blktests/turned lists.

A stand-in for systemd-run writes what krecord blktests --turned would
print to the unit's standard output.
"""

import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

TASK = Path(__file__).resolve().parents[1] / "tasks" / "blktests" / "turned"
STAND_IN = """#!/bin/sh
for word; do
	case $word in
	--property=StandardOutput=append:*) printf %s "$FAKE_STDOUT" >"${word#*append:}" ;;
	esac
done
exit "$FAKE_STATUS"
"""
# A test may turn on more than one device, and both ways.
TURNED = (
    "fixed=nvme/033 nvme-QEMU_NVMe_Ctrl_nvme0_1_tr_fc\n"
    "fixed=nvme/062 nodev_tr_tcp\n"
    "introduced=nvme/033 nvme-QEMU_NVMe_Ctrl_nvme0_1_tr_loop\n"
    "introduced=nvme/045 nodev_tr_loop\n"
    "introduced=nvme/045 nodev_tr_tcp\n"
    "introduced=nvme/046 nvme-QEMU_NVMe_Ctrl_nvme0_1\n"
)
# blktests' transports, the group, krecord's status and output, and the
# task's status and facts.
RUNS: tuple[tuple[str, str, int, str, int, list[str]], ...] = (
    (
        "loop",
        "nvme",
        0,
        TURNED,
        0,
        ["test=nvme/033", "test=nvme/045", "test=nvme/046", "tests=3"],
    ),
    (
        "tcp",
        "nvme",
        0,
        TURNED,
        0,
        ["test=nvme/045", "test=nvme/046", "test=nvme/062", "tests=3"],
    ),
    (
        "",
        "nvme",
        0,
        TURNED,
        0,
        [
            "test=nvme/033",
            "test=nvme/045",
            "test=nvme/046",
            "test=nvme/062",
            "tests=4",
        ],
    ),
    ("", "block", 0, "", 0, ["tests=0"]),
    # The tree of a base: krecord has no series to ask about.
    ("", "nvme", 1, "", 1, []),
)


class Turned(unittest.TestCase):
    """Each test runs the task on what a stand-in for krecord prints."""

    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.tree = self.root / "linux"
        self.tree.mkdir()
        programs = self.root / "bin"
        programs.mkdir()
        stand_in = programs / "systemd-run"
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

    def test_a_test_is_listed_once_where_its_transport_runs(self) -> None:
        for transports, group, status, stdout, wanted, facts in RUNS:
            with self.subTest(transports=transports, group=group):
                fakes = {"FAKE_STATUS": str(status), "FAKE_STDOUT": stdout}
                if transports:
                    fakes["NVMET_TRTYPES"] = transports
                done = subprocess.run(
                    ["bash", TASK, "--directory", self.tree, "--turned", group],
                    env=self.environ | fakes,
                    capture_output=True,
                    check=False,
                    text=True,
                )
                self.assertEqual(done.returncode, wanted, done.stdout)
                said = [
                    line
                    for line in done.stdout.splitlines()
                    if line.startswith(("test=", "tests="))
                ]
                self.assertEqual(said, facts)


if __name__ == "__main__":
    unittest.main()
