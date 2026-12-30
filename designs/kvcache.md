<!-- SPDX-License-Identifier: copyleft-next-0.3.1 -->

# kvcache suite

`tasks/kvcache/start` replays recorded agent sessions against vLLM with
kvcache-bench, and `tasks/kvcache/record` writes the record.
`docs/tasks/kvcache.rst` shows their use. This page holds the decisions
behind the units, the files of a sample and the metrics.

## 1. Server units

- systemd runs vLLM, not a task. `vllm@.service` of knix's `vllm`
  package takes a configuration as its instance, `tasks/vllm/install`
  links the units once, and `tasks/vllm/config` copies each
  configuration to where the unit reads it. A replay then needs the
  server only by a unit's name.
- `vllm-ready@.service` waits for the server's `/health`. It is a unit
  of its own, bound to the server, since systemd lets an
  `ExecStartPost=` of the server run to its end after the server has
  died. It retries for a day: the first start downloads the model.
- The server listens on 8200 and LMCache's server on 8201. On the first
  host 8000, vLLM's default, belonged to another service, and the
  readiness check polled that service until its retries ran out.
- `Restart=no` is written out. A server that came back would answer the
  rest of a replay from an empty cache, and the sample would look like
  a slow kernel.
- The unit starts in its cache directory and removes `l2` there first.
  A configuration names a tier on disk as the relative path `l2`, so
  the tier lies beside the models, and a start finds it as empty as the
  server's memory.
- `IOAccounting=yes` is set in the unit, since `tasks/kvcache/start`
  reads the server's cgroup. It gives an `io.stat` only where root has
  delegated the `io` controller to the developer's manager, which
  systemd does not do by default (`docs/getting-started/requirements.rst`).
  Without it the cgroup has `io.pressure` alone, and a record's
  `server.io` holds only the stalled seconds.
- What the wrapper of `vllm` sets in the server's environment, and why,
  is in `designs/nix.md`, section 4.

## 2. Replay unit

- `tasks/vllm/start` starts `vllm-ready@INSTANCE.service`, which starts
  the server and returns once the server answers, so no task polls.
  `tasks/kvcache/prepare` captures the machine and device facts outside
  the replay unit's user namespace, and `tasks/kvcache/start` then runs
  kvcache-bench in a transient unit of `tasks/systemd/run`.
- Each sample gets a server that has answered nothing. The `kvcache-sample`
  workflow stops the server after the record is written. A server that
  stays up keeps its prefix cache and LMCache's entries, and the next
  replay would measure a warm cache.
- A unit whose required dependency fails runs no command and leaves no
  `unit: EXIT_CODE=` line, so `tasks/systemd/run` fails and
  `tasks/kvcache/record` refuses to write an earlier run's sample.
- `tasks/kvcache/record` fails where the unit's kernel is not of the
  tree's release. The record names the tree's commit, and nothing else
  ties the two.
- A host that stays on its distribution's kernel gives a tree as
  `designs/suites.md`, section 4, says.
- The `kvcache` workflow runs every configuration in a pass before the
  next pass runs any again, as the passes of a series do. Drift over a
  run of hours is then not counted for one configuration. The
  configurations share the server's port, so a sample stops the server
  before it starts and as it ends.

## 3. Sample files

`tasks/kvcache/prepare` runs before the replay unit and `tasks/kvcache/start`
collects the server's state at the end of the replay. They keep in the
sample's directory what kvcache-bench does not write, and each file is
there for one argument of krecord:

- `machine/` holds `cpuinfo`, `meminfo`, `arch`, what `lscpu` prints,
  the governors, `memory` (base page size and kernel MM settings from
  `tasks/krecords/files/memory`), and `nvidia-smi --query --xml-format`
  where the machine has the driver. `machine/tools` names the build of
  kvcache-bench and
  of vllm, plus any monitor that started. No `PATH` holds vllm, so
  `tasks/kvcache/prepare` takes its path from the `ExecStart=` of the
  server's unit. That build is LMCache's too, since LMCache is in vLLM's
  Python environment.
- `server/` holds the counters the kernel kept of the server's unit, and
  the replay unit's own counters come from the `unit:` lines that
  `tasks/systemd/run` prints. `tasks/kvcache/start` reads the server's
  while the server still runs: a stopped unit has no cgroup.
- `job.yaml` is the file the server read, found from its `ExecStart=`.
  It is not the tree's file where the host has a `host.yaml`.
- `environment` holds the `KVBENCH_` variables the replay ran with.
  krecord reads the variables it records from its own environment, and
  the record task hands them to krecord.
