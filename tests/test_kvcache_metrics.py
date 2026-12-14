# SPDX-License-Identifier: copyleft-next-0.3.1
"""Test the metrics tasks/kvcache/files/metrics.jq takes of a summary."""

import json
import subprocess
import tempfile
import unittest
from collections.abc import Mapping
from pathlib import Path

PROGRAM = Path(__file__).resolve().parents[1] / "tasks/kvcache/files/metrics.jq"
DMON = PROGRAM.with_name("dmon.jq")
APPS = PROGRAM.with_name("compute-apps.jq")
STAT = PROGRAM.with_name("stat.jq")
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


def metrics(summary: Mapping[str, object]) -> dict[str, list[str]]:
    """Return each metric the program prints of a summary, by its name."""
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp, "summary.json")
        file.write_text(json.dumps(summary))
        printed = subprocess.run(
            [
                "jq",
                "--raw-output",
                "--from-file",
                PROGRAM,
                file,
            ],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
    return {line.split("\t")[0]: line.split("\t")[1:] for line in printed.splitlines()}


def printed_by(
    program: Path, text: str, *named: str, summary: bool = False
) -> list[str]:
    """Return what a program prints of a text; summary names SUMMARY's file last."""
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp, "text")
        file.write_text(text)
        kept = Path(tmp, "summary.json")
        kept.write_text(json.dumps(SUMMARY))
        return subprocess.run(
            [
                *("jq", "--raw-input", "--slurp", "--raw-output", *named),
                *([str(kept)] if summary else []),
                *("--from-file", str(program), str(file)),
            ],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.splitlines()


class Metrics(unittest.TestCase):
    """The rows of a summary with the server's counters, and without them."""

    def test_a_summary_gives_its_numbers(self) -> None:
        found = metrics(SUMMARY)
        self.assertEqual(found["ttft_p50"], ["0.1006", "s", "lower"])
        self.assertEqual(found["turns_completed"], ["175", "count", "higher"])
        ratio, unit, better = found["prefix_cache_hit_ratio"]
        self.assertAlmostEqual(float(ratio), 3636384 / 3796513)
        self.assertEqual((unit, better), ("", "higher"))
        self.assertEqual(len(found), 9)

    def test_no_counters_give_no_ratio(self) -> None:
        for delta in (None, {}, {"vllm:prefix_cache_queries_total": 0.0}):
            found = metrics(SUMMARY | {"cache_metrics_delta": delta})
            self.assertNotIn("prefix_cache_hit_ratio", found)
            self.assertEqual(len(found), 8)

    def test_the_servers_own_counters(self) -> None:
        vllm = {
            "vllm:prefix_cache_hits_total": 3636384.0,
            "vllm:prefix_cache_queries_total": 3796513.0,
            "vllm:request_prefill_time_seconds_sum": 30.0,
            "vllm:request_prefill_time_seconds_count": 120.0,
            "vllm:request_queue_time_seconds_sum": 0.0,
            "vllm:request_queue_time_seconds_count": 0.0,
        }
        lmcache = {
            "lmcache_mp_lookup_requested_tokens_total": 4000.0,
            "lmcache_mp_lookup_hit_tokens_total": 3000.0,
            "lmcache_mp_lookup_request_hit_total": 9.0,
            "lmcache_mp_l2_store_completed_total": 7.0,
            "lmcache_mp_l1_evicted_total": 0.0,
        }
        found = metrics(
            SUMMARY
            | {"cache_metrics_delta": vllm, "cache_server_metrics_delta": lmcache}
        )
        self.assertEqual(found["server_prefill_mean"], ["0.25", "s", "lower"])
        self.assertNotIn("server_queue_mean", found)
        self.assertEqual(found["lmcache_hit_ratio"], ["0.75", "", "higher"])
        stores, *rest = found["lmcache_l2_store_completed"]
        self.assertEqual((float(stores), rest), (7.0, ["count", "lower"]))
        self.assertNotIn("lmcache_l1_evicted", found)
        self.assertEqual(len(found), 12)

    def test_what_dmon_sampled(self) -> None:
        printed = (
            "# gpu    pwr  gtemp  mtemp     sm    mem   mclk   pclk  pviol  tviol\n"
            "# Idx      W      C      C      %      %    MHz    MHz      %   bool\n"
            "    0     20     40      -     10      -      -   2400      0      0\n"
            "    0     40     50      -     90      -      -   2000      5      0\n"
            "# gpu    pwr  gtemp  mtemp     sm    mem   mclk   pclk  pviol  tviol\n"
            "# Idx      W      C      C      %      %    MHz    MHz      %   bool\n"
            "    0     30     45      -     50      -      -   2200      0      0\n"
        )
        rows = printed_by(DMON, printed, "--slurpfile", "summary", summary=True)
        self.assertEqual(
            rows,
            [
                "gpu_utilization_mean\t50\t%\thigher",
                "gpu_utilization_peak\t90\t%\thigher",
                "gpu_power_mean\t30\tW\tlower",
                "gpu_power_peak\t40\tW\tlower",
                "gpu_energy\t90\tJ\tlower",
                "completion_tokens_per_joule\t225.0888888888889\t1/J\thigher",
                "gpu_temperature_before\t40\tC\tlower",
                "gpu_temperature_after\t45\tC\tlower",
                "gpu_temperature_delta\t5\tC\tlower",
                "gpu_temperature_peak\t50\tC\tlower",
                "gpu_clock_mean\t2200\tMHz\thigher",
                "gpu_clock_min\t2000\tMHz\thigher",
                "gpu_power_violation_peak\t5\t%\tlower",
                "gpu_thermal_violation_peak\t0\t\tlower",
            ],
        )
        self.assertEqual(
            printed_by(DMON, "", "--slurpfile", "summary", summary=True), []
        )

    def test_the_gpu_memory_of_the_servers_processes(self) -> None:
        apps = "2320459, 38727\n2672, 43\n2320460, 1\n"
        with tempfile.TemporaryDirectory() as tmp:
            procs = Path(tmp, "cgroup.procs")
            procs.write_text("2320459\n2320460\n11\n")
            rows = printed_by(APPS, apps, "--rawfile", "procs", str(procs))
            procs.write_text("11\n")
            none = printed_by(APPS, apps, "--rawfile", "procs", str(procs))
        self.assertEqual(rows, [f"server_gpu_memory\t{38728 * 2**20}\tB\tlower"])
        self.assertEqual(none, [])

    def test_what_the_device_completed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            before, after = Path(tmp, "before"), Path(tmp, "after")
            before.write_text("  100 0 800 5 200 0 1600 9 0 0 0\n")
            after.write_text("  110 0 880 5 260 0 3648 9 0 0 0\n")
            rows = subprocess.run(
                [
                    *("jq", "--null-input", "--raw-output", "--from-file", STAT),
                    *("--rawfile", "before", before, "--rawfile", "after", after),
                ],
                check=True,
                capture_output=True,
                text=True,
            ).stdout.splitlines()
        self.assertEqual(
            rows,
            [
                "device_read_ios\t10\tcount\tlower",
                "device_read_bytes\t40960\tB\tlower",
                "device_write_ios\t60\tcount\tlower",
                "device_write_bytes\t1048576\tB\tlower",
            ],
        )


if __name__ == "__main__":
    unittest.main()
