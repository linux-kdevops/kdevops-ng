# SPDX-License-Identifier: copyleft-next-0.3.1
"""Test what tasks/systemd/run decides before it reaches the manager.

Stand-ins for systemctl and systemd-run say what was asked of them, so no
unit is started.
"""

import os
import signal
import stat
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

RUN = Path(__file__).resolve().parents[1] / "tasks" / "systemd" / "run"
# The manager answers after a second, and a signal arrives before that.
SYSTEMCTL = """#!/bin/sh
echo "systemctl $*" >>"$ASKED"
case " $* " in *" show "*) sleep 1; echo inactive ;; esac
"""
SYSTEMD_RUN = """#!/bin/sh
echo "systemd-run $*" >>"$ASKED"
"""


class SystemdRun(unittest.TestCase):
    """Each test runs the task with stand-ins for the manager's tools."""

    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        programs = self.root / "bin"
        programs.mkdir()
        for name, text in (("systemctl", SYSTEMCTL), ("systemd-run", SYSTEMD_RUN)):
            stand_in = programs / name
            stand_in.write_text(text)
            stand_in.chmod(stand_in.stat().st_mode | stat.S_IXUSR)
        self.asked = self.root / "asked"
        self.asked.touch()
        self.environ = os.environ | {
            "PATH": f"{programs}:{os.environ['PATH']}",
            "ASKED": str(self.asked),
        }
        self.directory = ("--directory", str(self.root / "unit"))

    def test_a_form_the_usage_lacks_starts_nothing(self) -> None:
        for options in (
            ("--unit", "name.service"),
            ("-u", "name.service"),
            ("-uname.service",),
            ("--uni=name.service",),
            ("--un", "name.service"),
            (),
        ):
            with self.subTest(options=options):
                command = ["bash", RUN, *self.directory, *options, "--", "true"]
                if not options:
                    command = ["bash", RUN, *self.directory, "true", "now"]
                done = subprocess.run(
                    command, env=self.environ, capture_output=True, check=False
                )
                self.assertEqual(done.returncode, 2, done.stderr.decode())
                self.assertEqual(self.asked.read_text(), "")

    def test_a_signal_before_the_unit_starts_none(self) -> None:
        for number, wanted in ((signal.SIGTERM, 143), (signal.SIGINT, 130)):
            with self.subTest(signal=number):
                self.asked.write_text("")
                with subprocess.Popen(
                    ["bash", RUN, *self.directory, "--", "true"],
                    env=self.environ,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                ) as task:
                    while "show" not in self.asked.read_text():
                        time.sleep(0.05)
                    task.send_signal(number)
                    self.assertEqual(task.wait(timeout=10), wanted)
                self.assertNotIn("systemd-run", self.asked.read_text())


if __name__ == "__main__":
    unittest.main()
