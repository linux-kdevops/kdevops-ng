<!-- SPDX-License-Identifier: copyleft-next-0.3.1 -->

# Systemd unit of a task

A task is plain commands. The systemd unit that measures a task is one
command line, the same for every task, and it wraps the task from
outside. The record is a task of its own that runs afterwards. Every
task follows this design. `designs/tasks.md` holds the rules in their
short form.

## 1. Layers

Each layer does one thing, and a developer can use a layer without the
layers above it.

- A task runs its tool. It starts no unit and writes no record.
- `tasks/systemd/run` runs any task as a transient unit. The unit gives
  the resource usage of the task.
- A record task writes the record of a task that ran in a unit:
  `tasks/krecords/run` for a build, `tasks/kernel/record` for a check
  of `tasks/kernel`, and `tasks/fio/record` for a job of fio
  (section 6).
- An engine decides which machine runs a step (section 7).

A developer who only wants a `.config` types the task. A developer who
wants the resource usage puts `tasks/systemd/run` in front of the task. A
workflow runs the task, the unit and the record task.

```text
tasks/kernel/kconfig --directory ~/linux --target tinyconfig

tasks/systemd/run --directory ~/linux/build/logs/kernel-kconfig \
    --property=ReadWritePaths=$HOME/linux/build -- \
    tasks/kernel/kconfig --directory ~/linux --target tinyconfig

tasks/krecords/run --directory ~/linux \
    --unit ~/linux/build/logs/kernel-kconfig -- \
    --command 'make {configuration}' --config build/.config \
    --configuration tinyconfig
```

krecord replaces `{configuration}` with the value of `--configuration`,
so the record above is `make/tinyconfig.json`.

### Forms of a run

The same task runs in each of these forms, and takes the same options
in each:

- By hand: `tasks/kernel/build --directory DIR`. No unit and no
  record.
- By hand, measured: `tasks/systemd/run --directory LOGS --` before the
  same command. The unit belongs to the developer's service manager,
  and `tasks/krecords/run` after it writes the record.
- A step on the controller: those two commands, a step each.
- A step on a node: the same command line, with `nodes`. In a guest
  the step runs as root, so the unit of a `tasks/systemd/run` there
  belongs to the machine's system manager. `fio-sample` runs
  `tasks/fio/start` this way, and `tasks/fio/record` on the controller
  writes the record.

A suite whose unit is a file of the machine's disk has three more forms
(section 7):

- A step on a node: `tasks/blktests/start --host .host --group GROUP`.
  The unit is the machine's, and `tasks/blktests/record` on the
  controller writes the record.
- By hand, from the host to a guest:
  `tasks/blktests/start --host NAME --group GROUP`. The unit and the
  record are those of a step on a node.
- By hand, in the machine: `tasks/blktests/check --group GROUP`. No
  unit and no record.

Section 7 says which tasks take `--host`.

## 2. Task form

A task is self-contained. It sources no file. What it needs is in its
own text, or in a data file beside it, as the profiles of
`merge_config`. A machine that sees the checkout can run the task, and
nothing is cloned or copied there (principle 2). An engine does not send
a task's text to a machine (section 7).

`tasks/kernel/kconfig` is the model:

- The header, the lines that start with `##`, holds the usage line and an
  example.
- One `if` checks the form of the arguments. Any other form, `--help`
  included, prints the header on the standard error and exits with
  status 2.
- The options become named variables, `shift` drops them, and `"$@"` is
  then what follows `--`. The tool gets those arguments as they are (I4).
- `PS4='$ ' && set -o xtrace` prints each command before it runs, on the
  standard error. The facts a task prints on its standard output stay
  apart from the trace.
- The command is `make --directory="$directory" O=build "$target" "$@"`.
  make changes to the tree itself, so the task has no `cd`.

`kconfig` does not remove `build/.config` first. Removing it made
`olddefconfig` start from an empty configuration. A target that fails
leaves the old `.config`, and the task's exit status stops the workflow.

A task that runs a check or a suite judges its tool's status itself.
`tasks/blktests/check` succeeds where `check` exited 0 or 1, since 1
says that a test failed, which is a result (U7). Leaving the judgement
to the workflow is rejected. Bash exits with status 1 for an unset
variable too. Dagu gives a step with `nodes` the status 1 for any node
that failed. A workflow told that 1 is a result therefore mistook a
task that broke in a guest for a failed test, and the record step
wrote an earlier run's results again. The verdict of each test is in
blktests' results.

