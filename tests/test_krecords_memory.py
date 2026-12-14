# SPDX-License-Identifier: copyleft-next-0.3.1
"""Test how tasks/krecords/files/memory reads kernel memory settings."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

PROGRAM = Path(__file__).resolve().parents[1] / "tasks/krecords/files/memory"


def write_tree(root: Path, files: dict[str, str]) -> None:
    """Populate a synthetic sysfs/procfs tree under ROOT."""
    for rel, content in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def run_memory(root: Path) -> dict[str, str]:
    """Run tasks/krecords/files/memory against ROOT and return key=value pairs."""
    bash = shutil.which("bash") or "/bin/sh"
    out_file = root / "memory"
    env = dict(os.environ, MEMORY_ROOT=str(root))
    subprocess.run(
        [bash, str(PROGRAM), str(out_file)],
        env=env,
        check=True,
    )
    rows: dict[str, str] = {}
    for line in out_file.read_text(encoding="utf-8").splitlines():
        key, _, val = line.partition("=")
        rows[key] = val
    return rows


class MemoryCapture(unittest.TestCase):
    """How tasks/krecords/files/memory collects THP, mTHP, HugeTLB and VM knobs."""

    def test_reads_configuration_knobs_and_skips_counters(self) -> None:
        """Static MM settings are captured; runtime counters are excluded."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            thp = "sys/kernel/mm/transparent_hugepage"
            huge = "sys/kernel/mm/hugepages"
            write_tree(
                root,
                {
                    f"{thp}/enabled": "[always] madvise never\n",
                    f"{thp}/defrag": "always [madvise] never\n",
                    f"{thp}/shmem_enabled": "always [never]\n",
                    f"{thp}/use_zero_page": "1\n",
                    f"{thp}/shrink_underused": "1\n",
                    f"{thp}/hpage_pmd_size": "2097152\n",
                    f"{thp}/khugepaged/defrag": "1\n",
                    f"{thp}/khugepaged/pages_to_scan": "4096\n",
                    f"{thp}/khugepaged/pages_collapsed": "999\n",
                    f"{thp}/hugepages-8kB/shmem_enabled": "always [never]\n",
                    f"{thp}/hugepages-64kB/enabled": "always [madvise] never\n",
                    f"{thp}/hugepages-64kB/shmem_enabled": "always [inherit] never\n",
                    f"{huge}/hugepages-2048kB/nr_hugepages": "0\n",
                    f"{huge}/hugepages-2048kB/nr_overcommit_hugepages": "0\n",
                    f"{huge}/hugepages-2048kB/free_hugepages": "0\n",
                    f"{huge}/hugepages-1048576kB/nr_hugepages": "2\n",
                    f"{huge}/hugepages-1048576kB/nr_overcommit_hugepages": "0\n",
                    "sys/kernel/mm/lru_gen/enabled": "0x0007\n",
                    "sys/kernel/mm/lru_gen/min_ttl_ms": "0\n",
                    "sys/module/zswap/parameters/enabled": "N\n",
                    "sys/module/zswap/parameters/compressor": "lzo\n",
                    "sys/kernel/mm/ksm/run": "0\n",
                    "sys/kernel/mm/ksm/merge_across_nodes": "1\n",
                    "proc/sys/kernel/numa_balancing": "0\n",
                    "sys/kernel/mm/numa/demotion_enabled": "false\n",
                    "sys/devices/system/node/node0/distance": "10 20\n",
                    "sys/devices/system/node/node1/distance": "20 10\n",
                    "sys/kernel/mm/swap/vma_ra_enabled": "true\n",
                    "proc/sys/vm/page-cluster": "3\n",
                    "proc/sys/vm/swappiness": "60\n",
                    "proc/sys/vm/max_map_count": "1048576\n",
                },
            )
            rows = run_memory(root)
        self.assertEqual(rows["thp.enabled"], "[always] madvise never")
        self.assertEqual(rows["thp.khugepaged.pages_to_scan"], "4096")
        self.assertNotIn("thp.khugepaged.pages_collapsed", rows)
        self.assertNotIn("thp.size.8kB.enabled", rows)
        self.assertEqual(rows["thp.size.8kB.shmem_enabled"], "always [never]")
        self.assertEqual(rows["thp.size.64kB.enabled"], "always [madvise] never")
        self.assertEqual(rows["hugetlb.2048kB.nr_hugepages"], "0")
        self.assertEqual(rows["hugetlb.1048576kB.nr_hugepages"], "2")
        self.assertNotIn("hugetlb.2048kB.free_hugepages", rows)
        self.assertEqual(rows["lru_gen.enabled"], "0x0007")
        self.assertEqual(rows["zswap.enabled"], "N")
        self.assertEqual(rows["numa.distance.0"], "10 20")
        self.assertEqual(rows["numa.distance.1"], "20 10")
        self.assertEqual(rows["swap.page_cluster"], "3")
        self.assertEqual(rows["vm.swappiness"], "60")
        self.assertEqual(rows["vm.max_map_count"], "1048576")

    def test_handles_empty_root_without_failing(self) -> None:
        """Missing sysfs/procfs trees leave only page_size if available."""
        with tempfile.TemporaryDirectory() as tmp:
            rows = run_memory(Path(tmp))
        self.assertNotIn("thp.enabled", rows)
        self.assertNotIn("vm.swappiness", rows)


if __name__ == "__main__":
    unittest.main()
