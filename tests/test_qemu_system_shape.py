# SPDX-License-Identifier: copyleft-next-0.3.1
"""Tests for tasks/qemu-system/shape drop-in handling."""

import subprocess
import tempfile
import unittest
from pathlib import Path

SHAPE = Path(__file__).resolve().parent.parent / "tasks/qemu-system/shape"


def run_shape(drop_in: Path) -> subprocess.CompletedProcess[str]:
    """Run tasks/qemu-system/shape for the fio knix family with drop_in."""
    return subprocess.run(
        [
            "bash",
            str(SHAPE),
            "--family",
            "fio",
            "--method",
            "knix",
            "--drop-in",
            str(drop_in),
        ],
        capture_output=True,
        text=True,
        check=False,
    )


class QemuSystemShape(unittest.TestCase):
    """Drop-in file and directory hashing for tasks/qemu-system/shape."""

    def shape_of(self, drop_in: Path) -> str:
        """Return the single shape=HEX line printed for drop_in."""
        result = run_shape(drop_in)
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = result.stdout.splitlines()
        self.assertEqual(len(lines), 1)
        self.assertRegex(lines[0], r"^shape=[0-9a-f]{64}$")
        return lines[0]

    def test_empty_directory_matches_dev_null(self) -> None:
        """An empty drop-in directory hashes the same as /dev/null."""
        with tempfile.TemporaryDirectory() as tmp:
            empty = Path(tmp, "fio-a.qemu.d")
            empty.mkdir()
            self.assertEqual(self.shape_of(empty), self.shape_of(Path("/dev/null")))

    def test_identical_directories_match_across_machine_names(self) -> None:
        """Two directories with identical .conf files produce the same shape."""
        with tempfile.TemporaryDirectory() as tmp:
            dir_a = Path(tmp, "fio-base.qemu.d")
            dir_b = Path(tmp, "fio-series.qemu.d")
            dir_a.mkdir()
            dir_b.mkdir()
            content = "[QEMU]\nset=device.nvme0.mdts=5\n"
            (dir_a / "20-nvme-geometry.conf").write_text(content, encoding="utf-8")
            (dir_b / "20-nvme-geometry.conf").write_text(content, encoding="utf-8")
            # Non-.conf files and subdirectories are ignored.
            (dir_a / "20-nvme-geometry.conf.new").write_text("junk\n", encoding="utf-8")
            (dir_a / "subdir").mkdir()
            self.assertEqual(self.shape_of(dir_a), self.shape_of(dir_b))

            (dir_b / "20-nvme-geometry.conf").write_text(
                "[QEMU]\nset=device.nvme0.mdts=7\n", encoding="utf-8"
            )
            self.assertNotEqual(self.shape_of(dir_a), self.shape_of(dir_b))

    def test_symlinked_directory_and_conf(self) -> None:
        """Symlinked drop-in directories and .conf targets are hashed."""
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp, "real.conf")
            target.write_text("[QEMU]\nset=device.nvme0.mdts=5\n", encoding="utf-8")
            real_dir = Path(tmp, "real.qemu.d")
            real_dir.mkdir()
            (real_dir / "20-nvme-geometry.conf").symlink_to(target)
            link_dir = Path(tmp, "link.qemu.d")
            link_dir.symlink_to(real_dir)

            self.assertEqual(self.shape_of(real_dir), self.shape_of(link_dir))
            self.assertNotEqual(
                self.shape_of(link_dir), self.shape_of(Path("/dev/null"))
            )

    def test_missing_drop_in_fails(self) -> None:
        """A nonexistent --drop-in path fails with a non-zero exit status."""
        with tempfile.TemporaryDirectory() as tmp:
            result = run_shape(Path(tmp, "missing.conf"))
            self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