A check of `tasks/kernel` judges its tool by what the tool printed, so
the task keeps a copy of each stream. `{ TOOL 2>&1 >&3 | tee ERR >&2; }
3>&1 | tee OUT` copies both and keeps them apart, and the pipeline ends
only when both copies are whole. Two process substitutions were tried:
a bare `wait` in Bash 5.3 waits for the last one alone, and the files
were read empty. The task opens the two files, removes them and reads
them back as `/dev/fd/N`, since a name that `mktemp` makes would differ
in each run's transcript.

The exit status of such a task says whether its tool ran. The record
needs the tool's own exit status, which the task prints on its standard
error as `tool: EXIT_STATUS=N`. Without the line, a run of
`checkpatch.pl` that found an error was recorded as a pass.

No task runs another (T5), so each task that compiles carries make's
variables for a reproducible build itself. A check that passed other
flags than `tasks/kernel/build` would compile the tree again. A check
that compiles nothing, as `includecheck` or `htmldocs`, carries none.
The date of the build is assigned before make's line, since a `git`
that fails inside the line would leave the date empty and make would
take the time of the run.

A check's own trace line comes before its `tool:` line, so the line
starts a line even where the tool's last one has no newline. The
unit's stop command prints an empty line first for the same reason.

A task holds what every caller would otherwise repeat (T3).
`tasks/kernel/build` keeps the variables that
`Documentation/kbuild/reproducible-builds.rst` asks for.

The unit of `tasks/systemd/run` gets no `XDG_STATE_HOME`. A
`tasks/lorefetch/fetch` that took its maildir from the variable wrote
the mail under the home's default in a unit. `tasks/lorefetch/record`,
a plain step, looked under the caller's `XDG_STATE_HOME` and wrote no
record. Both tasks therefore take `--maildir`, as lorefetch and
`krecord lore` do, and the `lore` workflow names one path for the two.

## 3. Command line of the unit

`tasks/systemd/run --directory DIR [OPTION...] -- TASK [ARGUMENT...]`
builds one `systemd-run` command line for any task:

```text
systemd-run --user --unit=NAME --wait --collect --quiet --same-dir \
    --setenv=PATH --setenv=HOME --setenv=LC_ALL=C.UTF-8 \
    --property=StandardOutput=append:DIR/stdout \
    --property=StandardError=append:DIR/stderr \
    --property=ExecStopPost=... \
    --property=PrivateUsers=yes --property=ProtectHome=read-only \
    --property=ReadWritePaths=DIR OPTION... TASK ARGUMENT...
```

- `--user` names the developer's service manager. Where root runs the
  command, in a machine under test, the option is left out and the unit
  belongs to the system manager.
- The unit gets `PATH` and `HOME` of the caller's environment and
  nothing else. A unit of the system manager has no `HOME` of its own,
  and a task that names `~/.local/lib` failed without it. A caller
  writes each tool variable as an option of `systemd-run` before `--`,
  as `--setenv=LLVM=1`. The variable is then on the logged command
  line, and a variable left exported in a shell changes nothing.
- The unit sees every home read-only and may write the directory of
  `--directory` (principle 4): `ProtectHome=read-only` and
  `ReadWritePaths=DIR`. Under `--user`, `tasks/systemd/run` also sets
  `PrivateUsers=yes`.
  A user's manager makes no mount namespace without a user namespace
  (`systemd.exec(5)`, "Sandboxing"), and root in a machine under test
  keeps its capabilities. A probe that wrote in the tree failed with
  "Read-only file system". A probe that wrote in `build/` passed.
- `tasks/systemd/run` cannot know what a task writes, and a task holds
  no setting of a unit. The caller names each path as an option on the
  logged line (U4): a kernel step passes `ReadOnlyPaths=TREE`, for a
  tree outside a home, and `ReadWritePaths=TREE/build`. A step that
  leaves one out fails at the task's first write.
- A path in a property is absolute. The shell expands no `~` inside
  `--property=NAME=~/...`, and `systemd-run` expands no specifier in a
  property: it refuses `ReadWritePaths=%h/src` as "Invalid
  ReadWritePaths". A step that names a tree under the home in a
  property therefore writes `${HOME}` (`designs/workflows.md`, 2).
