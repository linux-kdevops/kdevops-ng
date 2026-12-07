<!-- SPDX-License-Identifier: copyleft-next-0.3.1 -->

# kvcache suite

`tasks/kvcache/start` replays recorded agent sessions against vLLM with
kvcache-bench, and `tasks/kvcache/record` writes the record.
`docs/tasks/kvcache.rst` shows their use. This page holds the decisions
behind the units, the files of a sample and the metrics.

## 1. Server units

- systemd runs vLLM, not a task. `vllm@.service` of knix's `vllm`
  package takes a configuration as its instance, `tasks/vllm/install`
  links the unit once, and `tasks/vllm/config` writes the configuration
  where the unit reads it. A replay then needs the server only by a
  unit's name.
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
  `designs/suites.md`, section 3, says.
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
  the governors, and `nvidia-smi --query --xml-format` where the machine
  has the driver. `machine/tools` names the build of kvcache-bench and
  of vllm. No `PATH` holds vllm, so `tasks/kvcache/prepare` takes its
  path from the `ExecStart=` of the server's unit. That build is
  LMCache's too, since LMCache is in vLLM's Python environment.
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
- The model, Qwen3-4B-Instruct-2507, has a window of 262144 tokens and
  is served with 131072. Qwen2.5-0.5B-Instruct stopped six of the eight
  sessions of `swebench-realistic` at its 32768 tokens, between their
  turns 17 and 36, so a replay measured only short prompts, where a KV
  cache saves least.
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
- No replay traces the server's system calls or the device's commands.
  The monitors of SamsungDS/ebpf-syscall, `syscall_monitor`,
  `iouring_monitor` and `nvme_tp_monitor`, write a JSON line for each
  event and build with Nix on x86. They need `CAP_BPF` and
  `CAP_PERFMON`, which a developer's manager cannot give a unit. Three
  grants were weighed, and none has run:
  - File capabilities on root's copy of each monitor, executable by one
    group. `Documentation/admin-guide/perf-security.rst` of the kernel
    describes this for perf. The monitors then run as a developer's
    units bound to the replay, as `nvidia-smi-dmon@.service` does. A
    member of the group reads every process's system calls.
  - Units of the system manager and a polkit rule for their names.
    systemd hands polkit the unit and the verb, so the grant is the
    commands root wrote. A developer's unit cannot depend on them, so
    tasks would have to start and stop them.
  - `PrivateBPF=` with the `BPFDelegate` settings, from systemd 258 and
    Linux 6.9, hands a unit in a user namespace a BPF token. They are
    settings of the system manager, made for containers. Whether a
    token lets a program attach to a tracepoint was not checked. The
    first host runs systemd 255.
  blktrace reads its events from debugfs, which root alone enters, so
  on a host it needs more than the monitors do. In a guest the replay's
  unit is root's and blktrace needs no grant.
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