- `device/`, `disk`, `stat.before` and `stat.after` exist where the
  server's working directory has an `l2`. `tasks/kvcache/prepare` finds
  the device under that directory with `findmnt` and sysfs, and fails
  where the file system is on no partition of one device.
  `tasks/krecords/files/device` writes what the device is, as it does
  for fio.
- `dmon` and `compute-apps` come from `nvidia-smi` (section 4).

## 4. GPU monitor unit

- `nvidia-smi dmon` prints a line a second for as long as it runs, so
  it runs beside the replay. It is `nvidia-smi-dmon@.service`, a unit
  whose instance is the name of the replay's unit. No helper starts it
  with `&`: a process that no unit names is shown by nothing, stopped
  by nothing, and its output belongs to no one (`designs/tasks.md`,
  U9).
- The unit has `BindsTo=` and `After=` the replay's unit, and the
  replay's unit `Wants=` it. systemd starts it as the replay's process
  starts and stops it as that process ends. With a stand-in for
  nvidia-smi the unit was inactive during `ExecStartPre=`, active
  beside the process and inactive when `ExecStopPost=` ran.
- `Wants=` and the two `ConditionPathExists=` let a machine without the
  driver replay all the same. The condition skips the unit, where a
  start of a missing program would leave a failed unit behind.
- Its lines go to a file directly under the runtime directory while it
  runs, and its `ExecStopPost=` moves that file to `dmon` of the sample
  once the unit stops. `RuntimeDirectory=` with a file below it failed
  with status 209: the manager opens the standard output before it makes
  the directory.
- nvidia-smi comes with the driver the kernel has loaded. No shell of
  Nix can hold one that matches, so the unit names the distribution's
  directory and NixOS's in `ExecSearchPath=`, and `prepare` and `start`
  add the same two to `PATH` for their one call each.
- `tasks/kvcache/install` links the unit for a developer, and
  `nix/guest/kvcache.nix` gives a guest the same file.

## 4b. Monitors of the kernel

- `kvcache-sample` takes `monitor`, as `fio-sample` does
  (`designs/guests.md`, from "A monitor is named in `monitor`"), and
  expands the names into `Requires=` and `After=` properties on
  `tasks/systemd/run` with `tasks/systemd/instances`. `tasks/kvcache/install`
  links the units in `units/monitors` once for the developer:
  a host's manager is the developer's, which gives a unit no capability,
  so the monitor there carries file capabilities set once by root.
  The units omit `NoNewPrivileges=`, seccomp filters and a bounding set
  so the same unit files work both in a guest and on bare metal.
- A monitor attaches once the server answers, and not while it loads
  the model. `tasks/vllm/start` waits for `vllm-ready@`, and
  `tasks/kvcache/prepare` writes the runtime directory the monitors read
  before `tasks/systemd/run` starts the replay.
- `nvme_tp_monitor` watches the device under the server's cache.
  `prepare` writes `disk` in the runtime directory where there is one,
  and the unit has `ConditionPathExists=` on it: a condition that does
  not hold skips the unit and still satisfies `Requires=`, so one
  `--monitor` serves every configuration of a pass.
- `iouring_monitor` counts every process's requests, not the server's
  alone.
- `nvme_smart_log` on a host is root's copy of nvme with
  `cap_sys_admin` for the log and `cap_dac_read_search` to open the
  device, which is of the group `disk`. From a user's manager in a
  guest the copy read the log with both and not with the first alone.
  The same copy formats a device for whoever may run it.
- With stand-ins for the server and the replay in a guest, the monitors
  were started 0.2 s after the server answered, the replay 1 ms after
  the last of them, and they stopped after it. From a user's manager
  there, root's copies with `cap_bpf,cap_perfmon` and, for
  `nvme_tp_monitor`, `cap_sys_admin` attached and counted. No replay
  against vLLM has run with a monitor, and none on arm64.

## 5. Metrics

`tasks/kvcache/record` builds the metrics from four files, each with a
jq program of `tasks/kvcache/files/`:

- `metrics.jq` reads kvcache-bench's `summary.json`. The replay's own
  times come first. `prefix_cache_hit_ratio` and the `server_` means
  come from vLLM's counters, which kvcache-bench reads before and after
  the replay. The `lmcache_` metrics come from LMCache's server. Its
  counters are matched by the start of their name, since the name ends
  in a unit that a release may change. A counter that did not move
  gives no metric.
- `dmon.jq` reads the monitor's lines. `gpu_energy` is the sum of the
  watts of each second, and `completion_tokens_per_joule` divides the
  replay's tokens by it.