- `ProtectSystem=strict` is not set. A user cannot write the system's
  directories anyway, and the setting would take `/tmp` and `/var/tmp`
  from tools that keep scratch there. `ProtectHome=tmpfs` with the tree
  bound in would hide a toolchain that lives in the home.
- The unit gets no variable that says where a distribution keeps a
  library (U3). kbuild reads the Rust library's sources under the
  compiler's sysroot, and the flake's `rustc` has them there
  (`designs/nix.md`, 5), so no `RUST_LIB_SRC` is set in a shell or
  handed to a unit. A unit started from a shell that had the variable
  did not get it, and its kernel had no `CONFIG_RUST_IS_AVAILABLE`. A variable
  that is unset and handed on as `--setenv=RUST_LIB_SRC` is set empty,
  and the `?=` of `rust/Makefile` keeps an empty value.
- The unit's name is the task's path and the process ID of
  `tasks/systemd/run`, as `kernel-build-12345.service`, unless the
  caller gives `--unit=NAME`. `systemd-run --wait` leaves the unit
  active when a signal ends it, so `tasks/systemd/run` stops the unit
  by its name on `SIGINT`, `SIGTERM` and `SIGHUP`. A signal that
  arrives before the unit exists ends `systemd-run` instead. A drop-in under `kernel-build-.service.d`
  reaches every run of the task.
- `tasks/systemd/run` starts no unit that `--unit=NAME` names while
  that unit is still active. It waits for the unit with
  `systemctl start --wait`. A workflow that was cut off and runs again
  then waits for the run and starts no second one.
- A caller that joins a unit exits with the `EXIT_STATUS` of the unit's
  last lines. `systemctl start --wait` exits with status 1 for any
  failure, and with status 5 for a unit that ended before the call.
- `systemd-run --wait` exits with status 0 when a unit that the unit
  requires fails to start, and runs none of the unit's commands.
  `tasks/systemd/run` fails when `stderr` lacks `unit: EXIT_CODE=`.
- `tasks/systemd/run` waits for a unit that is stopping, and then
  starts it. A start job queued on the stopping unit would run the
  task a second time, and the unit's stop command still writes the
  last lines. It asks the manager for the state every tenth of a
  second: systemd has no call that waits for a unit to stop without
  stopping or starting it.
- A signal that comes before the unit is started ends the task, and
  no unit is started. The task refuses every spelling of `--unit` but
  `--unit=NAME`, as `-u NAME`: `systemd-run` takes the last name it
  is given, and the task acts on the first.
- The `sleep` that keeps the two `tail` commands alive runs under
  `setpriv --pdeathsig`, so the kernel ends it with its caller.

## 4. Output

The unit writes its standard output and standard error to `stdout` and
`stderr` in the directory that `--directory` names. A run that starts a
unit empties the two files first, and a caller that joins a unit leaves
them. `tasks/systemd/run` shows each file as it grows, `stdout` on its
own standard output and `stderr` on its standard error, so a caller
reads the output there and captures it as it likes.

- The files make the unit independent of its caller. A caller that was
  killed left its unit active, and a second caller of the same name saw
  every line and the unit's exit status.
- `tail --follow --pid` shows a file until a `sleep` ends, which
  `tasks/systemd/run` ends once the unit is done (`designs/output.md`,
  4). Of 30,001 lines of standard output and 30,000 of standard error
  printed fast, all reached both the caller and the files.
- `--pipe` is not used. It hands the unit the caller's streams, and all
  30,001 lines arrived. A unit whose caller is gone then writes to a
  closed pipe, so no later caller could wait for the unit.
  `systemd-run --host` also refuses `--pipe` for a remote machine.
- The journal drops lines. `systemd-run --verbose` shows the unit's
  journal, and 24,984 of 30,001 lines arrived.
- `StandardOutput=append:/proc/PID/fd/1` is not used. Where the caller's
  standard output is a regular file, the caller and the unit write at
  different offsets, and one overwrites the other's lines.

## 5. Resource usage

The kernel counts what a unit used in the files of the unit's cgroup,
and the cgroup is removed when the unit ends. A command has to read the
files while the unit stops.

