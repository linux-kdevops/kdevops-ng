# SPDX-License-Identifier: copyleft-next-0.3.1
"""Test what the programs of tasks/krecords/files take of what monitors printed."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

TASKS = Path(__file__).resolve().parents[1] / "tasks"
FILES = TASKS / "krecords/files"
FIO = TASKS / "fio/files"
PROGRAM = FILES / "monitors.jq"


def slots(counts: dict[int, int], length: int) -> list[int]:
    """Return a histogram of LENGTH slots with COUNTS in the slots named."""
    return [counts.get(slot, 0) for slot in range(length)]


def printed_by(program: Path, lines: list[dict[str, object]]) -> list[list[str]]:
    """Return the fields of each line the program prints of the lines."""
    printed = subprocess.run(
        ["jq", "--raw-output", "--slurp", "--from-file", str(program)],
        input="\n".join(json.dumps(line) for line in lines),
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [row.split("\t") for row in printed.splitlines()]


def metrics(lines: list[dict[str, object]]) -> dict[str, list[str]]:
    """Return each metric monitors.jq prints of the lines, by its name."""
    return {row[0]: row[1:] for row in printed_by(PROGRAM, lines)}


def buckets(lines: list[dict[str, object]]) -> dict[str, list[list[str]]]:
    """Return the buckets histograms.jq prints of the lines, by their name."""
    found: dict[str, list[list[str]]] = {}
    for row in printed_by(FILES / "histograms.jq", lines):
        found.setdefault(row[0], []).append(row[1:])
    return found


class Monitors(unittest.TestCase):
    """What a record holds of nvme_tp_monitor's and iouring_monitor's lines."""

    def test_nvme_class_with_latencies(self) -> None:
        """A class gives its mean and the upper edge of two percentiles."""
        found = metrics(
            [
                {
                    "event_type": "nvme_summary",
                    "op_class": "read",
                    "lat_count": 100,
                    "lat_sum_ns": 5000,
                    "lat_log2_ns": slots({5: 98, 10: 2}, 36),
                }
            ]
        )
        self.assertEqual(found["nvme_read_lat_mean"], ["50", "ns", "lower"])
        self.assertEqual(found["nvme_read_lat_p50"], ["64", "ns", "lower"])
        self.assertEqual(found["nvme_read_lat_p99"], ["2048", "ns", "lower"])

    def test_class_without_commands(self) -> None:
        """A class no command was of, and a line of no count, give nothing."""
        found = metrics(
            [
                {"event_type": "nvme_summary", "op_class": "write", "lat_count": 0},
                {"event_type": "summary", "op_name": "WRITE", "completions": 0},
                {"event_type": "drops", "dropped": 0},
            ]
        )
        self.assertEqual(found, {})

    def test_io_uring_opcode(self) -> None:
        """An opcode is named in lower case, with its two percentiles."""
        found = metrics(
            [
                {
                    "event_type": "summary",
                    "op_name": "READ_FIXED",
                    "completions": 10,
                    "latency_ns_log2": slots({17: 10}, 64),
                }
            ]
        )
        self.assertEqual(
            found,
            {
                "io_uring_read_fixed_lat_p50": ["262144", "ns", "lower"],
                "io_uring_read_fixed_lat_p99": ["262144", "ns", "lower"],
            },
        )

    def test_no_monitor(self) -> None:
        """A run that no monitor watched has no line, and no metric."""
        self.assertEqual(metrics([]), {})


class Blktrace(unittest.TestCase):
    """What a record holds of btt's report."""

    def test_first_table(self) -> None:
        """The means and the longest of the first table, and of no other."""
        report = (
            "==================== All Devices ====================\n\n"
            "            ALL           MIN           AVG           MAX           N\n"
            "Q2G               0.000000079   0.000000119   0.002529091    70809058\n"
            "D2C               0.000000320   0.000170910   0.009497631    70808746\n"
            "Q2C               0.000000520   0.000171150   0.009499492    70808746\n\n"
            "==================== Device Overhead ====================\n"
            "Q2C               0.000000001   0.000000002   0.000000003           1\n"
        )
        printed = subprocess.run(
            ["awk", "--file", str(FIO / "blktrace.awk")],
            input=report,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        self.assertEqual(
            printed.splitlines(),
            [
                "blk_d2c_mean\t170910\tns\tlower",
                "blk_d2c_max\t9497631\tns\tlower",
                "blk_q2c_mean\t171150\tns\tlower",
                "blk_q2c_max\t9499492\tns\tlower",
            ],
        )


class Units(unittest.TestCase):
    """What a start task and its before take of a monitor's unit."""

    def test_units(self) -> None:
        """Each unit names its tool, and stops with the run it is part of."""
        units = sorted(TASKS.glob("*/files/units/*@.service"))
        self.assertTrue(units)
        for unit in units:
            text = unit.read_text()
            with self.subTest(unit=unit.name):
                # nvme is a tool of every run, monitored or not.
                if unit.name != "nvme_smart_log@.service":
                    self.assertIn(
                        f"# tool: {unit.name.removesuffix('@.service')}", text
                    )
                for line in (
                    "PartOf=%i.service",
                    "Before=%i.service",
                    "StopWhenUnneeded=yes",
                ):
                    self.assertIn(line, text)

    def test_warm_up(self) -> None:
        """A job with a warm-up has its run in the section named as its file."""
        for job in sorted((FIO / "jobs").glob("*.fio")):
            sections = [
                line for line in job.read_text().splitlines() if line.startswith("[")
            ]
            if "[warm-up]" not in sections:
                continue
            with self.subTest(job=job.name):
                self.assertEqual(sections, ["[global]", "[warm-up]", f"[{job.stem}]"])


class Histograms(unittest.TestCase):
    """What a record holds of the slots and the lengths a monitor counted."""

    def test_latency(self) -> None:
        """A slot is a range of twice its start, and the last has no end."""
        found = buckets(
            [
                {
                    "event_type": "nvme_summary",
                    "op_class": "read",
                    "lat_log2_ns": slots({0: 1, 31: 2, 35: 3}, 36),
                }
            ]
        )
        self.assertEqual(
            found["nvme_read_latency"],
            [
                ["ns", "0", "2", "1"],
                ["ns", "2147483648", "4294967296", "2"],
                ["ns", "34359738368", "9007199254740992", "3"],
            ],
        )

    def test_alignment_and_sizes(self) -> None:
        """An alignment is one value, and a size the length a line names."""
        found = buckets(
            [
                {
                    "event_type": "alignment",
                    "op_name": "WRITE",
                    "count": 5,
                    "start_log2": slots({12: 4, 31: 1}, 32),
                    "len_log2": slots({12: 5}, 32),
                    "both_log2": slots({12: 5}, 32),
                    "size_log2": slots({12: 3, 13: 2}, 32),
                    "sizes": 2,
                    "size_overflow": 0,
                },
                {
                    "event_type": "size_alignment",
                    "op_name": "WRITE",
                    "bytes": 12288,
                    "count": 2,
                    "both_log2": slots({12: 2}, 32),
                },
                {
                    "event_type": "size_alignment",
                    "op_name": "WRITE",
                    "bytes": 4096,
                    "count": 3,
                    "both_log2": slots({12: 3}, 32),
                },
            ]
        )
        self.assertEqual(found["io_uring_write_alignment"], [["B", "4096", "", "5"]])
        self.assertEqual(
            found["io_uring_write_start_alignment"],
            [["B", "4096", "", "4"], ["B", "2147483648", "9007199254740992", "1"]],
        )
        self.assertEqual(
            found["io_uring_write_size"],
            [["B", "12288", "", "2"], ["B", "4096", "", "3"]],
        )
        self.assertEqual(
            found["io_uring_write_alignment_of_12288"], [["B", "4096", "", "2"]]
        )

    def test_more_lengths_than_a_monitor_keeps(self) -> None:
        """A class with lengths in no line gives its sizes by powers of two."""
        found = buckets(
            [
                {
                    "event_type": "nvme_alignment",
                    "op_class": "write",
                    "count": 3,
                    "start_log2": slots({12: 3}, 32),
                    "len_log2": slots({12: 3}, 32),
                    "both_log2": slots({12: 3}, 32),
                    "size_log2": slots({12: 2, 13: 1}, 32),
                    "sizes": 1,
                    "size_overflow": 1,
                },
                {
                    "event_type": "nvme_size_alignment",
                    "op_class": "write",
                    "bytes": 4096,
                    "count": 2,
                    "both_log2": slots({12: 2}, 32),
                },
            ]
        )
        self.assertEqual(
            found["nvme_write_size"],
            [["B", "4096", "8192", "2"], ["B", "8192", "16384", "1"]],
        )

    def test_lines_of_no_histogram(self) -> None:
        """A line that names no class and one that counted nothing give none."""
        found = buckets(
            [
                {"event_type": "capture_meta", "mode": "summary"},
                {"event_type": "drops", "dropped": 0},
                {"event_type": "nvme_alignment", "op_class": "flush", "count": 0},
            ]
        )
        self.assertEqual(found, {})


class RecordHelpers(unittest.TestCase):
    """What slug.jq and unit.awk extract for sample record tasks."""

    def test_slug(self) -> None:
        printed = subprocess.run(
            ["jq", "--raw-output", "--from-file", str(FILES / "slug.jq")],
            input='{"model": "QEMU NVMe Ctrl (v2)"}',
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        self.assertEqual(printed, "qemu-nvme-ctrl-v2")

    def test_unit_awk_unpacks_stderr(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "cgroup").mkdir()
            stderr = root / "in.stderr"
            stderr.write_text(
                "$ fio --filename /dev/disk/by-id/secret\n"
                "warning line\n"
                "tool: EXIT_STATUS=0\n"
                "unit: cpu.stat:usage_usec 500\n"
                "unit: memory.peak:4096\n"
                "unit: machine.kernel:7.4.0\n"
                "unit: ExecStart=fio --filename /dev/disk/by-id/secret ; ok\n"
                "unit: ExecMainStartTimestamp=1700000000\n"
                "unit: ExecMainStartTimestampMonotonic=1000000\n"
                "unit: ExecMainExitTimestampMonotonic=3500000\n"
            )
            printed = subprocess.run(
                [
                    "awk",
                    "--file",
                    str(FILES / "unit.awk"),
                    "-v",
                    f"dir={root}",
                    "-v",
                    "filename=/dev/nvme0n1",
                    str(stderr),
                ],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip()
            self.assertEqual(printed, "7.4.0\t0\t1700000000\t2.5000")
            self.assertEqual((root / "stderr").read_text(), "warning line\n")
            self.assertEqual(
                (root / "unit").read_text(),
                "ExecStart=fio --filename /dev/nvme0n1 ; ok\n",
            )
            self.assertEqual(
                (root / "cgroup" / "cpu.stat").read_text(), "usage_usec 500\n"
            )
            self.assertEqual((root / "cgroup" / "io.stat").read_text(), "")


if __name__ == "__main__":
    unittest.main()