- `compute-apps.jq` sums the GPU memory of the server's processes. A
  cgroup counts none of it, so the PIDs of the server's `cgroup.procs`
  pick the lines of `nvidia-smi --query-compute-apps`.
- `stat.jq` takes the difference of the device's `stat` around the
  replay. The counters are the device's, so they include every process
  of the machine.

`sessions_failed` also counts a session that the model's window cut
short. kvcache-bench tells the two apart in `failures.json`.

## 6. Configurations

- `prefix` is vLLM's own prefix cache, the base that `lmcache` and
  `lmcache-fs` are read against. `lmcache-fs` gives LMCache 4 GiB of
  memory, less than one long session holds, so that entries reach the
  files under `l2`, which it opens with `O_DIRECT`.
- The model, Qwen3-14B, has a native window of 40960 tokens and is
  served at 131072 with YaRN (`factor: 4.0`, base 32768).
  Qwen2.5-0.5B-Instruct stopped six of the eight sessions of
  `swebench-realistic` at its 32768 tokens, between their turns 17 and
  36, so a replay measured only short prompts, where a KV cache saves
  least.
- The model's KV cache takes 90 KiB a token, so `lmcache` gives
  LMCache 32 GiB of memory to hold a few sessions.
- What only a host can say goes in `~/.config/vllm/host.yaml`, which
  `tasks/vllm/config` appends to each configuration. On a machine
  whose GPU shares the processor's memory, vLLM's default share of 0.85
  reserved 111 GiB of 128 and the host stopped answering. With
  `gpu-memory-utilization: 0.3` the same machine gave the model 26.68
  GiB for the KV cache.
- vLLM asks LMCache only for the tokens its own prefix cache does not
  hold. With 26.68 GiB for the KV cache and two sessions at a time,
  vLLM evicted nothing a later turn needed: `lmcache_hit_ratio` was 0
  under `lmcache` and `lmcache-fs`, and the three configurations
  measured the same TTFT, 0.39 s, 0.43 s and 0.46 s at the median.
- A server's memory peak counts vLLM's own processes, 4.0 GiB under
  `prefix`, beside LMCache's memory: 36.7 GiB under `lmcache` with its
  32 GiB.

## 7. Open

- No run has made LMCache answer (section 6). vLLM's KV cache has to
  be smaller than what the sessions replayed at a time hold, and no
  smaller than one window of the model. `kv-cache-memory-bytes` sets
  it, and which size and how many workers do that is not measured.
- Under `lmcache-fs` the server's memory peaked at 16.4 GiB with 4 GiB
  for LMCache. What holds the other 8 GiB is not known.
- The monitor unit has not run on a machine with a GPU. Whether
  nvidia-smi writes each line to a file as it prints it, or loses its
  last lines when it is stopped, is not known. `gpu_energy`,
  `server_gpu_memory` and the device's counters have not run either.
- Root's part for the monitors on a host is on no page yet, since it
  has not run there: copies of the two monitors that
  `tasks/knix/build/ebpf-syscall` built, under
  `/usr/local/lib/ebpf-syscall/bin` with a `version` file beside `bin`
  that names the build, executable by one group, with the file
  capabilities of section 4b and links in `/usr/local/bin`, and a copy
  of nvme likewise. A member of
  the group reads every process's requests. blktrace reads debugfs,
  which root alone enters, so it stays a monitor of guests.
- `prepare` derives the device from the server's working directory. An
  option would say it, and no tool's word fits one yet.
- kvcache has no `passed` and no `perf` task, which fio has.
- Why the first model served without `LD_LIBRARY_PATH` and the second
  did not is not known (`designs/nix.md`, section 4).
- The kvcache family's 16G and eight processors are an estimate that
  no run has checked. On x86 the CPU build of vLLM 0.34.0 does not
  start without Triton's CPU backend, which nixpkgs does not package.
- Not done: other kernels than the vendor's, which need NVIDIA's
  modules built for them, and a guest with the GPU passed through,
  whose family and system exist and have never run with a GPU.
- Server phase percentiles: `kvcache-bench` currently scrapes only
  `_sum` and `_count` from vLLM's Prometheus `/metrics` endpoint, so
  `tasks/kvcache/files/metrics.jq` emits only `server_queue_mean`,
  `server_prefill_mean`, and `server_decode_mean`. Preserve the
  `vllm:request_{queue,prefill,decode}_time_seconds_bucket` deltas in
  `kvcache-bench` so `tasks/kvcache/record` can emit P50/P95/P99
  metrics and `krecord` histograms for the server phases to match
  client-side `ttft_*` and `latency_*`.
