<!-- SPDX-License-Identifier: copyleft-next-0.3.1 -->

# Monitors

Monitors run as systemd template units bound to a benchmark unit (`%i.service`),
so each attaches before the workload starts and stops as it ends. Their output
goes under `${LOG}/monitors/` and is extracted into metrics and histograms when
the run is recorded.

## 1. Layers and units

- Suite-independent kernel memory monitors live under `units/monitors/` and are
  backed by `monitors/kmon`, a standard-library Python CLI (`vmstat`, `mthp`,
  `buddyinfo`, `pagetypeinfo`, `memory`). Each dump writes `# source:` header
  lines naming the kernel files read.
- `/proc/pagetypeinfo` is mode `0400 root:root` (DAC check only). On guests
  `kmon` reads it as root; on a bare-metal host without root, `kmon` falls back
  to `monitors/kmon-pagetypeinfo`, a minimal ELF binary that opens only
  `/proc/pagetypeinfo` so root can grant it `cap_dac_read_search=ep` without
  granting file capabilities to `python3`.
- All monitor units (`vmstat`, `mthp_stats`, `buddyinfo`, `pagetypeinfo`,
  `syscall_monitor`, `mmap_readamp`, `iouring_monitor`, `nvme_tp_monitor`,
  `blktrace`, `nvme_smart_log`) live under `units/monitors/` and are shared
  directly by guests and bare-metal user service managers (using file
  capabilities on user-installed copies under `~/.local/lib/ebpf-syscall/bin`).
- On bare metal, `setcap` cannot modify binaries inside the read-only Nix store
  and should not mutate distribution-managed binaries under `/usr/` (which
  package upgrades overwrite). `monitors/Makefile` therefore copies
  `ebpf-syscall` and `nvme` into private package directories under
  `~/.local/lib/<tool>/bin/` (UAPI.9), symlinks them into `~/.local/bin/` and
  writes `<parent>/version` beside `bin/`. That `version` file is a
  `tasks/krecords/files/tools` provenance convention (not part of UAPI): when a
  binary is neither in `/nix/store` nor owned by `dpkg`/`rpm`, `tools` reads
  `<dirname(dirname(realpath))>/version` to record the exact build it came from
  and refuses an unversioned copy in `~/.local/bin/`.

## 2. Cgroup scoping

`syscall_monitor`, `mmap_readamp` and `iouring_monitor` filter by `--cgroup`
using `bpf_get_current_ancestor_cgroup_id()` at the target directory's depth
below the cgroup2 root, so the same option matches a leaf service cgroup or a
parent systemd slice.

- `tasks/kvcache/prepare` exports `vllm@INSTANCE.service`'s `ControlGroup` as
  `CGROUP` in `%t/%i/environment`.
- `tasks/fio/warm-up` starts a transient `fio.slice` and exports its
  `ControlGroup` as `CGROUP`; `fio-sample` runs `fio-start-${job}.service` in
  `Slice=fio.slice`, while the monitor units remain outside that slice and
  attach `Before=%i.service` with no startup race.

## 3. Open

- `libguestfs` `*-setup` simplification (`blktests-setup`, `fstests-setup`,
  `pynfs-setup`): offload static setup to `virt-customize --commands-from-file`
  and/or `--tar-in` (reusing `monitors/Makefile` `DESTDIR=`) to eliminate
  `--run-command` `chown`/`chmod` loops and hardcoded per-unit filename lists.
- Remaining `tasks/krecords/files/` scripts (`device`, `done`, `facts`,
  `memory`, `tools`): migrate out of `tasks/krecords/files/` into standalone
  tools (or `kmon` subcommands) and empty `legacy_file_scripts` in
  `scripts/check-style.sh`.
- Branch landing and rewrite: land all non-`kvcache` architectural commits on
  `next`, rebase `kvcache` on top, and rewrite `kvcache` cleanly without fixup
  commits.
- Page-cache thrashing counters: add `workingset_refault_file` and
  `workingset_activate_file` to `kmon vmstat` to surface page-cache eviction
  and re-read pressure during KV-cache and dataset replays.
- NUMA counters: add a collector for `/sys/devices/system/node/node*/vmstat`
  (`numa_hit`, `numa_miss`, `numa_foreign`, `numa_local`) for multi-NUMA
  bare-metal hosts.
- NVMe passthrough monitor: wire `nvme_uring_cmd_monitor` (already built by
  `ebpf-syscall` in `knix`) as a systemd unit for `/dev/ng*` passthrough jobs.
- Hardware CPU counters: add an optional `perf stat` unit (IPC, LLC misses,
  context switches, CPU migrations) to attribute `system_busy` changes.
- Bare-metal capability setup and arm64 verification: provide a repeatable
  root setup procedure for `/usr/local/lib/ebpf-syscall/bin/*` and
  `kmon-pagetypeinfo` (`setcap`) on bare-metal hosts, and verify the full
  monitor stack (`O_DIRECT` on arm64, `pagetypeinfo` orders `0..13` and `CMA`,
  and `kvcache` `--cgroup`) on an arm64 GPU host.
- In-flight peak and post-settle gauge sampling: `ExecStop=` snapshot units
  run after `%i.service` exits. On `kvcache`, `vllm@INSTANCE.service` stays
  alive through `ExecStop=`, so `mthp` `nr_*`, `buddyinfo`, `pagetypeinfo`,
  and `server_gpu_memory` capture live server state. On transient suites such
  as `fio`, `exit_mmap()` frees anonymous memory before `ExecStop=`, leaving
  only residual fragmentation and file page cache; add a periodic `kmon`
  sampler for peak in-flight gauges or post-compaction settle snapshots if a
  transient suite needs them.