That command is the unit's `ExecStopPost=`, and it is the same for every
task. It runs `/bin/sh`, and in it `sed`, `grep`, `uname`, `lscpu`,
`printenv` and `systemctl`, and it names no file of the checkout. The
shell is named by its path: systemd looks for a bare name in a path of
its own and not in the unit's `PATH`, and found no `sh` in a NixOS
guest, where `/bin/sh` is the one path of a shell that NixOS makes. It
prints each line on the unit's standard error after the mark `unit:`
and a space:

- the lines of `cpu.stat`, `cpu.pressure`, `memory.peak`,
  `memory.swap.peak`, `memory.pressure`, `memory.events`, `io.pressure`,
  `io.stat` and `pids.peak`, and the `pgmajfault` line of `memory.stat`,
  each as `FILE:LINE`;
- the machine: its arch and kernel release, the number and the model
  of its processors, its memory and what `lscpu` prints, each after
  `machine.`;
- the manager's `ExecStart`, `Environment` and the three timestamps of
  the main process, as `NAME=VALUE`;
- `EXIT_CODE` and `EXIT_STATUS`.

Without `pids.peak`, a record that krecord writes from the lines lacks
the peak of the unit's tasks.

The command is a shell string, which principle 5 allows as a last
resort. A script of the checkout is rejected: the service manager of
the machine opened the script by its path, so the unit failed on a
machine without the checkout. The `-` before the command ignores
its exit status: `grep` fails where a file is missing, as `io.stat` is
without the `io` controller.

The command prints `EXIT_CODE` and `EXIT_STATUS` with `printenv`, so
its line names neither variable with a dollar sign and escapes none. A
line that prints
them as `$$EXIT_CODE` loses the status across a reload of the manager:

- systemd reduces `$$` to one dollar sign as it runs the line, so the
  shell gets `$EXIT_CODE`.
- A manager that reloads while the unit runs reads the transient
  unit's file, where each dollar sign is written doubled. The shell
  then gets `$$EXIT_CODE`, its own process ID and the name.
- krecord treats such a run as stopped and writes no record.

A task that makes a machine reloads the manager, and a build that ran
beside such a task lost its record. With `printenv`, a unit that runs across a reload
leaves `EXIT_CODE=exited` and its status, as a unit without a reload
does.

`systemd-run` reports less by itself. Its summary holds the CPU time,
the memory peak, the swap peak and the bytes read and written. It lacks
the user and system CPU time, the stalled seconds of each controller,
the memory events and the major faults, which the records hold.

`--json` does not replace the summary. In systemd 262, `--json`
prints the unit's name and nothing else. Commit 1e44dfcca1f0 ("shared: add
generic tooling for retrieving unit status after completion") adds the
result to the JSON output, and no release contains it. Its fields are
those of the summary.

The specifier `%c`, the cgroup's path, is not expanded in a property that
`systemd-run` sets, so the command reads `/proc/self/cgroup`.

The stop command also prints `ConsistsOf` and `BoundBy`, the units with
`PartOf=` or `BindsTo=` this unit. `systemd-run --wait` returns as soon
as the unit itself ends, while those companion units are still running
their `ExecStop=` and `ExecStopPost=`, so `tasks/systemd/run` runs
`systemctl stop` on them before it exits.

## 6. Record

A record task runs after the unit ended and reads what the unit kept.
A developer who wants no record runs no record task, and a machine
under test needs no krecord.

`tasks/krecords/run` and `tasks/kernel/record` exit with the status of
the unit they file. A step that runs a build as a unit goes on where
the build failed, and the record step after it writes the record and
ends the workflow. A workflow that stopped at the build's own step left
no record of a build that did not compile.

`tasks/krecords/run --directory DIR --unit DIR -- ARGUMENT...` writes
the record of a build. It gives `krecord run` the kept `stderr` file as
`--unit` and as `--output-file`, and krecord's own arguments follow
`--`, the command first.

`krecord run --unit FILE` reads the marked lines of the file: the
times, the command line, the variables, the exit status and the
counters. It leaves the marked lines out of the recorded output, and
each line Bash traced of the task: a trace names the tree's path, and
every check of a series showed one line introduced and one fixed
against its base. It takes the machine from the marked lines too, so a
task that ran in a guest is recorded with the guest's processors and
memory. Where the file holds a `tool: EXIT_STATUS=N` line, the record
holds that status (section 2).

`tasks/kernel/record --directory DIR --check NAME --unit DIR` writes
the record of a check the same way.

