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
