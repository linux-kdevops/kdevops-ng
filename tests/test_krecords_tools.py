# SPDX-License-Identifier: copyleft-next-0.3.1
"""Test how tasks/krecords/files/tools captures a tool's printed version."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

PROGRAM = Path(__file__).resolve().parents[1] / "tasks/krecords/files/tools"


def run_tools(
    root: Path,
    scripts: dict[str, str],
    listing: str,
) -> dict[str, list[str]]:
    """Run tools against installed fake binaries in ROOT and return each row."""
    bash = shutil.which("bash") or "/bin/sh"
    bindir = root / "install/bin"
    bindir.mkdir(parents=True)
    (root / "install/version").write_text("v1.0.0\n", encoding="utf-8")
    for name, body in scripts.items():
        binary = bindir / name
        binary.write_text(f"#!{bash}\n{body}\n", encoding="utf-8")
        binary.chmod(0o755)
    list_file = root / "tools.list"
    list_file.write_text(listing, encoding="utf-8")
    out_file = root / "tools"
    env = dict(os.environ, PATH=f"{bindir}:{os.environ['PATH']}")
    subprocess.run(
        [bash, str(PROGRAM), str(out_file), str(list_file)],
        env=env,
        check=True,
    )
    rows: dict[str, list[str]] = {}
    for line in out_file.read_text(encoding="utf-8").splitlines():
        fields = line.split("\t")
        rows[fields[0]] = fields[1:]
    return rows


class ToolsCapture(unittest.TestCase):
    """How tasks/krecords/files/tools reads stdout and stderr of --version."""

    def test_prefers_stdout_over_stderr_warnings(self) -> None:
        """Warnings on stderr do not mask the version printed on stdout."""
        with tempfile.TemporaryDirectory() as tmp:
            rows = run_tools(
                Path(tmp),
                {
                    "vllm": (
                        "echo 'W1210 06:37:23.562000 torch warning' >&2\n"
                        "echo '0.34.0+cpu'\n"
                    )
                },
                "vllm\n",
            )
        self.assertEqual(rows["vllm"], ["v1.0.0", "", "0.34.0+cpu"])

    def test_falls_back_to_stderr_when_stdout_empty(self) -> None:
        """A tool that prints its version only to stderr still records it."""
        with tempfile.TemporaryDirectory() as tmp:
            rows = run_tools(
                Path(tmp),
                {"stderrtool": "echo 'stderrtool 2.3.4' >&2\n"},
                "stderrtool\n",
            )
        self.assertEqual(rows["stderrtool"], ["v1.0.0", "", "stderrtool 2.3.4"])

    def test_none_option_leaves_printed_empty(self) -> None:
        """A tool listed with none is not invoked and leaves PRINTED empty."""
        with tempfile.TemporaryDirectory() as tmp:
            rows = run_tools(
                Path(tmp),
                {"noversion": "exit 1\n"},
                "noversion none\n",
            )
        self.assertEqual(rows["noversion"], ["v1.0.0", "", ""])

    def test_optional_version_captures_when_supported(self) -> None:
        """A ?-prefixed option records the version when the tool prints one."""
        with tempfile.TemporaryDirectory() as tmp:
            rows = run_tools(
                Path(tmp),
                {"lorefetch": "echo 'lorefetch 0.2026.01.26'\n"},
                "lorefetch ?--version\n",
            )
        self.assertEqual(rows["lorefetch"], ["v1.0.0", "", "lorefetch 0.2026.01.26"])

    def test_optional_version_allows_failure(self) -> None:
        """A ?-prefixed option leaves PRINTED empty when the tool rejects it."""
        with tempfile.TemporaryDirectory() as tmp:
            rows = run_tools(
                Path(tmp),
                {"lorefetch": "echo 'unknown flag' >&2; exit 2\n"},
                "lorefetch ?--version\n",
            )
        self.assertEqual(rows["lorefetch"], ["v1.0.0", "", ""])


if __name__ == "__main__":
    unittest.main()