- Each check has one file, `tasks/kernel/files/checks/NAME`, with the
  options krecord takes for that check's run, one option on each line.
  `tasks/kernel/found` asks the records with the same file, so neither
  task can ask for a run the other would not write (R7).
- What the check looked at follows `--` as krecord's own option,
  `--file` or `--range`. One `found` and one `record` then serve a
  check of a file, of a range and of the whole tree.
- `tasks/kernel/files/stdout` lists the checks whose record takes the
  standard output too.

`tasks/fio/record --directory DIR --unit DIR --machine NAME --job FILE
--shape HEX` writes the record of a job from the unit's directory, with
`krecord sample`.

- It reads fio's exit status, the kernel that ran and the cgroup's
  counters from the unit's last lines.
- It refuses a run whose kernel is not the tree's release, so a run on
  a machine that did not boot the kernel under test is not recorded as
  that kernel's.
- The record's command line names the device by the kernel's name. The
  unit's own line holds the link the developer gave, and the link of a
  real drive holds its serial number. The task's transcript names that
  link too, so `tasks/fio/record` leaves the transcript out of the
  recorded output.
- A job may run on a file, which has no queue and no counters. Its
  record is `fio/file/JOB.json` and names no device.

A suite's record task reads the suite's results, and no unit of
`tasks/systemd/run`: `tasks/blktests/record`, `tasks/fstests/record` and
`tasks/pynfs/record` run on the controller and take the machine's name
(section 7). `tasks/lorefetch/record` writes the series that a fetch
left in the maildir, with the query and the tools that
`tasks/lorefetch/fetch` kept in `build/logs/lorefetch-fetch/` of the
tree. `record` computes no query of its own from `MAINTAINERS`.

## 7. Placement by an engine

A task does not know which machine it runs on. The engine places a step
in one of three ways, and the command line of section 3 is the same in
each:

- On the machine the engine runs on.
- On a host, through a worker of the engine there.
- On a machine of the engine's inventory, over ssh.

A step that has `nodes` is the task's command line, as a step on the
controller is. Dagu sends that line over ssh and copies nothing. The
task is a file of the checkout, which a guest of the host sees at the
host's path, since it shares the developer's home. The image of the
machine holds what the task invokes, as a suite, its units and the
files they read, and holds no task:

```yaml
working_dir: ../../..
steps:
  - id: kernel_install
    run: tasks/kernel/install --directory ${directory}
    nodes:
      labels: machine=${machine}
```

Dagu resolves `working_dir` against the workflow's file on its own host and runs
the step on the node there, so a step on a node is written as one on
the controller is. Upstream Dagu starts such a step in the home of the
ssh user whatever the workflow says. The fork sends the directory the
workflow wrote, to the node the run is bound to
("Run a node's step in the workflow's working directory").

Dagu refuses a step that runs a task on a node inside a loop. The loop
over a machine's groups therefore runs a workflow of one step, which
declares `node: required`, and the step that runs it names the node:
`blktests-start`, `fstests-start`, `pynfs-start` and
`blktests-requirements-group`.

These steps run on the node of the machine: the start of a suite,
`tasks/blktests/requirements`, `tasks/fstests/requirements`,
`tasks/kernel/install`, `tasks/nvme/format`, and `tasks/fio/start` and
`tasks/fio/perf` in a unit of `tasks/systemd/run`. Each task runs as
root there.

A task whose work is a unit of the machine takes `--host NAME`, which
is systemd's own option. A developer on the host names the guest, as
`tasks/blktests/start --host blktests-loop --group loop`, and systemd
reaches it over ssh. A start that the engine placed in the machine
passes `--host .host`, and the inventory says which machine that is. A
task that runs commands runs where it is started and takes no
`--host`.

A step on the controller names a guest with `--host NAME` only for a
guest the controller made, which systemd reaches by its name:
`tasks/qemu-system/is-active --host NAME` waits there for a guest to
boot.

A task that sources a shared file cannot be placed in a guest. A start
that sourced a file which runs `git` failed in a guest with status 127.

A tree that a workflow names for a step on a node is written under
`${HOME}`, since a property of a unit takes an absolute path
(section 3). The path is the same in a guest, where the developer's
home is root's (`designs/guests.md`, 5).

### Suite in a machine under test

blktests, fstests and pynfs run as units of the machine's own disk
image. A transient unit that the host made in the guest had commands of
the checkout, so only a guest that mounts the checkout could run a
suite, and only the host could start it. An engine could not place the
step in the machine as it places any other.