### Buddy allocator and fragmentation

- Optional `buddyinfo` metrics for SQL queries: `kresults` derives per-order
  free bytes, byte share, and RAM budget directly from
  `buddyinfo_free_blocks_{before,after}`. If those figures need to be queried
  through `krecord query` without reading histograms, add
  `buddyinfo_high_order_free_pct` or per-order byte metrics to `kmon buddyinfo
  diff`.
- `pagetypeinfo` budget and per-migrate-type free breakdown: `kmon
  pagetypeinfo diff` currently parses only the bottom `Number of blocks type`
  table as raw block counts. Parse `Page block order` (to compute pageblock
  size in bytes) and the upper `Free pages count per migrate type` table of
  `/proc/pagetypeinfo` so `Unmovable`, `Movable`, `Reclaimable`, and `CMA`
  carry byte totals, share of total pageblocks, and per-order free counts in
  `kresults`.
- Mid-run fragmentation spikes using the kernel fragmentation indexes:
  `buddyinfo@.service` is `Type=oneshot` and misses transient fragmentation
  spikes that coalesce before `ExecStop=`. Add a periodic `kmon` sampler that
  records the kernel's own per-zone, per-order fragmentation indexes from
  `mm/vmstat.c`:
  - `unusable_free_index()` (`/sys/kernel/debug/extfrag/unusable_index`):
    value in `[0.000, 1.000]` giving the fraction of free pages in blocks
    smaller than `1 << order`, `(free_pages - (free_blocks_suitable << order))
    / free_pages` (`1.000` when `free_pages == 0`).
  - `__fragmentation_index()` (`/sys/kernel/debug/extfrag/extfrag_index`):
    returns `-1.000` when `free_blocks_suitable > 0`, and otherwise returns
    `1 - (1 + free_pages / (1 << order)) / free_blocks_total` in
    `[0.000, 1.000]`, where `0` indicates lack of memory and `1` indicates
    external fragmentation.
  Both debugfs files require `CONFIG_DEBUG_FS` and `CONFIG_COMPACTION`, and
  `/sys/kernel/debug` is mode `0700` on bare-metal hosts without root. Because
  both functions depend only on `fill_contig_page_info()` over the zone's free
  order counts, `kmon` can read `/sys/kernel/debug/extfrag/{unusable_index,
  extfrag_index}` where accessible or compute the exact same per-zone formulas
  directly from `/proc/buddyinfo` snapshots without debugfs access. On exit,
  emit trough and peak summaries (`buddyinfo_free_bytes_min`,
  `buddyinfo_high_order_free_bytes_min`, peak `unusable_index`, and worst
  `extfrag_index` per order) for `kresults` to render.
- Event-driven external fragmentation and compaction tracing: legacy `kdevops`
  (`playbooks/roles/monitoring/files/fragmentation_tracker.py`) traced
  fallback allocations with BCC Python and a placeholder
  `get_fragmentation_estimate()`. Port that to a CO-RE libbpf monitor in
  `ebpf-syscall` attaching to `kmem:mm_page_alloc_extfrag`
  (`include/trace/events/kmem.h`: `alloc_order`, `fallback_order`,
  `alloc_migratetype`, `fallback_migratetype`, and `change_ownership` to
  distinguish partial steals from whole-pageblock claims) and
  `compaction:mm_compaction_{begin,end,migratepages,try_to_compact_pages}`
  (`include/trace/events/compaction.h`), paired with the kernel
  `unusable_index` and `extfrag_index` snapshots above.

### TLB geometry and cost analysis

`kmon perf_stat` already records `dTLB-{loads,load-misses,stores,store-misses}`,
`iTLB-{loads,load-misses}`, their miss percentages, and ARMv8 PMUv3
`l2d_tlb`, `l2d_tlb_refill`, `dtlb_walk`, and `itlb_walk` counts where
exposed. Following Mel Gorman's TLB analysis
([LWN 379748](https://lwn.net/Articles/379748/)), three pieces remain open:

- Static TLB geometry and reach (`machine.tlb`): `krecords` captures CPU
  cache sizes (`machine.caches`) but no TLB topology. Capture L1 iTLB,
  L1 dTLB, and L2 STLB entry counts, associativity, and supported page
  sizes (4 KiB, 2 MiB, 1 GiB) on x86 via `cpuid` (leaves `0x02`/`0x18` on
  Intel, `0x80000005`/`0x80000006`/`0x80000019` on AMD, or `x86info -c`),
  so `kresults` can compute TLB reach per page size and compare it against
  the run's peak memory and resident THP/mTHP footprint.
- Page-table walk cycle cost and per-page-size walks: extend `kmon
  perf_stat` with architecture-specific PMU events where exposed under
  `/sys/bus/event_source/devices/*/events/`, specifically x86 walk cycles
  (`dtlb_load_misses.walk_active`, `dtlb_store_misses.walk_active`,
  `itlb_misses.walk_active`), STLB hit versus walk splits, and
  per-page-size walk counts (`walk_completed_{4k,2m_4m,1g}`), so reports
  can express TLB cost as a share of total CPU cycles rather than raw miss
  counts alone.
- TLB shootdowns: track `/proc/vmstat` `nr_tlb_remote_flush` and
  `nr_tlb_remote_flush_received` (or `/proc/interrupts` `TLB` deltas on
  x86) in `kmon vmstat` so THP collapse, compaction, and `munmap`
  shootdown overhead is visible beside hardware TLB misses.
