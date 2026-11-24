# SPDX-License-Identifier: copyleft-next-0.3.1
"""Test tasks/kernel/files/rust-project.jq on what kbuild writes."""

import json
import subprocess
import unittest
from pathlib import Path
from typing import Any

PROGRAM = Path(__file__).resolve().parents[1] / "tasks/kernel/files/rust-project.jq"
TREE = "/state/series-llvm"
DIRECTORY = "/home/user/linux"


def rewritten(project: dict[str, Any]) -> dict[str, Any]:
    """Return the project the program makes of the one of the build in TREE."""
    jq = ["jq", "--arg", "tree", TREE, "--arg", "directory", DIRECTORY]
    jq += ["--from-file", str(PROGRAM)]
    printed = subprocess.check_output(jq, input=json.dumps(project), text=True)
    made: dict[str, Any] = json.loads(printed)
    return made


def project(sources: str) -> dict[str, Any]:
    """Return the project of the build in TREE, with its sources in sources."""
    crate = {
        "root_module": f"{sources}/rust/kernel/lib.rs",
        "env": {"OBJTREE": f"{TREE}/build"},
        "proc_macro_dylib_path": f"{TREE}/build/rust/libmacros.so",
        "source": {"include_dirs": [f"{sources}/rust/kernel", f"{TREE}/build/rust"]},
        "cfg": ["CONFIG_RUST"],
    }
    return {"crates": [crate], "sysroot": "/usr/lib/rustlib"}


class RustProjectTest(unittest.TestCase):
    """The program names the sources in the directory, and the build as it is."""

    def test_a_crate(self) -> None:
        """A source is the directory's, the build and the rest are unchanged."""
        self.assertEqual(rewritten(project(TREE)), project(DIRECTORY))


if __name__ == "__main__":
    unittest.main()