A suite's files are at fixed paths in the machine, which its disk
holds. `tasks/libguestfs/SUITE` builds the suite and makes its users,
and `tasks/libguestfs/SUITE-setup` installs the other paths
(`designs/suites.md`, 2):

- `~/.local/lib/PKG`, the suite (`designs/guests.md`, 7 and 10).
- `/etc/SUITE`, the list of tools a record names and, where the suite
  has one, its config.
- `/usr/lib/SUITE`, the three files of `tasks/krecords/files`.
- The units that run the suite, and the units that make what its tests
  ask of the machine, in `/usr/lib/systemd/system`.
- `/var/lib/SUITE/KERNELRELEASE/results`, the results.

In a guest of the host, `/var/lib/SUITE` is a link to the machine's
state directory, `~/.local/state/qemu-system/MACHINE/SUITE`, which the
host shares, and the suite's record task reads the results there. Three
lines of `tmpfiles.d` make the directory, the link and the results
directory of the kernel that runs. The setup task writes them with the
home's path, since no specifier names the home a guest shares: `%h` is
`/root`.

The results directory has to be there before the unit starts. systemd
opens a unit's output files before it makes the unit's
`StateDirectory=` (`setup_output()` comes before
`setup_exec_directory()` in `src/core/exec-invoke.c`), so a unit cannot
keep its output in a directory it makes itself.

Each unit of a suite has the same parts:

- It is `Type=oneshot`, so a start of a run that is still running
  waits for that run.
- Its first `ExecStartPre=` removes what an earlier run of the same
  instance left.
- `/usr/lib/SUITE/facts` is an `ExecStartPre=` that keeps the machine's
  facts in `results/machine/`.
- `/etc/SUITE/tools` names a tool on each line, then the option that
  prints its version: `--version` where the line has none, and `none`
  for a tool that prints none. A name after `-` is left out where
  `PATH` lacks the tool. A tool's build is the commit its install
  left, or else its path in the Nix store, or else its package.
- `/usr/lib/SUITE/done` is the `ExecStopPost=` that writes `RUN.done`
  where the run ended having run. It writes the file under another
  name and renames it, since `tasks/blktests/resume` reads the file's
  presence as a run that ended.
- It writes `RUN.stdout` and `RUN.stderr` beside the results. RUN is
  the unit's instance, and for one test of pynfs the version and the
  test's code.

`SuccessExitStatus=1` of a unit of blktests or fstests holds for its
`ExecStartPre=` commands too (`service_sigchld_event()` in
`src/core/service.c`). A
`facts` that failed with status 1 let the suite run without
`machine/kernel`, and the record task then wrote nothing and gave no
reason. `facts` therefore fails with status 70. `tools` runs each tool
with `/dev/null` as its standard input: a tool that reads its input
consumed the rest of the list.

A start does not go through `tasks/systemd/run`. The unit is a file of
the disk, and for blktests the tests' own cgroups hold the tests'
resource usage.

A setting that differs by machine is a file of the machine,
`/etc/SUITE/environment`, which the unit reads as its
`EnvironmentFile=`. `suite-machine` writes it with
`tasks/libguestfs/write` in the overlay it makes. A variable is not an
option of the start task, since the manager would keep it for the next
run.

The tasks that read a run are on the host and take the tree or the
machine's name: `record`, `baseline`, `turned` and `version`, and
`resume` for blktests. `is-active` asks the machine's manager which of
the suite's units run, with `--host`.

The family's `shape` list names the setup task and the files it
uploads, so a change to one of them makes a machine again
(`designs/guests.md`, 9e).

### blktests

`blktests@GROUP.service` runs a group or one test, the instance, with
a test's slash escaped.

- The unit runs `check` on the fallback devices as an `ExecStartPre=`
  whose failure ends nothing, and then on the machine's devices as its
  `ExecStart=` (`designs/guests.md`, 13). `krecord blktests` reads
  `GROUP.stdout`, `GROUP.stderr` and `GROUP.done`.
- The unit reads blktests' own variables, as `NVMET_TRTYPES`, from
  `/etc/blktests/environment`, and starts without the file. With
  `NVMET_TRTYPES=tcp` in the file, nvme/003 ran on tcp alone.
