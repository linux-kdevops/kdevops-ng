<!-- SPDX-License-Identifier: copyleft-next-0.3.1 -->

# Layers

kdevops-ng keeps each task to the plain commands a developer would type by
handing every other job to the layer built for it (`designs/principles.md`,
6). A review maps each line of a change to one of the eleven layers below
and asks that layer's boundary test. Where a line does another layer's
work, or two layers handle the same job, the line moves to the layer that
owns it or is deleted.

A developer can use any layer without the layers above it: a tool on its
own, a task by hand, a task wrapped in `tasks/systemd/run` for its resource
usage, a record task after it, or a workflow that orders them all.

## 1. Host tools

The host puts each tool on `PATH`.

- Owns: packages of the four distributions, the flake's pinned development
  shell (`designs/nix.md`), UAPI.9 user installs under `~/.local` via
  Makefiles (`monitors/Makefile`) or Nix packages (`nix/`, `vendor/knix`),
  and tools built from a developer's tree. Also owns the one-time setup
  commands that root runs by hand on a host, such as delegating the `io`
  cgroup controller, binding a device for passthrough, or setting file
  capabilities on a binary (previewed with `--dry-run`, never automated).
- Never does: fetch a tool or clone a tree inside a task, run `sudo` from
  a task or a workflow, or configure a guest.
- Tools: `apt`, `dnf`, `make`, [Nix], and the packages of `nix/` and
  `vendor/knix`.
- Interface: takes the package lists and one-time commands of `docs/`;
  hands every layer below a program name on `PATH`.
- Boundary test: does this step put a program on `PATH`, or need root once
  on the host?

## 2. Kernel configuration

`vendor/kfragments` holds reusable `.config` fragments, and profiles group
them by `MAINTAINERS` entry or suite.

- Owns: individual `CONFIG_` symbols in `vendor/kfragments`, including any
  `builtin/` override, and the fragment lists under
  `tasks/kernel/files/profiles`.
- Never does: toggle a `CONFIG_` symbol in a task or a workflow, or expose
  an `--enable` option on `tasks/kernel/merge_config`.
- Tools: `kfragments` and kbuild's `scripts/kconfig/merge_config.sh`,
  driven by `tasks/kernel/merge_config` and `tasks/kernel/kconfig`.
- Interface: takes a `--profile` name (`+`-joined profile names) or a make
  `--target`; hands kbuild `build/.config`, `build/.config.name` and
  `build/.config.fragments`.
- Boundary test: is this option a kernel configuration symbol that a
  fragment in `vendor/kfragments` can state?

## 3. Provisioning

Provisioning makes a guest exist before it boots.

- Owns: processors, memory, block and network devices, PCI passthrough,
  virtiofs shares, the kernel and initrd paths a guest boots, kernel
  command-line arguments, and the guest's vsock address.
- Never does: install packages or write files inside a disk image (layer
  4), or start and stop the guest (layer 8).
- Tools: [qemu-system-generator]'s `.qemu` files and systemd drop-ins
  under `~/.config/qemu/systemd`, written by `tasks/qemu-system` and
  `tasks/knix/machine`.
- Interface: takes a machine name, a family, a Linux tree and a disk or
  closure; hands the developer's service manager
  `qemu-system@NAME.service` and its `virtiofsd` companion units.
- Boundary test: is this setting true of the machine before it has ever
  booted?

## 4. Machine system state

Machine system state declares what is inside a guest's root file system.

- Owns: distribution packages, declarative files that [systemd] applies at
  boot (`sysctl.d`, `sysusers.d`, `tmpfiles.d`, `modules-load.d`,
  `udev/rules.d`, unit files, drop-ins and `/dev/null` mask links), the
  build of a suite inside the image, and root's authorized key and home
  mount (`designs/guests.md`).
- Never does: patch a booted guest at run time (for example, writing udev
  rules or linking unit files on each test run), name a machine (layer 3,
  via `systemd.hostname=%i`), or run a test (layer 9).
- Tools: on NixOS, `tasks/knix/files`, `tasks/nix/files` and
  `vendor/knix` modules built into a closure; on Debian, Fedora and
  Ubuntu, [libguestfs]'s `virt-customize` as the offline transport that
  applies `tasks/libguestfs/files/profiles` and uploads systemd's files
  into a stopped qcow2 layer.
- Interface: takes a base cloud image or flake, a profile and optional
  trees; hands layer 3 a bootable disk layer or Nix closure.
- Boundary test: would this state still hold after the disk or closure is
  booted by another machine?

## 5. Tools and tasks

A tool does the work; a task binds one tool to one goal
(`designs/tasks.md`).

- Owns: standalone first-party tools when no upstream tool exists and a
  shell one-liner is not enough (such as `monitors/kmon`, in the language
  fit for the job with its own tests and linters), and one thin Bash
  executable under `tasks/` per developer goal, its `##` usage header,
  options named 1:1 after the tool's own long options, operands or
  `docs/terms.rst` (I1), the project's settings for that tool, atomic
  rename-last outputs where a file is written in steps (T6), and judging
  from the tool's output whether the tool ran (U7). Not every tool needs
  a task. When a tool has an option for its working directory, as
  `make --directory` or `git -C`, the task passes that option instead of
  `cd`.
