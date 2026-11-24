# SPDX-License-Identifier: copyleft-next-0.3.1
"""Test tasks/kernel/files/compile_commands.jq on what kbuild writes."""

import json
import subprocess
import unittest
from pathlib import Path

PROGRAM = Path(__file__).resolve().parents[1] / "tasks/kernel/files/compile_commands.jq"
TREE = "/state/series"
DIRECTORY = "/home/user/linux"


def rewritten(file: str, command: str) -> dict[str, str]:
    """Return the entry the program makes of one of the build in TREE."""
    entry = {"directory": f"{TREE}/build", "file": file, "command": command}
    jq = ["jq", "--arg", "tree", TREE, "--arg", "directory", DIRECTORY]
    jq += ["--from-file", str(PROGRAM)]
    printed = subprocess.check_output(jq, input=json.dumps([entry]), text=True)
    (made,) = json.loads(printed)
    return made


class CompileCommandsTest(unittest.TestCase):
    """The program names the sources in the directory, and the build as it is."""

    def test_a_source(self) -> None:
        """A source and each ../ path are the directory's, the rest the build's."""
        made = rewritten(
            f"{TREE}/block/blk-merge.c",
            "gcc -Wp,-MMD,block/.blk-merge.o.d -I../include -I./include"
            " -include ../include/linux/kconfig.h -fmacro-prefix-map=../="
            " -I../block -Iblock -c -o block/blk-merge.o ../block/blk-merge.c",
        )
        self.assertEqual(
            made,
            {
                "directory": f"{TREE}/build",
                "file": f"{DIRECTORY}/block/blk-merge.c",
                "command": "gcc -Wp,-MMD,block/.blk-merge.o.d"
                f" -I{DIRECTORY}/include -I./include"
                f" -include {DIRECTORY}/include/linux/kconfig.h"
                f" -fmacro-prefix-map={DIRECTORY}/="
                f" -I{DIRECTORY}/block -Iblock -c -o block/blk-merge.o"
                f" {DIRECTORY}/block/blk-merge.c",
            },
        )

    def test_a_generated_file(self) -> None:
        """A file kbuild generated stays in the build, its headers do not."""
        file = f"{TREE}/build/arch/x86/kernel/cpu/capflags.c"
        objects = "-c -o arch/x86/kernel/cpu/capflags.o arch/x86/kernel/cpu/capflags.c"
        made = rewritten(file, f"gcc -I../include {objects}")
        self.assertEqual(
            made,
            {
                "directory": f"{TREE}/build",
                "file": file,
                "command": f"gcc -I{DIRECTORY}/include {objects}",
            },
        )

    def test_a_parent_inside_a_path(self) -> None:
        """A .. that does not start a path is kept."""
        file = f"{TREE}/drivers/a/x.c"
        made = rewritten(file, "gcc -I../drivers/a/../b -c ../drivers/a/x.c")
        self.assertEqual(
            made,
            {
                "directory": f"{TREE}/build",
                "file": f"{DIRECTORY}/drivers/a/x.c",
                "command": f"gcc -I{DIRECTORY}/drivers/a/../b"
                f" -c {DIRECTORY}/drivers/a/x.c",
            },
        )


if __name__ == "__main__":
    unittest.main()