- `tasks/blktests/check --group GROUP` runs the same commands in the
  machine as a developer would by hand. It leaves no `GROUP.done` and
  removes the one of an earlier run, so no whole run of the group is
  recorded from it.
- `tasks/blktests/requirements --group GROUP` runs
  `check --require-only` in the machine the same way, and takes no
  `--host`: nothing of systemd runs it, so only a step on the machine's
  node can.

Two tests of the loop group ran through the `blktests` workflow in a
guest reached over vsock, and both were recorded.

### fstests

`fstests-group@WORD.service` runs a group and `fstests-test@WORD.service`
one test.

- `check` takes a group after `-g` and a test as a word of its own.
  systemd expands a specifier inside one word of `ExecStart=`, so one
  template cannot run both. Each of the two units holds an
  `ExecStart=` and a description, and nothing else.
- Every other setting is in the drop-in
  `fstests-@.service.d/check.conf`. systemd reads the drop-ins of a
  unit's name cut at each dash, so the one file serves both units. A
  setting kept in two units would drift.
- A machine runs one section. Each section is a whole config,
  `/etc/fstests/SECTION.config`, and the units read fstests'
  `HOST_OPTIONS` from `/etc/fstests/environment`. `suite-machine` writes
  the file from its `HOST_OPTIONS` input, which `series-machine` sets
  to `/etc/fstests/SECTION.config`.
- `check` takes no `-s`, so the command line in a record is the whole
  command that ran, and no task takes `--section`.
- The unit names the environment file without `-`. A machine without
  the file has no section, and its start fails.
- `tasks/fstests/check --group WORD` and
  `tasks/fstests/requirements --group GROUP` run in the machine, by
  hand or as a step on its node, and read `HOST_OPTIONS` from the same
  file.
- `tasks/libguestfs/fstests-setup` uploads the NFS exports and the
  units of their file systems too.

generic/001 ran through the `fstests` workflow in a guest of `nfs_v42`
reached over vsock, and the group `pipe` from the host with `--host`.
Both were recorded, the group with its whole run.

### pynfs

`pynfs@VERSION.service` runs the tests of a version that carry pynfs'
flag `all`, and `pynfs-VERSION@CODE.service` one test.

- The instance of `pynfs@.service` is the version, as `4.1`. It names
  pynfs' directory, `nfs4.1`, and the files krecord reads, as
  `4.1.json`.
- A run of one test leaves `4.1-CODE.json`. One instance cannot name a
  directory and a test, so the test's unit is `pynfs-4.1@CODE.service`.
  The checkout holds that unit once, as `pynfs-VERSION@.service`, and
  `tasks/libguestfs/pynfs-setup` uploads it under the name of each
  version. `%j` reads the version from the unit's name.
- The words `testserver.py` takes are written out in `ExecStart=`.
  systemd replaces a variable when it runs the command, and the manager
  shows the line as it is written, which krecord takes as the run's
  command.