- Never does: source a file, call another task, hide lifecycle logic in
  executable `before`/`after` scripts under `tasks/*/files/` (T7),
  redirect its own transcript into a private log file, loop over work
  items, retry, sleep, poll, branch on an input or on another task's
  output to choose how to work (layer 11), link or manage runtime
  dependencies of units by hand (layers 4, 7 and 9), measure time or
  resources (layer 7), or assemble records and compute record paths
  (layer 10).
- Tools: `bash` and the single tool the task wraps.
- Interface: takes `--option VALUE`, optional arguments after `--` (I4),
  and the tool's documented environment variables (I2); hands `name=value`
  facts on standard output (O1), output files, and exit status 0 when the
  tool ran, 2 on bad usage, or the tool's failure status when the tool
  could not run.
- Boundary test: would a developer type this command line for one goal,
  with nothing left to decide?

## 6. Transcript

The transcript lets a developer repeat a run from its log alone
(`designs/output.md`).

- Owns: every command a task runs after `PS4='$ ' && set -o xtrace`, with
  long options and `--verbose` on every command that creates, moves or
  removes a file.
- Never does: hide tool invocations behind a shell function or an opaque
  executable that silences standard error, or store bulk tool output in
  the service manager's journal where fast output drops lines.
- Tools: Bash's `xtrace`.
- Interface: takes the commands below `set -o xtrace` in layer 5; hands
  the developer command lines that can be pasted into a shell.
- Boundary test: pasted into a shell, does the logged line do what the
  task did?

## 7. Task unit

`tasks/systemd/run` wraps any plain task from outside in a transient unit
(`designs/units.md`).

- Owns: the transient unit's sandbox (`ProtectHome=read-only`,
  `ReadWritePaths=`, and `PrivateUsers=yes` under the developer's service
  manager), clean environment (`PATH`, `HOME`, `LC_ALL=C.UTF-8` plus
  explicit `--setenv=`), signal forwarding that stops the unit on
  interrupt, direct `append:` capture of `stdout` and `stderr` to files,
  dependency properties (`Requires=`, `Wants=`, `After=`, `Slice=`,
  `RuntimeDirectory=`), and the `ExecStopPost=` command that prints the
  cgroup's resource counters (CPU utilization, memory peak, faults, OOM
  events, I/O bytes and operations), kernel facts, timestamps and exit
  codes as `unit:` lines.
- Never does: live inside another task, decide whether a task runs (layer
  11), or format a record (layer 10).
- Tools: `systemd-run`, `systemctl`.
- Interface: takes `--directory DIR`, `systemd-run` options, and `-- TASK
  [ARGUMENT...]`; hands `DIR/stdout`, `DIR/stderr` with `unit:` lines, and
  the task's exit status.
- Boundary test: is this property part of isolating, ordering or measuring
  a task's execution, the same whatever tool runs inside?

## 8. Machine lifecycle

The developer's service manager starts, stops and resets guests.

- Owns: starting and stopping `qemu-system@NAME.service` and its
  `virtiofsd` sockets, powering a guest off over SSH and then QMP,
  `-no-reboot` with `panic=-1` so a kernel crash ends or resets cleanly,
  and writing the guest's serial output to `console.log`.
- Never does: poll for boot completion (layer 11 repeats `is-active`), or
  run commands inside the guest (layers 9 and 11).
- Tools: `systemctl --user` and `journalctl --user`, wrapped one command
  per task under `tasks/qemu-system`.
- Interface: takes `--machine NAME` (or `--host NAME` for `is-active`);
  hands a running guest reachable over SSH and vsock, and `console.log` in
  `~/.local/state/qemu-system/NAME/`.
- Boundary test: does this command act on the QEMU process rather than on
  what runs inside the guest?

## 9. Service and suite units in the machine

The service manager of the machine under test runs test suites, daemons
and companion monitors (`designs/suites.md`, `designs/units.md` 7).

- Owns: installed unit templates for suites (`blktests@.service`,
  `fstests-group@.service`, `fstests-test@.service`, `pynfs@.service`),
  long-lived daemons and their readiness units, companion monitors under
  `units/monitors/` (`Type=notify` or `oneshot` with `RemainAfterExit=yes`,
  `PartOf=%i.service`, `Before=%i.service`, `StopWhenUnneeded=yes`,
  `ConditionPathExists=`), developer support units under `units/user/`,
  cgroup resource accounting (CPU, memory, I/O), together with
  `OOMPolicy=`, `TimeoutStopSec=`, `SuccessExitStatus=`, `EnvironmentFile=`
  from `/etc/SUITE/environment`, machine fact capture (`ExecStartPre=`),
  and `.done` markers (`ExecStopPost=`).
