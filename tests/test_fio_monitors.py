# SPDX-License-Identifier: copyleft-next-0.3.1
"""Test the metrics tasks/fio/files/monitors.jq takes of what monitors printed."""

import json
import subprocess
import unittest
from pathlib import Path

FILES = Path(__file__).resolve().parents[1] / "tasks/fio/files"
PROGRAM = FILES / "monitors.jq"


def slots(counts: dict[int, int], length: int) -> list[int]:
    """Return a histogram of LENGTH slots with COUNTS in the slots named."""
    return [counts.get(slot, 0) for slot in range(length)]


def metrics(lines: list[dict[str, object]]) -> dict[str, list[str]]:
    """Return each metric the program prints of the lines, by its name."""
    printed = subprocess.run(
        ["jq", "--raw-output", "--slurp", "--from-file", str(PROGRAM)],
        input="\n".join(json.dumps(line) for line in lines),
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return {row.split("\t")[0]: row.split("\t")[1:] for row in printed.splitlines()}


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
            ["awk", "--file", str(FILES / "blktrace.awk")],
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
    """What tasks/fio/start and its before take of a monitor's unit."""

    def test_units(self) -> None:
        """Each unit names its tool, and stops with the run it is part of."""
        units = sorted((FILES / "units").glob("*@.service"))
        self.assertTrue(units)
        for unit in units:
            text = unit.read_text()
            with self.subTest(unit=unit.name):
                self.assertIn(f"# tool: {unit.name.removesuffix('@.service')}", text)
                for line in (
                    "PartOf=%i.service",
                    "Before=%i.service",
                    "StopWhenUnneeded=yes",
                ):
                    self.assertIn(line, text)

    def test_warm_up(self) -> None:
        """A job with a warm-up has its run in the section named as its file."""
        for job in sorted((FILES / "jobs").glob("*.fio")):
            sections = [
                line for line in job.read_text().splitlines() if line.startswith("[")
            ]
            if "[warm-up]" not in sections:
                continue
            with self.subTest(job=job.name):
                self.assertEqual(sections, ["[global]", "[warm-up]", f"[{job.stem}]"])


if __name__ == "__main__":
    unittest.main()
