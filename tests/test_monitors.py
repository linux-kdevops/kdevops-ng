# SPDX-License-Identifier: copyleft-next-0.3.1
"""Test what the programs of tasks/krecords/files take of what monitors printed."""

import json
import os
import subprocess
import sys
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
                "blk_q2g_mean\t119\tns\tlower",
                "blk_q2g_max\t2529091\tns\tlower",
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
        root = TASKS.parent
        units = sorted(
            [
                *TASKS.glob("*/files/units/*@.service"),
                *(root / "units/monitors").glob("*@.service"),
            ]
        )
        self.assertTrue(units)
        for unit in units:
            text = unit.read_text()
            with self.subTest(unit=unit.name):
                # nvme is a tool of every run, monitored or not; vmstat and
                # mthp_stats read kernel virtual files with no monitor binary.
                tool_overrides = {"perf_stat@.service": "perf"}
                if unit.name not in {
                    "nvme_smart_log@.service",
                    "vmstat@.service",
                    "mthp_stats@.service",
                    "buddyinfo@.service",
                    "pagetypeinfo@.service",
                    "procstat@.service",
                    "blockstat@.service",
                    "qemu-threads@.service",
                }:
                    expected = tool_overrides.get(
                        unit.name,
                        unit.name.removesuffix("@.service").replace(
                            "_capture", "_monitor"
                        ),
                    )
                    self.assertIn(f"# tool: {expected}", text)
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