- A version's run asks for `all` alone. Every test of `nfs4.1` that
  carries `deleg` or `xattr` has carried `all` since pynfs commit
  730d2891bd39 ("pynfs: add v4.1+ st_delegation and st_xattr tests to
  "all" group"). A run of `all` took 603 seconds for 198 tests, as the
  runs of `all deleg xattr` in the records did.
- `tasks/pynfs/start` takes pynfs' directory as the version, `nfs4.1`,
  and names the unit without `nfs`.
- `tasks/pynfs/testserver --version VERSION --group WORD` runs the same
  commands by hand in the machine, and no record is written of its
  run.
- pynfs has no setting that differs by machine, and no
  `/etc/pynfs/environment`.

### fio

fio has no unit in the disk. `tasks/fio/start --aux-path DIR --job FILE
--filename PATH` is a plain task that runs where it is started, with no
`--host` and no Linux tree, and `tasks/fio/perf` takes the same options.
A workflow runs either in a unit of `tasks/systemd/run`: on the guest's
node for a machine, and on the controller for a run on the host.

- `tasks/fio/files/before` and `tasks/fio/files/after` are commands of
  the task, before and after fio. They keep what a sample depends on in
  the directory of fio's `--aux-path` (`designs/guests.md`, 9b).
- fio takes the kernel's name for the device as `--filename`, which
  `before` writes as `DEVICE` in the file `environment`. The task
  hands fio the variables of that file, where a unit would read an
  `EnvironmentFile=`.
- `--aux-path` and the directory of `tasks/systemd/run` are one
  directory in every workflow, so `tasks/fio/record --unit DIR` finds
  the unit's two files and what `before` and `after` kept together.

A machine of the fio family ran `atomic-verify` through `fio`,
`fio-series`, `fio-jobs`, `fio-perf`, `fio-sample-alone` and
`fio-precondition`, with the start on its node.

### Units of knix

knix's modules have units of their own, and knix is a tree of its own
that reads no file of this one.

- The disk's `blktests@.service` and the one of knix's module
  (`vendor/knix/modules/testSuites/blktests.nix`) are two files, kept
  alike by hand, and they differ. knix's unit takes what `check` runs
  from `GROUP.env`, reads its config from `/var/lib/blktests` and prints
  to the journal and the console, so `krecord blktests` cannot read a
  run of it.
- knix's unit for fstests is `xfstests@.service`, and knix's module
  for pynfs has no unit that runs it. `tasks/fstests/start` and
  `tasks/pynfs/start` therefore find no unit in a guest of the Nix
  store.

## 8. Rejected designs

- A unit and a record in each task. Every task then carries the
  `systemd-run` line and krecord's arguments, and a task cannot run
  without a unit.
- Shared files that every task sources for its unit and its record.
  They were 147 lines. A developer who wanted a `.config` got a unit, a
  log and a record, and the task ran only from a checkout that held
  the files.
- A copy of the `systemd-run` line in each task. The copy in `kconfig`
  left out one variable of the line, `kconfig` then wrote a `.config`
  without `CONFIG_RUST_IS_AVAILABLE=y`, and `build` changed it back.
- A drop-in for each task's unit. Commit 29b7e01e18ee ("tasks: put a
  unit's settings on its command line") removed them: a task refused to
  run on a host without them, and the logged line did not reproduce the
  run.
- `systemd-run --scope`. A scope inherits the caller's whole environment
  and has no `ExecStopPost=`.
- The summary of `systemd-run` as the only usage. The records would lose
  eleven fields (section 5).
- A transient unit that the host makes in a guest for a suite, with
  `systemd-run --host` (section 7).
- A unit of the host's for fio, with an `ExecStartPre=`, an
  `ExecStopPost=` and an `EnvironmentFile=`. A developer could not run
  a job by hand without that unit, and no engine could place a job in
  a guest.

## 9. Open

Units and records:

- A run step whose form is wrong exits before it reads its
  directory, so a record step after it files what an earlier run left
  there. Where the manager does not answer, `tasks/systemd/run`
  empties the two files before it fails.
- Two callers that start a unit of one name at once both empty its
  files, and one `systemd-run` then fails. A caller that joins a unit
  as it stops may start it again.
- A plain task clears no variable of its caller. Dagu gives a step each
  input as a variable, so a task assigns every variable of its own
  before it reads it.
- A record's command line is the task's, as
  `tasks/kernel/build --directory ...`, and not make's.
- A signal to a caller that joined a unit stops the unit, as one to
  the caller that started it does.
- `modules_install`, `dracut/initrd` and `compile_commands` run as
  units in the `kernel` workflow and no record is written of them.
  The same holds for `qemu_subprojects` of `qemu` and for
  `kernel_rust_analyzer` of `prep`.
- A loop of which some items fail does not fail its workflow in Dagu,
  and the next step runs. In `series-kernel` a commit that does not
  build stops no later commit, and in `blktests` one group that does
  not start leaves the run as it is.
- `series` goes on past a series that names no base: the step that
  reads `base_commit=` passes for the record's sake, and the next
  step fails on the name of the output.
- `fio-limits` gives each machine the processors of the host, in a
  drop-in that the machine's shape leaves out, so its samples and
  those of `prep-fio` are filed under one shape.

Placement by an engine:

- A step on a node needs the fork's change to `working_dir`
  (section 7), which upstream Dagu lacks.
- Nothing adds a machine to Dagu's inventory. `suite-machine` and
  `disk-machine` make a guest, and a step on its node reaches it only
  once the inventory has a node with the label `machine=NAME`.
- A machine that shares no home with the controller has no checkout, so
  no step can run a task there, and nothing copies a suite's results
  from it.

knix:

- knix's units differ from the disk's (section 7), and no closure holds
  `/etc/SUITE` and `/usr/lib/SUITE`.
