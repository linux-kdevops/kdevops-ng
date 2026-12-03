# SPDX-License-Identifier: copyleft-next-0.3.1
"""Test the metrics tasks/kvcache/files/metrics.jq takes of a summary."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

PROGRAM = Path(__file__).resolve().parents[1] / "tasks/kvcache/files/metrics.jq"
SUMMARY = {
    "ttft_p50": 0.1006,
    "ttft_p95": 0.187,
    "ttft_p99": 0.3502,
    "latency_p50": 0.656,
    "latency_p95": 1.9381,
    "turns_completed": 175,
    "sessions_failed": 0,
    "completion_tokens": 20258,
    "wall_seconds": 1581.489,
    "cache_metrics_delta": {
        "vllm:prefix_cache_hits_total": 3636384.0,
        "vllm:prefix_cache_queries_total": 3796513.0,
    },
}


def metrics(summary: dict[str, object]) -> dict[str, list[str]]:
    """Return each metric the program prints of a summary, by its name."""
    with tempfile.TemporaryDirectory() as tmp:
        peak = Path(tmp, "memory.peak")
        peak.write_text("4096\n")
        file = Path(tmp, "summary.json")
        file.write_text(json.dumps(summary))
        printed = subprocess.run(
            [
                "jq",
                "--raw-output",
                "--rawfile",
                "peak",
                peak,
                "--from-file",
                PROGRAM,
                file,
            ],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
    return {line.split("\t")[0]: line.split("\t")[1:] for line in printed.splitlines()}


class Metrics(unittest.TestCase):
    """The rows of a summary with the server's counters, and without them."""

    def test_a_summary_gives_its_numbers(self) -> None:
        found = metrics(SUMMARY)
        self.assertEqual(found["ttft_p50"], ["0.1006", "s", "lower"])
        self.assertEqual(found["server_memory_peak"], ["4096", "B", "lower"])
        self.assertEqual(found["turns_completed"], ["175", "count", "higher"])
        ratio, unit, better = found["prefix_cache_hit_ratio"]
        self.assertAlmostEqual(float(ratio), 3636384 / 3796513)
        self.assertEqual((unit, better), ("", "higher"))
        self.assertEqual(len(found), 10)

    def test_no_counters_give_no_ratio(self) -> None:
        for delta in (None, {}, {"vllm:prefix_cache_queries_total": 0.0}):
            found = metrics(SUMMARY | {"cache_metrics_delta": delta})
            self.assertNotIn("prefix_cache_hit_ratio", found)
            self.assertEqual(len(found), 9)


if __name__ == "__main__":
    unittest.main()