class MemoryMonitors(unittest.TestCase):
    """What monitors/kmon dumps and diffs."""

    def test_vmstat_dump_and_diff(self) -> None:
        """Dump /proc/vmstat with a header and diff only moved counters."""
        prog = str(TASKS.parent / "monitors/kmon")
        before = (
            "pgfault 1000\n"
            "pgmajfault 5\n"
            "thp_fault_alloc 10\n"
            "thp_fault_fallback 2\n"
            "pswpin 0\n"
            "numa_hit 500\n"
            "unrelated_counter 99\n"
        )
        after = (
            "pgfault 1250\n"
            "pgmajfault 5\n"
            "thp_fault_alloc 14\n"
            "thp_fault_fallback 3\n"
            "pswpin 0\n"
            "numa_hit 520\n"
            "unrelated_counter 199\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "vmstat"
            src.write_text(before, encoding="utf-8")
            out_before = root / "vmstat.before"
            out_after = root / "vmstat.after"
            env = dict(os.environ, VMSTAT_FILE=str(src))
            subprocess.run(
                [sys.executable, prog, "vmstat", "dump", "--output", str(out_before)],
                env=env,
                check=True,
            )
            self.assertEqual(
                out_before.read_text(encoding="utf-8"),
                f"# source: {src}\n{before}",
            )
            src.write_text(after, encoding="utf-8")
            dumped = subprocess.run(
                [sys.executable, prog, "vmstat", "dump"],
                env=env,
                capture_output=True,
                text=True,
                check=True,
            ).stdout
            self.assertEqual(dumped, f"# source: {src}\n{after}")
            out_after.write_text(dumped, encoding="utf-8")
            printed = subprocess.run(
                [
                    sys.executable,
                    prog,
                    "vmstat",
                    "diff",
                    str(out_before),
                    str(out_after),
                ],
                capture_output=True,
                text=True,
                check=True,
            ).stdout
        self.assertEqual(
            set(printed.splitlines()),
            {
                "vmstat_pgfault\t250\tcount\tlower",
                "vmstat_thp_fault_alloc\t4\tcount\thigher",
                "vmstat_thp_fault_fallback\t1\tcount\tlower",
                "vmstat_numa_hit\t20\tcount\thigher",
            },
        )

    def test_mthp_dump_and_diff(self) -> None:
        """Dump per-size mTHP stats, diff counters, and emit nr_* gauges."""
        prog = str(TASKS.parent / "monitors/kmon")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            thp = root / "thp"
            for rel, val in (
                ("hugepages-64kB/stats/anon_fault_alloc", "10\n"),
                ("hugepages-64kB/stats/anon_fault_fallback", "1\n"),
                ("hugepages-64kB/stats/nr_anon", "0\n"),
                ("hugepages-64kB/stats/nr_anon_partially_mapped", "3\n"),
                ("hugepages-64kB/stats/nr_file", "4\n"),
                ("hugepages-2048kB/stats/anon_fault_alloc", "50\n"),
                ("hugepages-2048kB/stats/split", "0\n"),
            ):
                p = thp / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(val, encoding="utf-8")
            env = dict(os.environ, MTHP_DIR=str(thp))
            out_before = root / "mthp.before"
            out_after = root / "mthp.after"
            subprocess.run(
                [sys.executable, prog, "mthp", "dump", "--output", str(out_before)],
                env=env,
                check=True,
            )
            before_lines = out_before.read_text(encoding="utf-8").splitlines()
            self.assertEqual(before_lines[0], f"# source: {thp}/hugepages-*kB/stats/*")
            self.assertEqual(
                before_lines[1:],
                [
                    "2048kB anon_fault_alloc 50",
                    "2048kB split 0",
                    "64kB anon_fault_alloc 10",
                    "64kB anon_fault_fallback 1",
                    "64kB nr_anon 0",
                    "64kB nr_anon_partially_mapped 3",
                    "64kB nr_file 4",
                ],
            )
            for rel, val in (
                ("hugepages-64kB/stats/anon_fault_alloc", "18\n"),
                ("hugepages-64kB/stats/nr_anon_partially_mapped", "9\n"),
                ("hugepages-2048kB/stats/anon_fault_alloc", "55\n"),
                ("hugepages-2048kB/stats/split", "2\n"),
            ):
                (thp / rel).write_text(val, encoding="utf-8")
            subprocess.run(
                [sys.executable, prog, "mthp", "dump", "--output", str(out_after)],
                env=env,
                check=True,
            )
            printed = subprocess.run(
                [sys.executable, prog, "mthp", "diff", str(out_before), str(out_after)],
                capture_output=True,
                text=True,
                check=True,
            ).stdout
        self.assertEqual(
            set(printed.splitlines()),
            {
                "mthp_64kB_anon_fault_alloc\t8\tcount\thigher",
                "mthp_2048kB_anon_fault_alloc\t5\tcount\thigher",
                "mthp_2048kB_split\t2\tcount\tlower",
                "mthp_64kB_nr_anon_partially_mapped_before\t3\tcount\thigher",
                "mthp_64kB_nr_anon_partially_mapped_after\t9\tcount\thigher",
                "mthp_64kB_nr_anon_partially_mapped_delta\t6\tcount\thigher",
                "mthp_64kB_nr_file_before\t4\tcount\thigher",
                "mthp_64kB_nr_file_after\t4\tcount\thigher",
            },
        )

    def test_memory_dump(self) -> None:
        """Emit source headers and static MM knobs, never runtime counters."""
        prog = str(TASKS.parent / "monitors/kmon")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            thp = "sys/kernel/mm/transparent_hugepage"
            fixtures = {
                f"{thp}/enabled": "always [madvise] never\n",
                f"{thp}/khugepaged/defrag": "1\n",
                f"{thp}/hugepages-64kB/enabled": "inherit\n",
                f"{thp}/hugepages-64kB/stats/anon_fault_alloc": "42\n",
                "sys/kernel/mm/hugepages/hugepages-2048kB/nr_hugepages": "0\n",
                "sys/kernel/mm/lru_gen/enabled": "0x0007\n",
                "sys/module/zswap/parameters/enabled": "Y\n",
                "sys/kernel/mm/ksm/run": "0\n",
                "proc/sys/kernel/numa_balancing": "1\n",
                "sys/kernel/mm/numa/demotion_enabled": "true\n",
                "sys/devices/system/node/node0/distance": "10 20\n",
                "sys/kernel/mm/swap/vma_ra_enabled": "true\n",
                "proc/sys/vm/page-cluster": "3\n",
                "proc/sys/vm/swappiness": "60\n",
                "proc/vmstat": "pgfault 9999\n",
            }
            for rel, val in fixtures.items():
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(val, encoding="utf-8")
            env = dict(os.environ, MEMORY_ROOT=str(root))
            out_file = root / "memory.out"
            subprocess.run(
                [sys.executable, prog, "memory", "--output", str(out_file)],
                env=env,
                check=True,
            )
            text = out_file.read_text(encoding="utf-8")
        lines = text.splitlines()
        headers = [line for line in lines if line.startswith("# source: ")]
        kv = dict(line.split("=", 1) for line in lines if "=" in line)
        self.assertIn("# source: sysconf(SC_PAGE_SIZE)", headers)
        self.assertIn(f"# source: {root}/sys/kernel/mm/transparent_hugepage", headers)
        self.assertIn(f"# source: {root}/proc/sys/vm", headers)
        self.assertEqual(kv["page_size"], str(os.sysconf("SC_PAGE_SIZE")))
        self.assertEqual(kv["thp.enabled"], "always [madvise] never")
        self.assertEqual(kv["thp.khugepaged.defrag"], "1")
        self.assertEqual(kv["thp.size.64kB.enabled"], "inherit")
        self.assertEqual(kv["hugetlb.2048kB.nr_hugepages"], "0")
        self.assertEqual(kv["lru_gen.enabled"], "0x0007")
        self.assertEqual(kv["zswap.enabled"], "Y")
        self.assertEqual(kv["ksm.run"], "0")
        self.assertEqual(kv["numa.balancing"], "1")
        self.assertEqual(kv["numa.demotion_enabled"], "true")
        self.assertEqual(kv["numa.distance.0"], "10 20")
        self.assertEqual(kv["swap.vma_ra_enabled"], "true")
        self.assertEqual(kv["swap.page_cluster"], "3")
        self.assertEqual(kv["vm.swappiness"], "60")
        self.assertNotIn("pgfault", text)
        self.assertNotIn("anon_fault_alloc", text)

    def test_syscall_and_folio_jq(self) -> None:
        """monitors.jq and histograms.jq read syscall_monitor and folio_orders."""
        lat = [0] * 64
        lat[10] = 4  # 1024..2048 ns
        both = [0] * 32
        both[12] = 4  # 4096 B aligned
        lines = "\n".join(
            json.dumps(obj)
            for obj in (
                {
                    "event_type": "syscall_summary",
                    "name": "pread64",
                    "kind": "rw",
                    "calls": 4,
                    "errors": 0,
                    "req_bytes": 16384,
                    "ret_bytes": 16384,
                    "lat_sum_ns": 6000,
                    "lat_log2_ns": lat,
                },
                {
                    "event_type": "syscall_alignment",
                    "name": "pread64",
                    "count": 4,
                    "size_overflow": 0,
                    "sizes": 1,
                    "both_log2": both,
                    "start_log2": both,
                    "len_log2": both,
                    "size_log2": both,
                },
                {
                    "event_type": "syscall_size_alignment",
                    "name": "pread64",
                    "bytes": 4096,
                    "count": 4,
                    "both_log2": both,
                },
                {
                    "event_type": "syscall_intent",
                    "syscall": "open",
                    "flag": "o_direct",
                    "count": 2,
                },
                {
                    "table": "folio_orders",
                    "page_bytes": 4096,
                    "orders": [10, 0, 2] + [0] * 13,
                },
            )
        )
        metrics = subprocess.run(
            ["jq", "--raw-output", "--slurp", "--from-file", str(PROGRAM)],
            input=lines,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.splitlines()
        self.assertEqual(
            metrics,
            [
                "syscall_pread64_calls\t4\tcount\tlower",
                "syscall_pread64_req_bytes\t16384\tB\tlower",
                "syscall_pread64_ret_bytes\t16384\tB\tlower",
                "syscall_pread64_lat_mean\t1500\tns\tlower",
                "syscall_pread64_lat_p50\t2048\tns\tlower",
                "syscall_pread64_lat_p99\t2048\tns\tlower",
                "syscall_open_o_direct\t2\tcount\tlower",
            ],
        )
        hists = subprocess.run(
            [
                "jq",
                "--raw-output",
                "--slurp",
                "--from-file",
                str(FILES / "histograms.jq"),
            ],
            input=lines,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.splitlines()
        self.assertIn("syscall_pread64_latency\tns\t1024\t2048\t4", hists)
        self.assertIn("syscall_pread64_size\tB\t4096\t\t4", hists)
        self.assertIn("pgcache_folio_size\tB\t4096\t\t10", hists)
        self.assertIn("pgcache_folio_size\tB\t16384\t\t2", hists)

    def test_buddyinfo_diff_and_hist(self) -> None:
        """Diff buddyinfo before/after metrics and emit 1-arg and 2-arg histograms."""
        prog = str(TASKS.parent / "monitors/kmon")
        buddy_before = (
            "Node 0, zone DMA 0 0 0 0 0 0 0 0 1 1 2\n"
            "Node 0, zone Normal 10 5 0 0 0 0 0 0 0 2 1\n"
        )
        buddy_after = (
            "Node 0, zone DMA 0 0 0 0 0 0 0 0 1 1 2\n"
            "Node 0, zone Normal 12 4 0 0 0 0 0 0 0 1 1\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bsrc = root / "buddyinfo"
            bsrc.write_text(buddy_before, encoding="utf-8")
            bb = root / "buddy.before"
            ba = root / "buddy.after"
            benv = dict(os.environ, BUDDYINFO_FILE=str(bsrc))
            subprocess.run(
                [sys.executable, prog, "buddyinfo", "dump", "--output", str(bb)],
                env=benv,
                check=True,
            )
            bsrc.write_text(buddy_after, encoding="utf-8")
            subprocess.run(
                [sys.executable, prog, "buddyinfo", "dump", "--output", str(ba)],
                env=benv,
                check=True,
            )
            bdiff = subprocess.run(
                [sys.executable, prog, "buddyinfo", "diff", str(bb), str(ba)],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.splitlines()
            bdiff_same = subprocess.run(
                [sys.executable, prog, "buddyinfo", "diff", str(bb), str(bb)],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.splitlines()
            bhist_one = subprocess.run(
                [sys.executable, prog, "buddyinfo", "hist", str(ba)],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.splitlines()
            bhist_two = subprocess.run(
                [sys.executable, prog, "buddyinfo", "hist", str(bb), str(ba)],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.splitlines()

        ps = os.sysconf("SC_PAGE_SIZE")
        b_orders = [10, 5, 0, 0, 0, 0, 0, 0, 1, 3, 3]
        a_orders = [12, 4, 0, 0, 0, 0, 0, 0, 1, 2, 3]
        high_thresh = 2 * 1024 * 1024
        tot_b = sum(c * (ps << o) for o, c in enumerate(b_orders))
        tot_a = sum(c * (ps << o) for o, c in enumerate(a_orders))
        high_b = sum(
            c * (ps << o) for o, c in enumerate(b_orders) if (ps << o) >= high_thresh
        )
        high_a = sum(
            c * (ps << o) for o, c in enumerate(a_orders) if (ps << o) >= high_thresh
        )
        self.assertEqual(
            bdiff,
            [
                f"buddyinfo_free_bytes_before\t{tot_b}\tB\thigher",
                f"buddyinfo_free_bytes_after\t{tot_a}\tB\thigher",
                f"buddyinfo_free_bytes_delta\t{tot_a - tot_b}\tB\thigher",
                f"buddyinfo_high_order_free_bytes_before\t{high_b}\tB\thigher",
                f"buddyinfo_high_order_free_bytes_after\t{high_a}\tB\thigher",
                f"buddyinfo_high_order_free_bytes_delta\t{high_a - high_b}\tB\thigher",
            ],
        )
        self.assertEqual(
            bdiff_same,
            [
                f"buddyinfo_free_bytes_before\t{tot_b}\tB\thigher",
                f"buddyinfo_free_bytes_after\t{tot_b}\tB\thigher",
                f"buddyinfo_high_order_free_bytes_before\t{high_b}\tB\thigher",
                f"buddyinfo_high_order_free_bytes_after\t{high_b}\tB\thigher",
            ],
        )
        self.assertIn(f"buddyinfo_free_blocks\tB\t{ps}\t\t12", bhist_one)
        self.assertFalse(
            any(line.startswith("buddyinfo_free_blocks_before\t") for line in bhist_one)
        )
        self.assertIn(f"buddyinfo_free_blocks_before\tB\t{ps}\t\t10", bhist_two)
        self.assertIn(f"buddyinfo_free_blocks_before\tB\t{ps << 9}\t\t3", bhist_two)
        self.assertIn(f"buddyinfo_free_blocks_after\tB\t{ps}\t\t12", bhist_two)
        self.assertIn(f"buddyinfo_free_blocks_after\tB\t{ps << 9}\t\t2", bhist_two)
        self.assertFalse(
            any(line.startswith("buddyinfo_free_blocks\t") for line in bhist_two)
        )

    def test_pagetypeinfo_diff(self) -> None:
        """Handle DGX Spark pagetypeinfo format with before, after, and delta rows."""
        prog = str(TASKS.parent / "monitors/kmon")
        # DGX Spark style: orders 0..13, >100000 cap, and CMA migrate type.
        blocks_hdr = (
            "Number of blocks type Unmovable Movable Reclaimable "
            "HighAtomic CMA Isolate\n"
        )
        pt_before = (
            "Page block order: 9\n"
            "Pages per block:  512\n\n"
            "Free pages count per migrate type at order "
            "0 1 2 3 4 5 6 7 8 9 10 11 12 13\n"
            "Node 0, zone Normal, type Movable >100000 44426 16989 "
            "9142 5554 841 263 130 70 720 99 436 305 615\n\n"
            + blocks_hdr
            + "Node 0, zone DMA 49 723 0 2 64 0\n"
            "Node 0, zone Normal 24019 38834 1659 0 0 0\n"
        )
        pt_after = (
            "Page block order: 9\n"
            "Pages per block:  512\n\n"
            + blocks_hdr
            + "Node 0, zone DMA 49 723 0 0 64 0\n"
            "Node 0, zone Normal 24029 38824 1659 0 0 0\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            psrc = root / "pagetypeinfo"
            psrc.write_text(pt_before, encoding="utf-8")
            pb = root / "pt.before"
            pa = root / "pt.after"
            penv = dict(os.environ, PAGETYPEINFO_FILE=str(psrc))
            subprocess.run(
                [sys.executable, prog, "pagetypeinfo", "dump", "--output", str(pb)],
                env=penv,
                check=True,
            )
            psrc.write_text(pt_after, encoding="utf-8")
            subprocess.run(
                [sys.executable, prog, "pagetypeinfo", "dump", "--output", str(pa)],
                env=penv,
                check=True,
            )
            pdiff = subprocess.run(
                [sys.executable, prog, "pagetypeinfo", "diff", str(pb), str(pa)],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.splitlines()

        self.assertIn("pagetype_blocks_unmovable_before\t24068\tcount\tlower", pdiff)
        self.assertIn("pagetype_blocks_unmovable_after\t24078\tcount\tlower", pdiff)
        self.assertIn("pagetype_blocks_unmovable_delta\t10\tcount\tlower", pdiff)
        self.assertIn("pagetype_blocks_movable_before\t39557\tcount\thigher", pdiff)
        self.assertIn("pagetype_blocks_movable_after\t39547\tcount\thigher", pdiff)
        self.assertIn("pagetype_blocks_movable_delta\t-10\tcount\thigher", pdiff)
        self.assertIn("pagetype_blocks_cma_before\t64\tcount\tlower", pdiff)
        self.assertIn("pagetype_blocks_cma_after\t64\tcount\tlower", pdiff)
        self.assertIn("pagetype_blocks_highatomic_before\t2\tcount\tlower", pdiff)
        self.assertIn("pagetype_blocks_highatomic_delta\t-2\tcount\tlower", pdiff)
        self.assertFalse(
            any(line.startswith("pagetype_blocks_highatomic_after\t") for line in pdiff)
        )

    def test_procstat_dump_and_diff(self) -> None:
        """Dump /proc/stat and /proc/interrupts and diff CPU and IRQ deltas."""
        prog = str(TASKS.parent / "monitors/kmon")
        stat_before = (
            "cpu  1000 100 500 9000 50 10 20 5 0 0\n"
            "cpu0 500 50 250 4500 25 5 10 2 0 0\n"
        )
        stat_after = (
            "cpu  1150 110 540 9200 75 15 35 15 0 0\n"
            "cpu0 575 55 270 4600 37 7 17 7 0 0\n"
        )
        irq_before = (
            "           CPU0       CPU1\n"
            " 34:         10         20  IR-PCI-MSI 524288-edge      nvme0q0\n"
            " 35:        100        200  IR-PCI-MSI 524289-edge      nvme0q1\n"
            " 36:        300        400  IR-PCI-MSI 524290-edge      nvme0q2\n"
            " 37:         50         60  IR-PCI-MSI 524291-edge      nvme1q1\n"
            "LOC:       1000       2000   Local timer interrupts\n"
        )
        irq_after = (
            "           CPU0       CPU1\n"
            " 34:         10         20  IR-PCI-MSI 524288-edge      nvme0q0\n"
            " 35:        150        250  IR-PCI-MSI 524289-edge      nvme0q1\n"
            " 36:        320        430  IR-PCI-MSI 524290-edge      nvme0q2\n"
            " 37:         90         90  IR-PCI-MSI 524291-edge      nvme1q1\n"
            "LOC:       1500       2500   Local timer interrupts\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            stat_src = root / "stat"
            irq_src = root / "interrupts"
            stat_src.write_text(stat_before, encoding="utf-8")
            irq_src.write_text(irq_before, encoding="utf-8")
            out_before = root / "procstat.before"
            out_after = root / "procstat.after"
            env = dict(
                os.environ,
                PROCSTAT_FILE=str(stat_src),
                INTERRUPTS_FILE=str(irq_src),
            )
            subprocess.run(
                [sys.executable, prog, "procstat", "dump", "--output", str(out_before)],
                env=env,
                check=True,
            )
            dumped_before = out_before.read_text(encoding="utf-8")
            clk_tck = os.sysconf("SC_CLK_TCK")
            self.assertIn(f"# source: {stat_src}\n", dumped_before)
            self.assertIn(f"# source: {irq_src}\n", dumped_before)
            self.assertIn(f"# clk_tck: {clk_tck}\n", dumped_before)
            self.assertIn(
                "[stat]\ncpu  1000 100 500 9000 50 10 20 5 0 0\n", dumped_before
            )
            self.assertNotIn("cpu0", dumped_before)
            self.assertIn(f"[interrupts]\n{irq_before}", dumped_before)

            stat_src.write_text(stat_after, encoding="utf-8")
            irq_src.write_text(irq_after, encoding="utf-8")
            subprocess.run(
                [sys.executable, prog, "procstat", "dump", "--output", str(out_after)],
                env=env,
                check=True,
            )

            diff_no_ctrl = subprocess.run(
                [
                    sys.executable,
                    prog,
                    "procstat",
                    "diff",
                    str(out_before),
                    str(out_after),
                ],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.splitlines()

            diff_ctrl = subprocess.run(
                [
                    sys.executable,
                    prog,
                    "procstat",
                    "diff",
                    str(out_before),
                    str(out_after),
                    "--controller",
                    "nvme0",
                ],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.splitlines()

            diff_same = subprocess.run(
                [
                    sys.executable,
                    prog,
                    "procstat",
                    "diff",
                    str(out_before),
                    str(out_before),
                    "--controller",
                    "nvme9",
                ],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.splitlines()

        def fmt(ticks: int) -> str:
            return f"{ticks / clk_tck:.6f}".rstrip("0").rstrip(".") or "0"

        expected_cpu = [
            f"procstat_busy\t{fmt(220)}\ts\tlower",
            f"procstat_softirq\t{fmt(15)}\ts\tlower",
            f"procstat_iowait\t{fmt(25)}\ts\tlower",
            f"procstat_irq\t{fmt(5)}\ts\tlower",
            f"procstat_steal\t{fmt(10)}\ts\tlower",
        ]
        self.assertEqual(diff_no_ctrl, expected_cpu)
        self.assertEqual(
            diff_ctrl,
            [*expected_cpu, "procstat_interrupts\t150\tcount\tlower"],
        )
        self.assertEqual(
            diff_same,
            [
                "procstat_busy\t0\ts\tlower",
                "procstat_softirq\t0\ts\tlower",
            ],
        )

    def test_blockstat_dump_and_diff(self) -> None:
        """Dump /sys/class/block/<dev>/stat (with multipath) and diff I/O counters."""
        prog = str(TASKS.parent / "monitors/kmon")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sysfs = root / "block"
            (sysfs / "nvme0n1").mkdir(parents=True)
            (sysfs / "nvme0n1" / "stat").write_text(
                "   100 10 800 50 200 20 1600 90 0 100 140 0 0 0 0 0 0\n",
                encoding="utf-8",
            )
            env = dict(os.environ, BLOCK_SYSFS_DIR=str(sysfs))
            out_before = root / "block.before"
            out_after = root / "block.after"
            subprocess.run(
                [
                    sys.executable,
                    prog,
                    "blockstat",
                    "dump",
                    "--device",
                    "nvme0n1",
                    "--output",
                    str(out_before),
                ],
                env=env,
                check=True,
            )
            self.assertEqual(
                out_before.read_text(encoding="utf-8"),
                f"# source: {sysfs}/nvme0n1/stat\n"
                "   100 10 800 50 200 20 1600 90 0 100 140 0 0 0 0 0 0\n",
            )
            (sysfs / "nvme0n1" / "stat").write_text(
                "   150 15 1200 70 200 20 1600 90 0 120 160 0 0 0 0 0 0\n",
                encoding="utf-8",
            )
            subprocess.run(
                [
                    sys.executable,
                    prog,
                    "blockstat",
                    "dump",
                    "--device",
                    "/dev/nvme0n1",
                    "--output",
                    str(out_after),
                ],
                env=env,
                check=True,
            )
            diff_reads = subprocess.run(
                [
                    sys.executable,
                    prog,
                    "blockstat",
                    "diff",
                    str(out_before),
                    str(out_after),
                ],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.splitlines()

            # Single-path NVMe multipath head redirects to its path's stat file.
            (sysfs / "nvme0n1" / "multipath" / "nvme0c0n1").mkdir(parents=True)
            (sysfs / "nvme0c0n1").mkdir(parents=True)
            (sysfs / "nvme0c0n1" / "stat").write_text(
                "0 0 0 0 10 2 64 5 0 0 0 0 0 0 0 0 0\n",
                encoding="utf-8",
            )
            mp_before = root / "mp.before"
            mp_after = root / "mp.after"
            subprocess.run(
                [
                    sys.executable,
                    prog,
                    "blockstat",
                    "dump",
                    "--device",
                    "/dev/nvme0n1",
                    "--output",
                    str(mp_before),
                ],
                env=env,
                check=True,
            )
            self.assertTrue(
                mp_before.read_text(encoding="utf-8").startswith(
                    f"# source: {sysfs}/nvme0c0n1/stat\n"
                )
            )
            (sysfs / "nvme0c0n1" / "stat").write_text(
                "0 0 0 0 30 6 192 15 0 0 0 0 0 0 0 0 0\n",
                encoding="utf-8",
            )
            subprocess.run(
                [
                    sys.executable,
                    prog,
                    "blockstat",
                    "dump",
                    "--device",
                    "nvme0n1",
                    "--output",
                    str(mp_after),
                ],
                env=env,
                check=True,
            )
            diff_writes = subprocess.run(
                [
                    sys.executable,
                    prog,
                    "blockstat",
                    "diff",
                    str(mp_before),
                    str(mp_after),
                ],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.splitlines()

        self.assertIn("blockstat_read_ios\t50\tcount\tlower", diff_reads)
        self.assertIn("blockstat_read_merges\t5\tcount\thigher", diff_reads)
        self.assertIn("blockstat_read_bytes\t204800\tB\tlower", diff_reads)
        self.assertIn("blockstat_write_ios\t20\tcount\tlower", diff_writes)
        self.assertIn("blockstat_write_merges\t4\tcount\thigher", diff_writes)
        self.assertIn("blockstat_write_bytes\t65536\tB\tlower", diff_writes)

    def test_machine_dump(self) -> None:
        """Snapshot static machine facts from synthetic proc/etc/sys fixtures."""
        prog = str(TASKS.parent / "monitors/kmon")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proc_dir = root / "proc"
            etc_dir = root / "etc"
            sys_dir = root / "sys"
            bin_dir = root / "bin"
            bin_dir.mkdir()

            fixtures = {
                "proc/cpuinfo": "processor\t: 0\nmodel name\t: Test CPU\n",
                "proc/meminfo": "MemTotal:       16384 kB\n",
                "proc/sys/kernel/arch": "x86_64\n",
                "proc/cmdline": "BOOT_IMAGE=/vmlinuz root=/dev/sda1\n",
                "etc/os-release": 'NAME="TestOS"\nVERSION_ID="1"\n',
                "sys/devices/system/cpu/cpu1/cpufreq/scaling_governor": "powersave\n",
                "sys/devices/system/cpu/cpu0/cpufreq/scaling_governor": "performance\n",
                "sys/kernel/mm/transparent_hugepage/enabled": (
                    "always [madvise] never\n"
                ),
                "proc/sys/vm/swappiness": "60\n",
            }
            for rel, val in fixtures.items():
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(val, encoding="utf-8")

            fake_lscpu = bin_dir / "lscpu"
            fake_lscpu.write_text(
                "#!/bin/sh\nprintf 'Architecture: x86_64\\nModel name: Test CPU\\n'\n",
                encoding="utf-8",
            )
            fake_lscpu.chmod(0o700)

            out_dir = root / "nested/machine"
            env = dict(
                os.environ,
                MACHINE_PROC_DIR=str(proc_dir),
                MACHINE_ETC_DIR=str(etc_dir),
                MACHINE_SYS_DIR=str(sys_dir),
                MEMORY_ROOT=str(root),
                PATH=f"{bin_dir}:{os.environ.get('PATH', '')}",
            )
            res = subprocess.run(
                [sys.executable, prog, "machine", "dump", "--output", str(out_dir)],
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(res.stdout, "")
            self.assertEqual(
                (out_dir / "cpuinfo").read_text(encoding="utf-8"),
                fixtures["proc/cpuinfo"],
            )
            self.assertEqual(
                (out_dir / "meminfo").read_text(encoding="utf-8"),
                fixtures["proc/meminfo"],
            )
            self.assertEqual(
                (out_dir / "arch").read_text(encoding="utf-8"),
                fixtures["proc/sys/kernel/arch"],
            )
            self.assertEqual(
                (out_dir / "cmdline").read_text(encoding="utf-8"),
                fixtures["proc/cmdline"],
            )
            self.assertEqual(
                (out_dir / "os-release").read_text(encoding="utf-8"),
                fixtures["etc/os-release"],
            )
            self.assertEqual(
                (out_dir / "lscpu").read_text(encoding="utf-8"),
                "Architecture: x86_64\nModel name: Test CPU\n",
            )
            self.assertEqual(
                (out_dir / "governor").read_text(encoding="utf-8"),
                "performance\npowersave\n",
            )
            mem_text = (out_dir / "memory").read_text(encoding="utf-8")
            self.assertIn("thp.enabled=always [madvise] never\n", mem_text)
            self.assertIn("vm.swappiness=60\n", mem_text)

            # Minimal fixture: missing optional files, no cpufreq, no lscpu on PATH.
            min_root = root / "minimal"
            for rel in ("proc/cpuinfo", "proc/meminfo", "proc/sys/kernel/arch"):
                p = min_root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(fixtures[rel], encoding="utf-8")
            (min_root / "etc").mkdir(parents=True)
            (min_root / "sys").mkdir(parents=True)

            min_out = min_root / "out"
            min_env = dict(
                os.environ,
                MACHINE_PROC_DIR=str(min_root / "proc"),
                MACHINE_ETC_DIR=str(min_root / "etc"),
                MACHINE_SYS_DIR=str(min_root / "sys"),
                MEMORY_ROOT=str(min_root),
                PATH="",
            )
            min_res = subprocess.run(
                [sys.executable, prog, "machine", "dump", "--output", str(min_out)],
                env=min_env,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(min_res.stdout, "")
            self.assertTrue((min_out / "cpuinfo").is_file())
            self.assertTrue((min_out / "meminfo").is_file())
            self.assertTrue((min_out / "arch").is_file())
            self.assertFalse((min_out / "cmdline").exists())
            self.assertFalse((min_out / "os-release").exists())
            self.assertFalse((min_out / "lscpu").exists())
            self.assertEqual((min_out / "governor").read_text(encoding="utf-8"), "")
            self.assertTrue((min_out / "memory").is_file())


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
                "$$ systemctl --user show --property=ControlGroup vllm.service\n"
                "warning line\n"
                "tool: EXIT_STATUS=0\n"
                "unit: cpu.stat:usage_usec 500\n"
                "unit: memory.peak:4096\n"
                "unit: unit:fio-start-42.service\n"
                "unit: cgroup:/user.slice/fio-start-42.service\n"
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
            self.assertEqual(
                (root / "cgroup" / "unit").read_text(), "fio-start-42.service\n"
            )
            self.assertEqual(
                (root / "cgroup" / "cgroup").read_text(),
                "/user.slice/fio-start-42.service\n",
            )
            self.assertEqual((root / "cgroup" / "io.stat").read_text(), "")

    def test_smart_jq_temperature(self) -> None:
        """Emit smart_temperature before/after/delta, falling back without before."""
        base = {
            "host_read_commands": 10,
            "data_units_read": 2,
            "host_write_commands": 5,
            "data_units_written": 1,
        }
        smart = FILES / "smart.jq"

        def run_smart(before: dict[str, int], after: dict[str, int]) -> list[str]:
            with tempfile.TemporaryDirectory() as tmp:
                bpath = Path(tmp, "before.json")
                apath = Path(tmp, "after.json")
                bpath.write_text(json.dumps(before), encoding="utf-8")
                apath.write_text(json.dumps(after), encoding="utf-8")
                return subprocess.run(
                    [
                        "jq",
                        "--null-input",
                        "--raw-output",
                        "--slurpfile",
                        "before",
                        str(bpath),
                        "--slurpfile",
                        "after",
                        str(apath),
                        "--from-file",
                        str(smart),
                    ],
                    capture_output=True,
                    text=True,
                    check=True,
                ).stdout.splitlines()

        changed = run_smart(base | {"temperature": 310}, base | {"temperature": 315})
        self.assertIn("smart_temperature_before\t310\tK\tlower", changed)
        self.assertIn("smart_temperature_after\t315\tK\tlower", changed)
        self.assertIn("smart_temperature_delta\t5\tK\tlower", changed)

        same = run_smart(base | {"temperature": 310}, base | {"temperature": 310})
        self.assertIn("smart_temperature_before\t310\tK\tlower", same)
        self.assertIn("smart_temperature_after\t310\tK\tlower", same)
        self.assertFalse(
            any(line.startswith("smart_temperature_delta\t") for line in same)
        )

        legacy = run_smart(base, base | {"temperature": 315})
        self.assertIn("smart_temperature\t315\tK\tlower", legacy)
        self.assertFalse(
            any(line.startswith("smart_temperature_before\t") for line in legacy)
        )

        health_before = base | {
            "media_errors": 0,
            "num_err_log_entries": 1,
            "controller_busy_time": 100,
            "power_on_hours": 200,
            "unsafe_shutdowns": 2,
            "critical_warning": 0,
            "avail_spare": 100,
            "percent_used": 1,
        }
        health_after = base | {
            "media_errors": 2,
            "num_err_log_entries": 3,
            "controller_busy_time": 102,
            "power_on_hours": 202,
            "unsafe_shutdowns": 2,
            "critical_warning": 1,
            "avail_spare": 99,
            "percent_used": 1,
        }
        health = run_smart(health_before, health_after)
        self.assertIn("smart_media_errors\t2\tcount\tlower", health)
        self.assertIn("smart_num_err_log_entries\t2\tcount\tlower", health)
        self.assertIn("smart_controller_busy_time\t120\ts\tlower", health)
        self.assertIn("smart_power_on_hours\t7200\ts\tlower", health)
        self.assertFalse(any("smart_unsafe_shutdowns" in line for line in health))
        self.assertIn("smart_critical_warning_before\t0\tcount\tlower", health)
        self.assertIn("smart_critical_warning_after\t1\tcount\tlower", health)
        self.assertIn("smart_critical_warning_delta\t1\tcount\tlower", health)
        self.assertIn("smart_avail_spare_before\t100\t%\thigher", health)
        self.assertIn("smart_avail_spare_after\t99\t%\thigher", health)
        self.assertIn("smart_avail_spare_delta\t-1\t%\thigher", health)
        self.assertFalse(any("smart_percent_used" in line for line in health))

    def test_compute_apps_jq(self) -> None:
        """Emit server_gpu_memory before/after/delta and fall back without before."""
        apps_jq = TASKS / "kvcache/files/compute-apps.jq"
        mib = 1048576

        def run_apps(before_text: str, after_text: str) -> list[str]:
            with tempfile.TemporaryDirectory() as tmp:
                procs = Path(tmp, "cgroup.procs")
                before = Path(tmp, "compute-apps.before")
                after = Path(tmp, "compute-apps")
                procs.write_text("100\n200\n", encoding="utf-8")
                before.write_text(before_text, encoding="utf-8")
                after.write_text(after_text, encoding="utf-8")
                return subprocess.run(
                    [
                        "jq",
                        "--raw-input",
                        "--slurp",
                        "--raw-output",
                        "--rawfile",
                        "procs",
                        str(procs),
                        "--rawfile",
                        "before",
                        str(before),
                        "--from-file",
                        str(apps_jq),
                        str(after),
                    ],
                    capture_output=True,
                    text=True,
                    check=True,
                ).stdout.splitlines()

        changed = run_apps("100, 1000\n999, 50\n", "100, 1100\n200, 200\n999, 50\n")
        self.assertEqual(
            changed,
            [
                f"server_gpu_memory_before\t{1000 * mib}\tB\tlower",
                f"server_gpu_memory_after\t{1300 * mib}\tB\tlower",
                f"server_gpu_memory_delta\t{300 * mib}\tB\tlower",
            ],
        )

        same = run_apps("100, 1000\n", "100, 1000\n")
        self.assertEqual(
            same,
            [
                f"server_gpu_memory_before\t{1000 * mib}\tB\tlower",
                f"server_gpu_memory_after\t{1000 * mib}\tB\tlower",
            ],
        )

        legacy = run_apps("", "100, 1000\n")
        self.assertEqual(legacy, [f"server_gpu_memory\t{1000 * mib}\tB\tlower"])

    def test_dmon_jq_temperature_diff(self) -> None:
        """Emit gpu_temperature before/after/delta alongside peak from dmon."""
        dmon_jq = TASKS / "kvcache/files/dmon.jq"
        with tempfile.TemporaryDirectory() as tmp:
            summary = Path(tmp, "summary.json")
            summary.write_text('{"completion_tokens": 100}\n', encoding="utf-8")
            dmon = Path(tmp, "dmon")
            dmon.write_text(
                "# gpu   pwr gtemp mtemp    sm\n"
                "    0    50    41     -    20\n"
                "    0    80    60     -    80\n"
                "    0    60    55     -    50\n",
                encoding="utf-8",
            )
            lines = subprocess.run(
                [
                    "jq",
                    "--raw-input",
                    "--slurp",
                    "--raw-output",
                    "--slurpfile",
                    "summary",
                    str(summary),
                    "--from-file",
                    str(dmon_jq),
                    str(dmon),
                ],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.splitlines()
        self.assertIn("gpu_temperature_before\t41\tC\tlower", lines)
        self.assertIn("gpu_temperature_after\t55\tC\tlower", lines)
        self.assertIn("gpu_temperature_delta\t14\tC\tlower", lines)
        self.assertIn("gpu_temperature_peak\t60\tC\tlower", lines)

    def test_blockstat_active_and_wall_metrics(self) -> None:
        """Emit active/wall BW, IOPS, QD, await, and clamped util_pct."""
        kmon = TASKS.parent / "monitors/kmon"
        with tempfile.TemporaryDirectory() as tmp:
            before = Path(tmp, "before")
            after = Path(tmp, "after")
            before.write_text(
                "# source: /sys/class/block/nvme0n1/stat\n"
                "10 0 100 20 100 5 1000 500 0 1000 2000 0 0 0 0 1 2\n",
                encoding="utf-8",
            )
            after.write_text(
                "# source: /sys/class/block/nvme0n1/stat\n"
                "110 0 900 120 1100 15 17000 2500 0 1500 4000 2 0 16 4 3 10\n",
                encoding="utf-8",
            )
            lines = subprocess.run(
                [
                    sys.executable,
                    str(kmon),
                    "blockstat",
                    "diff",
                    "--seconds",
                    "2.0",
                    str(before),
                    str(after),
                ],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.splitlines()
        self.assertIn("blockstat_read_ticks\t100\tms\tlower", lines)
        self.assertIn("blockstat_write_ticks\t2000\tms\tlower", lines)
        self.assertIn("blockstat_io_ticks\t500\tms\tlower", lines)
        self.assertIn("blockstat_time_in_queue\t2000\tms\tlower", lines)
        self.assertIn("blockstat_discard_ios\t2\tcount\tlower", lines)
        self.assertIn("blockstat_discard_bytes\t8192\tB\tlower", lines)
        self.assertIn("blockstat_flush_ios\t2\tcount\tlower", lines)
        self.assertIn("blockstat_read_await\t1.000\tms\tlower", lines)
        self.assertIn("blockstat_write_await\t2.000\tms\tlower", lines)
        self.assertIn("blockstat_active_write_bw\t16384000.00\tB/s\thigher", lines)
        self.assertIn("blockstat_active_write_iops\t2000.00\t1/s\thigher", lines)
        self.assertIn("blockstat_active_qd\t4.00\t\thigher", lines)
        self.assertIn("blockstat_wall_write_bw\t4096000.00\tB/s\thigher", lines)
        self.assertIn("blockstat_wall_write_iops\t500.00\t1/s\thigher", lines)
        self.assertIn("blockstat_wall_qd\t1.00\t\thigher", lines)
        self.assertIn("blockstat_util_pct\t25.00\t%\thigher", lines)

    def test_device_jq_pcie(self) -> None:
        """Parse PCIe sysfs/lspci fields and derive link_downgraded."""
        dev_jq = FILES / "device.jq"
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "model").write_text("NVMe Test\n", encoding="utf-8")
            (t / "size").write_text("2048\n", encoding="utf-8")
            (t / "firmware").write_text("1.0\n", encoding="utf-8")
            (t / "transport").write_text("pcie\n", encoding="utf-8")
            (t / "queue").write_text("queue/logical_block_size:512\n", encoding="utf-8")
            (t / "empty").write_text("", encoding="utf-8")
            (t / "pcie").write_text(
                "current_link_speed:8.0 GT/s PCIe\n"
                "max_link_speed:16.0 GT/s PCIe\n"
                "current_link_width:4\n"
                "max_link_width:4\n"
                "numa_node:0\n"
                "aspm_l1:1\n"
                "mps:256\n"
                "mps_max:512\n"
                "mrrs:512\n"
                "upstream_mps_max:256\n",
                encoding="utf-8",
            )
            out = subprocess.run(
                [
                    "jq",
                    "--null-input",
                    "--rawfile",
                    "model",
                    str(t / "model"),
                    "--rawfile",
                    "size",
                    str(t / "size"),
                    "--rawfile",
                    "firmware",
                    str(t / "firmware"),
                    "--rawfile",
                    "transport",
                    str(t / "transport"),
                    "--rawfile",
                    "queue",
                    str(t / "queue"),
                    "--rawfile",
                    "pcie",
                    str(t / "pcie"),
                    "--slurpfile",
                    "ctrl",
                    str(t / "empty"),
                    "--slurpfile",
                    "ns",
                    str(t / "empty"),
                    "--slurpfile",
                    "smart",
                    str(t / "empty"),
                    "--rawfile",
                    "filesystem",
                    str(t / "empty"),
                    "--from-file",
                    str(dev_jq),
                ],
                capture_output=True,
                text=True,
                check=True,
            ).stdout
        doc = json.loads(out)
        self.assertEqual(doc["pcie"]["current_link_width"], 4)
        self.assertEqual(doc["pcie"]["mps"], 256)
        self.assertEqual(doc["pcie"]["upstream_mps_max"], 256)
        self.assertEqual(doc["pcie"]["aspm_l1"], 1)
        self.assertEqual(doc["pcie"]["link_downgraded"], "speed")

    def test_perf_stat_parse(self) -> None:
        """Parse x86_64 and hybrid perf stat CSV into counters and ratios."""
        prog = str(TASKS.parent / "monitors/kmon")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            csv_file = root / "perf-stat.csv"
            csv_file.write_text(
                "# started on Thu Dec 17 02:00:00 2026\n"
                "1000000,,armv8_pmuv3_0/cycles/,replay.slice,1000,100.00,,\n"
                "500000,,armv8_pmuv3_1/cycles/,replay.slice,1000,100.00,,\n"
                "3e6,,instructions:u,replay.slice,1000,100.00,2.00,insn per cycle\n"
                "10000,,cache-references,replay.slice,1000,100.00,,\n"
                "500,,cache-misses,replay.slice,1000,100.00,5.00,of all cache refs\n"
                "20000,,L1-dcache-loads,replay.slice,1000,100.00,,\n"
                "400,,L1-dcache-load-misses,replay.slice,1000,100.00,,\n"
                "10000,,LLC-loads,replay.slice,1000,100.00,,\n"
                "250,,LLC-load-misses,replay.slice,1000,100.00,,\n"
                "8000,,armv8_pmuv3_0/l2d_cache/,replay.slice,1000,100.00,,\n"
                "800,,armv8_pmuv3_0/l2d_cache_refill/,replay.slice,1000,100.00,,\n"
                "4000,,armv8_pmuv3_0/l3d_cache/,replay.slice,1000,100.00,,\n"
                "200,,armv8_pmuv3_0/l3d_cache_refill/,replay.slice,1000,100.00,,\n"
                "2000,,armv8_pmuv3_0/l2d_tlb/,replay.slice,1000,100.00,,\n"
                "100,,armv8_pmuv3_0/l2d_tlb_refill/,replay.slice,1000,100.00,,\n"
                "90,,armv8_pmuv3_0/dtlb_walk/,replay.slice,1000,100.00,,\n"
                "5000,,dTLB-loads,replay.slice,1000,100.00,,\n"
                "25,,dTLB-load-misses,replay.slice,1000,100.00,,\n"
                "<not supported>,,iTLB-load-misses,replay.slice,0,100.00,,\n"
                "<not counted>,,L1-icache-load-misses,replay.slice,0,0.00,,\n"
                "inf,,branches,replay.slice,0,0.00,,\n"
                "only,two\n",
                encoding="utf-8",
            )
            out = subprocess.run(
                [sys.executable, prog, "perf-stat", "parse", str(csv_file)],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.splitlines()
            self.assertIn("perf_cycles\t1500000\tcount\tlower", out)
            self.assertIn("perf_instructions\t3000000\tcount\tlower", out)
            self.assertIn("perf_ipc\t2.0\t\thigher", out)
            self.assertIn("perf_cache_miss_pct\t5.0\t%\tlower", out)
            self.assertIn("perf_l1_dcache_load_miss_pct\t2.0\t%\tlower", out)
            self.assertIn("perf_llc_load_miss_pct\t2.5\t%\tlower", out)
            self.assertIn("perf_l2d_cache_miss_pct\t10.0\t%\tlower", out)
            self.assertIn("perf_l3d_cache_miss_pct\t5.0\t%\tlower", out)
            self.assertIn("perf_l2d_tlb_miss_pct\t5.0\t%\tlower", out)
            self.assertIn("perf_dtlb_walk\t90\tcount\tlower", out)
            self.assertIn("perf_dtlb_load_miss_pct\t0.5\t%\tlower", out)
            self.assertFalse(any("itlb" in line for line in out))
            self.assertFalse(any("icache" in line for line in out))
            self.assertFalse(any("branches" in line for line in out))

            # Verify Intel hybrid cpu_core/cpu_atom aggregation.
            intel_csv = root / "intel.csv"
            intel_csv.write_text(
                "200,,cpu_core/cycles/,fio.slice,100,100.00,,\n"
                "100,,cpu_atom/cycles/,fio.slice,100,100.00,,\n",
                encoding="utf-8",
            )
            intel_out = subprocess.run(
                [sys.executable, prog, "perf-stat", "parse", str(intel_csv)],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.splitlines()
            self.assertEqual(intel_out, ["perf_cycles\t300\tcount\tlower"])

            # Empty and missing CSV files exit 0 with no output.
            empty_csv = root / "empty.csv"
            empty_csv.write_text("", encoding="utf-8")
            for target in (empty_csv, root / "missing.csv"):
                res = subprocess.run(
                    [sys.executable, prog, "perf-stat", "parse", str(target)],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                self.assertEqual(res.stdout, "")

    def test_perf_stat_run(self) -> None:
        """Verify perf-stat run error handling, sysfs events, and exec flags."""
        prog = str(TASKS.parent / "monitors/kmon")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Empty --cgroup fails with exit code 2.
            bad_cg = subprocess.run(
                [
                    sys.executable,
                    prog,
                    "perf-stat",
                    "run",
                    "--cgroup=",
                    "--output",
                    str(root / "unused.csv"),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(bad_cg.returncode, 2)

            # Missing perf on PATH fails with exit code 127.
            no_perf = subprocess.run(
                [
                    sys.executable,
                    prog,
                    "perf-stat",
                    "run",
                    "--cgroup=/sys/fs/cgroup/fio.slice",
                    "--output",
                    str(root / "unused.csv"),
                ],
                env={"PATH": ""},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(no_perf.returncode, 127)

            # Verify perf-stat run strips /sys/fs/cgroup, sets LC_ALL=C,
            # and uses long-form flags.
            bin_dir = root / "bin"
            bin_dir.mkdir()
            fake_perf = bin_dir / "perf"
            args_out = root / "perf.args"
            locale_out = root / "perf.locale"
            fake_perf.write_text(
                f"#!/bin/sh\n"
                f"printf '%s\\n' \"$@\" > {args_out}\n"
                f"printf '%s\\n' \"$LC_ALL\" > {locale_out}\n",
                encoding="utf-8",
            )
            fake_perf.chmod(0o700)
            sysfs_pmu = root / "pmu_sysfs" / "armv8_pmuv3_0" / "events"
            sysfs_pmu.mkdir(parents=True)
            for ev in ("l2d_cache", "l2d_cache_refill", "l2d_tlb", "dtlb_walk"):
                (sysfs_pmu / ev).write_text("event=0x0\n", encoding="utf-8")
            env = dict(
                os.environ,
                PATH=f"{bin_dir}:{os.environ.get('PATH', '')}",
                LC_ALL="de_DE.UTF-8",
                PERF_EVENT_SYSFS_DIR=str(root / "pmu_sysfs"),
            )
            out_csv = root / "out/perf-stat.csv"
            subprocess.run(
                [
                    sys.executable,
                    prog,
                    "perf-stat",
                    "run",
                    "--cgroup=/sys/fs/cgroup/replay.slice/syscall-replay.service",
                    "--output",
                    str(out_csv),
                ],
                env=env,
                check=True,
            )
            argv = args_out.read_text(encoding="utf-8").splitlines()
            self.assertEqual(argv[0], "stat")
            self.assertIn("--all-cpus", argv)
            self.assertIn("--field-separator=,", argv)
            self.assertIn(f"--output={out_csv}", argv)
            self.assertIn("--cgroup=replay.slice/syscall-replay.service", argv)
            ev_arg = next(a for a in argv if a.startswith("--event=cycles,"))
            self.assertIn("LLC-loads", ev_arg)
            self.assertIn("l2d_cache", ev_arg)
            self.assertIn("l2d_tlb", ev_arg)
            self.assertIn("dtlb_walk", ev_arg)
            self.assertNotIn("l3d_cache", ev_arg)
            self.assertEqual(locale_out.read_text(encoding="utf-8").strip(), "C")


if __name__ == "__main__":
    unittest.main()