- Never does: start background processes with `&` in a shell command, poll
  readiness in a task when a `Type=notify` or readiness unit can order it,
  decide a regression verdict (layer 10), or retry a cut run (layer 11).
- Tools: unit files installed by layer 1 or layer 4, driven by single
  `systemctl` tasks (`tasks/SUITE/start`).
- Interface: takes a unit instance and `/etc/SUITE/environment` or a
  runtime `EnvironmentFile=`; hands output files, monitor captures and
  `.done` markers in the results or unit directory.
- Boundary test: must the unit outlive one command, wait on or notify
  readiness, run beside another unit, or belong to the machine's own
  service manager?

## 10. Records

[kresults] writes, queries, validates and renders records.

- Owns: the JSON schema and directory layout of `~/.local/state/krecords`,
  slug and path rules, parsing of suite results, serial consoles, monitor
  summaries and `unit:` lines, reduction of metrics and histograms,
  definition of matching baselines (`--find`) and verdict changes
  (`--turned`), committing changed record directories (`krecord changed`,
  `krecord commit`), and HTML rendering (`krender`).
- Never does: execute a build or a test, or leak record path rules and
  multi-stage metric reduction programs into tasks (R2).
- Tools: `krecord` and `krender`.
- Interface: takes raw files left by layers 5, 7 and 9 (`--unit`,
  `--results`, `--console`, `build/.config`) through thin record tasks
  (`tasks/krecords/run`, `tasks/kernel/record`, `tasks/SUITE/record`);
  hands validated JSON records, `found=` / `introduced=` / `fixed=` facts,
  and static HTML pages.
- Boundary test: does this logic decide how a record is named, reduced
  from raw tool output, compared against a baseline, or rendered?

## 11. Workflow engine

The workflow engine owns all control flow and placement
(`designs/workflows.md`, `designs/machines.md`).

- Owns: ordering steps, composing child workflows, defaults, conditions
  (`preconditions`), loops (`foreach`), concurrency limits, retry and
  resume loops (`repeat_policy`), confirm passes on tests that changed
  verdict, base reuse checks, exit cleanup (`handler_on`), and placing a
  step on an inventory machine (`nodes`).
- Never does: inline raw shell commands or tool flags in a workflow step
  (W1: every step runs a task or a child workflow), or parse tool output
  directly instead of reading `name=value` facts through
  `engines/dagu/facts`.
- Tools: [Dagu] under `engines/dagu/dags`; replaceable by any other engine
  (principle 7).
- Interface: takes workflow inputs from the developer; hands `--option
  VALUE` arguments to tasks (and `tasks/systemd/run` around measured
  tasks), reads their exit statuses and `name=value` facts.
- Boundary test: is this line a decision about whether, when, where, or
  how many times a task runs?

## 12. Verification and documentation

Two cross-cutting planes guard and explain all eleven layers:

- Verification and quality gates (`scripts/`, `tests/`,
  `flake.nix#checks`): mechanical checks (`check-style.sh`, `check.py`,
  `check-prose.py`, `check-profiles.sh`, `pytest`, `doc8`, `ruff`,
  `pyright`, `nixfmt`, `cc -fsyntax-only`, `nix flake check`) enforce
  layer and style boundaries automatically. Local-only `pre-commit` hooks
  (`.pre-commit-config.yaml`, `language: system`) gate every commit by a
  human or an LLM on staged files only.
- Documentation and design (`docs/`, `designs/`, `AGENTS.md`): `docs/` is
  for human readers, kept direct, concise and non-verbose, checked by the
  `writing` skill, `check-prose.py`, `doc8` and `sphinx-build`.
  `designs/` is for LLMs and contributors, holding strict architectural
  contracts, layer rules and open decisions.

## 13. Ownership by concern

Each cross-cutting concern belongs to one layer:

| Concern | Layer |
| --- | --- |
| Packages, Nix pins, UAPI.9 Makefiles, root setup | 1. Host tools |
| Kernel `.config` symbols and subsystem profiles | 2. Kernel configuration |
| Guest CPUs, memory, devices, drop-ins and vsock | 3. Provisioning |
| Guest packages, udev, sysctls, builds and units | 4. Machine system state |
| Standalone tools and thin tasks (T7) | 5. Tools and tasks |
| Reproducing a run by pasting logged commands | 6. Transcript |
| Task sandbox, output files and cgroup metrics | 7. Task unit |
| Starting, stopping and resetting a guest | 8. Machine lifecycle |
| Suites, daemons, dev servers and monitors | 9. Service and suite units |
| Record schema, layout paths and comparison | 10. Records |
| Step order, loops, retries and placement | 11. Workflow engine |
| Style, layer guards, linters and tests | 12. Verification |
| Human reference (`docs/`) and `designs/` | 12. Documentation |

[Dagu]: https://github.com/dagucloud/dagu
[kresults]: https://github.com/linux-kdevops/kresults
[libguestfs]: https://libguestfs.org
[Nix]: https://nixos.org
[qemu-system-generator]: https://github.com/linux-kdevops/qemu-system-generator
[systemd]: https://systemd.io
