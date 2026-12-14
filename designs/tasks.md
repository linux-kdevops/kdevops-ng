<!-- SPDX-License-Identifier: copyleft-next-0.3.1 -->

# Tools and tasks

A change to a task is reviewed against these rules, and a finding cites
one by its number. `designs/workflows.md` holds the rules of a workflow
and an engine.

## 1. Three layers

The tool works, the task binds, the workflow decides.

- A tool does the work: `make`, `git`, `b4`, a script of the kernel's.
- A task binds a tool to a goal. It is a Bash executable under `tasks/`
  that runs the commands a developer would type to reach one goal, with
  the place, the tool's flags and the project's settings filled in.
- A workflow decides which tasks run, in what order, for which items of a
  list, on which earlier result, and how often again. It is written for
  one engine, in that engine's language, and is that engine's own
  (`designs/workflows.md`).

A task is plain commands. It starts no unit and writes no record: a
unit and a record are a step each around it. `designs/units.md` gives
that design with its reasons and measurements, and the rules U1 to U6
and R1 to R4 here are its short form.

`docs/terms.rst` defines the words these rules use, and the ones to
avoid. A place is a directory a task works in, such as a worktree or a
build directory. A file or a tree that a task works on is not a place,
whatever its path. An engine's own words name only that engine's things,
as "DAG" and "step" are Dagu's.

[kdevops] is written in Ansible, whose layers map as:

| Ansible                                           | kdevops-ng        |
| ------------------------------------------------- | ----------------- |
| playbook, and a task's `when`, `loop`, `register` | workflow          |
| task: a name, a module and its arguments          | task              |
| module: `community.general.make`                  | tool: `make`      |
| role defaults, variables and files                | a task's `files/` |

An Ansible task carries its own conditions and loops; here those are the
workflow's (T5). An Ansible module wraps its tool to run it on a managed
host and to report what changed. A task runs where it is started and its
tool reports for itself, so nothing stands between the two (T1).

## 2. The rules

### T1. The tool does the work

A task calls the tool built for the job and copies no logic a tool holds.
It runs the tool by its own command line, and its log is those lines as
Bash traces them, so a developer can run any of them again. No task
sources a file, so no function runs the tool for it. What several tasks
need is a data file under `files/`, which each reads with a tool, as
nine tasks of `tasks/libguestfs` read the order of a disk's layers from
`tasks/libguestfs/files/layers`. A
task never checks what its tool decides: where the tool would refuse an
argument, the task passes it and the tool answers. A program a tool
runs, as jq's or awk's, is a file in the task's `files/`, which the
tool takes with its own option and a test in `tests/` runs: no task
holds one in a string.

### T2. A task is named for what a developer asks for

A task is `tasks/<subsystem>/<name>`, the subsystem being what its tasks
work on. The name is a verb where the tool's name does not say what is
asked, `tasks/kernel/build`, and the tool's own name where its verdict is
what is asked, `tasks/kernel/sparse`. No directory is made up to sort
tasks, as `check/` would be. The one directory below a subsystem is
`build/`, whose tasks each build the package they are named for, as
`tasks/knix/build/vllm`: the package's own name is kept, and it stays
apart from the subsystem's verbs. A test a developer runs once by hand, to
see one thing, gets no task: what is run again goes through a suite.

### T3. A task binds what a developer would have to look up

Its caller says what to work on, never how: no flag of the tool, no place
to work in, no number of jobs. Where a tool runs two ways the task takes
one, as `tasks/kernel/checkpatch` runs `checkpatch.pl` with `--strict`.

### T4. One goal, and it reruns alone

A task is split where a developer would rerun one part and not the other.
After it fails, a developer fixes the cause and runs that task again,
alone, so a task reaches its goal from whatever an earlier run of it left.
A test that makes the second run safe, as adding a worktree only where it
is missing, is no choice of method (T5). A task that checks object files
takes one each time, so each object has its verdict and is checked again
alone.

### T5. The workflow loops, retries and chooses

A task has no loop over work items, no retry and no sleep. It does not
branch on an input or on another task's result to choose how it works, and
it never runs another task. Where a choice needs a fact, a task prints the
fact and the workflow picks the task that runs (O1). Waiting is a task
that fails until its goal is reached, which the workflow repeats.
`tasks/systemd/run` is the one task that runs another: the task is the
operand of its tool, `systemd-run`. It is also the one that sleeps,
while a unit of its name stops (`designs/units.md`, 3).

A work item is what a developer wants a verdict on and would rerun alone:
a commit to build, an object file to check. A loop that computes one value
from data inside a task is not a loop over work items. Nor is a list the
tool takes on one command line, as `make` takes several targets.

### T6. A task is safe to run twice

Run again on the same inputs, a task makes the same outputs: no date or
random value of the run goes into a file or a hash another task reads,
as `tasks/b4/shazam` sets each commit's committer date to its author
date, so a series applied twice is the same commits, and the same
release, record and build. Anything named by what it holds is stable
only if its inputs are.

A task that is killed at any point leaves nothing another task or an
engine takes for its result:

- A file or a directory another task reads is written under a temporary
  name beside it and renamed into place last, with `mv`, so a reader
  sees the one before or the whole new one. A directory that something
  already uses, as the modules a running guest mounts, is replaced with
  `mv --exchange` and the one it replaced is kept until the next run,
  since the user still holds it.
- Where a task changes one thing in place by steps, as the layers of a
  disk, the task is done when the file it writes last exists. It
  removes that file, and the files of what depends on it, before it
  starts, and a task that makes the thing anew removes them all.
- Results that a later task reads by their name are removed before
  the tool runs again, as `tasks/blktests/check` and the unit of a
  group remove what an earlier run of the group left, so a record
  takes no result of that run for the new one's.
- A task notices work already done where redoing it is slow or not
  repeatable, as `tasks/libguestfs/download_image` does for an image in
  place that passed its checks.

### T7. `files/` holds data and filter programs, never lifecycle hooks

`tasks/<subsystem>/files/` holds static data (job files, configs,
profiles, tool lists, unit or udev templates) and pure filter programs
handed to a tool by flag (`*.jq`, `*.awk`). It never holds executable
shell scripts (`before`, `after`, `setup`, `cleanup`) called as hidden
subroutines of a task, and no task hides its transcript by redirecting
stdout and stderr into a private log file.

When no upstream tool exists and a plain shell command does not suffice,
write a standalone tool in the language fit for the job (with its own
CLI, tests and linters, as `monitors/kmon` is) instead of putting
parsing, math or state logic in a task. Add a task around that tool only
when developers repeat tedious arguments for a common goal; otherwise
invoke the tool directly from a unit or by hand.

Actions that must bracket a workload (before/after counter snapshots,
tracing, device queries) are Layer 9 monitor units under
`units/monitors/`. Static machine or device state belongs in Layer 1 or
Layer 4. Suite-specific pre-flight work belongs in a standalone
`tasks/<subsystem>/prepare` task ordered by the workflow (Layer 11).

## 3. Why the line is here

### Why not a task for each tool

`tasks/make --directory DIR --jobs N TARGET` would be Ansible's module. It
adds nothing to the tool, and what a task knows moves into the workflows.
sparse on one object file is `make C=2 CF=-Wsparse-error init/main.o`:
with a task for each tool those flags are written once for each engine, in
its language, and no developer can run them by hand from there.

### Why not a task for each workflow

One task that fetches, configures and builds:

- cannot be rerun in part, so a failed build fetches and configures again;
- hides its loops and choices from an engine, which cannot retry or
  resume them;
- leaves one log for several goals, where a failure names none.

### Why not functions that run the tool

A function in a shared file that runs `make` puts its own call in the
log, a line no developer can run, and gives the logic T5 keeps out of a
task somewhere to hide. It also ties a task to a checkout that holds
the file (`designs/units.md`, 8). An argument array in the task,
`"${make[@]}"`, holds the arguments once and prints as the command.

## 4. A task's inputs and results

- I1. A task takes options, `--option VALUE`, each naming what it works
  on. Its usage line shows the one form it accepts. Arguments of any
  other form, `--help` included, print the usage on the standard error
  and exit with status 2. An option is
  named one of three ways, so that a developer who knows the tool learns
  no second word for it:
  - One that becomes an option of the tool keeps the tool's long name
    and takes the tool's value, as `--ssh-inject` is virt-customize's
    and `--find` krecord's. Where the tool has a short form alone, the
    long form of the same option elsewhere serves: `--directory` is
    make's name for the `-C` that git and `go build` take too.
  - One that becomes an operand takes the word of the tool's own usage
    line, as `--msgid` is b4's and `--start-point` git switch's.
  - One that becomes no argument names a term of `docs/terms.rst`, as
    `--profile` and `--family`, and the task picks a file by it.
  No task reads in one option what another names: a machine's name says
  nothing of the group it runs. Measured host or device facts injected
  into a job file (such as `MQ_QUEUES`, `OPTIMAL_IO_SIZE`,
  `MAX_HW_SECTORS_BYTES`, `REGION` and `BATCH` for fio) name the sysfs
  attribute or derived property rather than the job option that consumes
  them; a variable that only carries a tool's own option keeps that
  option's name, as `FILENAME` does for fio's `--filename`.
- I2. A task takes from the environment only what exists without
  kdevops-ng. One kind is a variable its tool reads
  that says what to build or check, under the tool's name, as kbuild reads
  `ARCH` and `LLVM`. The task sets no default for it: unset, the tool's
  own default holds, as GCC does without `LLVM`. A caller that runs the
  task in a unit names each one on the unit's line (U3). The other kind
  is what every program is given: `HOME`, `TMPDIR` and XDG's
  directories.
- I3. A task takes nothing else: no JSON, no file of settings, no variable
  of an engine's.
- I4. A task whose commands hold one call of its tool takes the tool's
  own arguments after `--`, and its usage line ends in
  `[-- ARGUMENT...]`. The tool gets them as they are, after the task's,
  so a task names an option only for what it must bind (T3) and the
  tool's manual covers the rest. These take none: a task with two
  calls of a tool or with none, a task that only reports facts, and a
  task whose run a record task reads from a suite's or a job's
  results, as a suite's `start` and `tasks/fio/start`. Three tasks
  whose tool is krecord take krecord's own arguments after `--`, which
  are a record's identity: `tasks/krecords/run` the command and its
  options, and `tasks/kernel/found` and `tasks/kernel/record` what the
  check looked at. The other tasks of krecord take none. No workflow
  passes an argument after `--` but krecord's.
- O1. A task that reports facts prints them as `name=value` lines on
  standard output. A fact a tool holds is the tool's own line, which the
  log shows as it comes, as `krecord find` prints `found=yes`: no task
  rewrites a tool's output into a fact or prints one a second time. A
  fact only the task holds is an `echo` of its own. A workflow reads them
  there, uses one in a condition or hands it to a later task as an
  option. A list comes with its length, as `objects=N` after the
  `object=PATH` lines, and a workflow that reads no length fails: an
  empty list and a list it could not read look the same without it.

### Why not otherwise

- JSON into a task. A task takes a few strings, so JSON would be a second
  form to document and test in every task.
- The environment for a task's own inputs. A variable left set in a shell
  changes the next task with no trace on its command line. A tool's
  variable is one a kernel developer already exports, and the unit's
  line names it (I2).
- Operands without a name. `--ref v7.3` says in the log what `v7.3` is.

## 5. Writing a task

`tasks/kernel/kconfig` shows the form: the header, the check of the
arguments, the values, then the commands. `designs/units.md`, 2, gives
the reason for each part.

- The header is the lines that start with `##`: the usage line, a
  sentence of what the task does and the command that runs it by hand.
  Arguments of another form, `--help` included, print it on the
  standard error and exit with status 2 (I1). What else the task does
  is its page's in `docs/`, so the header holds at most six lines of
  prose, a workflow's too, under each of its usage lines.
- `set -o errexit -o nounset -o pipefail` comes first, and then one
  test of the arguments against the usage line. Each option becomes a
  variable by its position, and what follows `--` stays in `"$@"` where
  the usage line ends in `[-- ARGUMENT...]` (I4). The task tests
  nothing else of its options (T1).
- Above `PS4='$ ' && set -o xtrace` are the values the commands need,
  such as a place or an argument array. That part stays short, and
  holds nothing a developer would type.
- Below it are the commands. The log shows each after a `$` prompt, as
  it ran. A command that makes or removes a file or a directory, as
  `mkdir`, `ln` or `rm`, takes `--verbose`, so the log shows what
  changed, unless a record reads the stream it writes to, which holds
  only what the tool said (R2).
- Every option takes its long form where its tool has one, `--parents`
  and not `-p`, in a task, a workflow, a job or configuration file, a doc
  and a commit message alike (`blocksize` and `readwrite` in `.fio` files,
  not `bs` or `rw`). A developer reads or runs a line again, and a long
  option says what it does without the tool's manual. An option with no
  long form keeps its short one, as `git -C` does.
- Where a tool has an option for the directory it works in, as
  `make --directory`, `git -C` or `meson subprojects download
  --sourcedir`, the task passes that option and does not run `cd`. Where
  a tool takes file paths instead, as `dracut` does, the task prefixes
  the paths with the directory. The logged command line then names its
  directory and runs on its own from anywhere. A task runs `cd` only
  when its tool reads the current working directory and has no option
  for it, as `b4`, `krecord` and the scripts of a tree do.
- A task changes no file that a tree it is given tracks. It writes there
  only where its tool keeps what it makes apart from the sources, as
  kbuild's `O=` keeps a build in `build/` of the tree.

## 6. Unit of a task

- U1. A task starts no unit. A step, or a developer, runs it as a
  transient unit with `tasks/systemd/run` before the task's command
  line (`designs/units.md`, 3). systemd writes the task's standard
  output and standard error to two files, `stdout` and `stderr`, in the
  directory the caller names: in a workflow, a directory of
  `build/logs/` of the tree named for the task (`designs/output.md`).
  `tail` shows their lines as they come. The task's status says whether
  the tool ran properly (U7). No task times a tool itself, and none
  reads a tool's output back from the journal, which drops lines of a
  unit that prints fast. A task that judges its tool by what the tool
  printed copies the two streams itself (`designs/units.md`, 2). A
  workflow runs a task with no unit where a unit would give it nothing
  to limit, keep or measure: a task that only runs commands on files or
  reports facts, and one that leaves no record and runs nothing a tree
  holds, as the `virt-customize` of the tasks of `tasks/libguestfs`,
  whose commands run in its appliance and not on the host.
- U2. The unit is named for the task and the process of
  `tasks/systemd/run`, as `kernel-build-12345.service`, so a drop-in
  for `kernel-build-.service` reaches every run of the task. A caller
  that gives `--unit=NAME` joins a unit of that name still going. A
  suite's unit in a machine is a template of the machine's disk, named
  for what it runs, as `blktests@GROUP.service`, so a later start waits
  for a run still going (`designs/units.md`, 7). Whether two runs may
  work on one directory at a time is the workflow's to say. A run
  starts with its two files empty, so the directory holds the last run
  of a task, and of a task that checks one object or file, the last run
  on each.
- U3. The unit gets `PATH` and `HOME` of the caller's environment and
  nothing else. The caller names each of the tool's variables with
  `--setenv` on the unit's line, which puts it in the log (I2). The
  unit does get the environment of its service manager.
  `tasks/systemd/run` sets `LC_ALL=C.UTF-8`, since a task reads a
  tool's messages and the manager's locale translates them. Nothing of
  kdevops-ng's own goes through the unit's
  environment. Nor does what a distribution sets for its compiler to
  find a library, as Nix's `NIX_CFLAGS_COMPILE` and `PKG_CONFIG_PATH`:
  such a variable says nothing of what to build (I2). The flake's
  compilers and pkg-config are wrapped to find their libraries with
  `PATH` alone, and its `rustc` has the Rust library's sources under
  its sysroot (`designs/nix.md`, 5).
- U4. The unit's settings are options of `systemd-run` on the logged
  line: what it sees read-only (principle 4) and what it may write.
  `tasks/systemd/run` holds the ones every unit takes, and the caller
  adds its own before `--`, as `--property=ReadWritePaths=`. A task
  holds no setting of a unit. Nothing is installed on the host for a
  task to run, and the line reproduces the run on any host
  (principle 5). The line is not trimmed: `--unit=` and
  `PrivateUsers=yes` stay on it, whatever a shorter one would save. A
  unit that root starts in a machine under test takes no
  `PrivateUsers=yes`, so its tool keeps root's capabilities.
- U5. A limit or a timeout is an option of `systemd-run` before `--`,
  or a drop-in under the task's name, as `kernel-build-.service.d`, the
  developer's or a workflow's to write under `~/.config/systemd/user/`.
  No task takes an option or a variable for one.
- U6. A caller that is interrupted stops its unit: `tasks/systemd/run`
  does, with the `systemctl` line in the log. `systemd-run` leaves the
  unit running when a signal ends it. A suite's unit in a machine goes
  on where its start is cut off, and the next start waits for it.
- U7. A task's status says whether the work was done, and what a tool
  found is not that. Two kinds of task differ here.
  - An operation the next step needs, as applying a series, configuring
    or building the kernel, installing its modules, making the initrd, a
    disk or a machine, fails its task when it does not succeed, and
    stops what depends on it: nothing after it can run.
  - A check or a test, as blktests, fio, sparse, smatch or checkpatch,
    never fails on what it found. A failed test or a warning is in
    the record with the tool's own `exit` (R2), shown by the site, and
    leaves the task at status 0: a finding blocks nothing, and a status
    that reports it makes a run that worked look like one that did not.
    It fails where the work could not be done: the tool did not start,
    crashed or was stopped by a signal, usage was wrong, a guest did not
    boot, or results could not be recorded.
  A check tells the two apart from what the tool leaves where the tool's
  status mixes them: checkpatch.pl ran where it printed its summary, and
  `fio` where its document names jobs. A tool that can say it itself
  does: blktests' `check` exits 1 where a test failed and 2 for an error
  of its own, so its units take 1 for success and hold no test. The task
  runs its tool with `|| status=$?`, prints the status as
  `tool: EXIT_STATUS=N` for the record (`designs/units.md`, 2), then
  judges, and ends with `exit "$status"` only for a run that did not
  happen. A flag that
  turns a finding into an exit status, smatch's `--fatal-checks` and
  sparse's `-Wsparse-error`, stays, since the record keeps the tool's
  verdict: the task tells a finding from a compile or kbuild failure by
  the checker's own diagnostics for the object. A check that did not
  run because the tree or the host has not what it runs is a skip, as a
  test a suite did not run is: a result, recorded with the tool's own
  line as its reason, and no failure of the task. make says so of a
  target an older tree lacks, and kbuild of a checker it could not use,
  where it exits 0 and would leave a pass for a check that did not
  happen. The task ends well where its output holds the line, and
  `tasks/kernel/record` gives `krecord` the line as `--skip`, from the
  check's file under `tasks/kernel/files/checks`. The records never
  take a skip for a run they hold (R7), so the check is tried again.
- U8. A check runs make's target where the kernel's Makefile has one,
  as `make includecheck` or `make clang-tidy`, and the tree's script
  only where it has none, as `scripts/kernel-doc`. The target is how a
  developer runs the check, and it keeps up with the tree: no task
  copies the files a target reads or the flags it gives its tool.
- U9. A unit file that the tree ships is written as systemd's own are
  (`systemd.unit(5)`). `Description=` names the unit with a capitalised
  noun phrase that is not the unit's name again and ends in no full
  stop, since systemd prints it after "Started". `Documentation=` gives
  the manual of what the unit runs, as `man:` or `https:`. A service
  that runs for long is `Type=exec`, so that its start fails where the
  program is missing. A unit whose program a machine may lack has a
  condition that skips it, where a failed start would leave a failed
  unit. A process that has to run beside another unit's is a unit bound
  to that unit with `BindsTo=` and `After=`. No script leaves a process
  behind with `&`: the manager would not name it, show it or keep its
  output. The units under `tasks/libguestfs/files/` are older than the
  rule, and four of the five have no `Documentation=`.

## 7. Records

kdevops-ng is a producer of [kresults] records, in version 2 of the
format: its `validate` accepts every file a task leaves.

- R1. A task writes no record of its own run. A record task writes it
  afterwards, from what the unit kept: `tasks/krecords/run` for a
  build, `tasks/kernel/record` for a check, `tasks/fio/record` for a
  job, and a suite's `record` from the suite's results
  (`designs/units.md`, 6). Its step names `krecord`'s options, with the
  command as a developer types it at the top of the tree. `krecord`
  takes the record's name and the variables to record from kresults'
  `commands.json`, where a command gets its line before a task records
  it. The one part a script of the checkout writes is the tools of a
  machine under test, which `tasks/krecords/files/tools` names on that
  machine as the run starts (`designs/suites.md`, 3): `krecord` runs on
  another machine, later.
- R2. A record holds the exit status of the tool, pass or fail.
  `krecord` reads the unit's `stderr` file: the tool's warnings and
  errors, and the lines the unit printed as it stopped
  (`designs/units.md`, 5). A tool whose standard output is its report,
  as `checkpatch.pl`'s, or holds its findings, as smatch's under
  kbuild, is recorded whole: `tasks/kernel/files/stdout` lists its
  check, and `tasks/kernel/record` hands `krecord` both files. No such
  tool runs under `make --silent`, which sends the standard output of
  what kbuild runs to `/dev/null`. What else a record holds, when two
  runs are equal and how a tree with changes not committed is recorded
  are kresults' to say, and no task repeats them. The resource usage of
  a run is the unit's to print, from its own cgroup as it stops, and
  `krecord`'s to read: processor time, the memory peak, the time
  stalled on each, and bytes read and written where the service manager
  has the `io` controller. A test in a guest is counted there: blktests
  keeps the files of each test's cgroup beside its result, and
  `krecord` reads those. No workflow reads a counter. A tool that a
  signal ended, from `systemctl stop` or a timeout, ran to no result:
  `krecord` writes a record only where `EXIT_CODE` is `exited`, which
  holds for any status the tool ends itself with.
- R3. Records go to `krecords` under `XDG_STATE_HOME`, `~/.local/state`
  where it is unset: `krecord`'s own default, a plain directory and a
  Git repository. No task and no workflow names the directory: one that
  did looked where `krecord` had not written. A machine's state
  directory follows the same variable. It is the `StateDirectory=` of
  the machine's unit, which systemd before 254 keeps under `~/.config`
  whatever the variable says, so such a host sets the variable to that
  directory and the two agree. `tasks/qemu-system/state-directory`
  prints it for a workflow. Only `tasks/krecords/commit` commits the
  records (R6), and nothing pushes.
- R4. A task does its work with no record step after it, and on a
  machine without `krecord`. Where `krecord` writes no record, it says
  why in one line of the log.

- R5. A commit's records are a base's until kresults' `krecord series`
  says what series the commit is the tip of. A task gives it the range
  and nothing else: the base, the commits and the files they change are
  `krecord series`'s to read from the tree. Nothing guesses the range
  from the tree's remotes, which keep a base such as a `for-next` for a
  day.
- R6. A record directory is committed after each filing, alone: a base
  or a commit as `PROJECT: NAME`, a series as `PROJECT: SUBJECT` of its
  cover letter without the `[PATCH ...]` tag, cut to 72 columns, whose
  body holds the Message-ID, each commit it became with its base, and
  what ran. A rerun adds to the same files, so each filing is a commit
  of its own. `krecord commit` stages only that directory by path, takes
  a lock so that machines that file at once commit one at a time, and
  uses the developer's identity and `Signed-off-by` as the only trailer.
  A series that was only fetched, with no record of a build or a test,
  is not committed: it has nothing a reader would look for. Listing what
  changed is `krecord changed`'s, behind `tasks/krecords/changed`, and
  the loop over it is the workflow's (T5). The list takes `--since
  SECONDS`, the time before
  a step filed, and holds only the directories with a file changed
  after: a commit says what its own step ran. A directory that two steps
  file into at once goes to the first to commit. krecord's unfinished
  `.NAME.XXXXXXXX.tmp` files are neither listed nor staged, by pathspec
  and not by a `.gitignore` in a repository that is the owner's.

- R7. A check that records may already hold is asked for before the
  build it needs: `tasks/kernel/found` runs `krecord find` and a
  suite's `baseline` `krecord SUITE --find`, from the tree's
  `build/.config`, which `merge_config` makes, and `krecord` prints
  `found=yes` or `found=no`. What counts as the same run, the
  commit, the `.config`, the command and the builds of the tools the
  record names, is kresults' rule, so a task passes the facts and holds
  none of it. A run that found warnings is found: the record keeps the
  tool's verdict (U7). `krecord find` takes the options `krecord run`
  files the run with, and `tasks/kernel/files/checks` holds them once
  for each check of `tasks/kernel`, a file to a check and an option to
  a line: `tasks/kernel/found` and `tasks/kernel/record` read them
  there, so neither can ask for a run the other would not file.

## 8. Open

`designs/units.md`, 9, lists what is open of the unit and the record.

- These tasks write a file through a redirection, which Bash's trace
  does not show, so their logs do not name the file (section 5):
  `record` and `resume` of `tasks/blktests`, `install`, `perf`, `record`
  and `warm-up` of `tasks/fio`, `compile_commands-from` and
  `rust-analyzer-from` of `tasks/kernel`, `prepare`, `record` and
  `start` of `tasks/kvcache`, and `config` of `tasks/vllm`.
- No task removes a machine's drop-in. A developer removes the file and
  starts `qemu-system-generator.service`.

A task's environment holds more than I2 names:

- A task clears no variable of its caller. Run by hand with no unit,
  it hands them all to its tool, as `GIT_DIR` to git or `GOFLAGS` to
  `go build`, and `nproc` reads `OMP_NUM_THREADS` for a build's
  `--jobs`. A unit of `tasks/systemd/run` gets none of them (U3).
- Bash reads the file `BASH_ENV` names before a task's first line, so
  no task can refuse it. Dagu drops the variable, and a run by hand
  does not.
- A unit gets what its service manager holds: `SSH_AUTH_SOCK`, and
  whatever `~/.config/environment.d` or a desktop session put there. No
  log shows it.
- The log shows `--setenv=PATH` and not the directories, so the line
  alone does not say which tools ran. Nix's shell names over a hundred
  of them, which the line would then carry on every run.
- A unit takes no directory whose path has a space, a quote or a
  backslash: systemd reads `ReadWritePaths=` as a list of words and
  refuses the unit before the tool starts.

These options have no option or operand of their tool to take a name
from (I1), and each says why it is named as it is:

- `--address` of `tasks/qemu-system/passthrough` becomes `host=` of a
  `vfio-pci` device. QEMU describes the property as the "Host PCI
  address" of the device and writes `host=ADDR` in its own pages
  (`hw/vfio/pci.c`, `docs/qdev-device-use.txt`), so the option takes
  QEMU's word for the value. `--host` would be a third meaning of host.
- `--package` of `tasks/knix/closure-tree` becomes the first half of
  what `nix build --override-input` takes, `PACKAGE-src`, and
  `--directory` the second, `git+file://DIR`. Nix's option takes two
  values, and a task's option takes one.
- `--version` of `tasks/pynfs/start` and `tasks/pynfs/testserver` is
  the directory of pynfs whose `testserver.py` runs, `nfs4.0` or
  `nfs4.1`. pynfs has no option for it, and the spelling is the one
  krecord's `--find` takes.
- `--header-check` and `--sphinxdirs` are make's variables
  `HEADER_CHECK` and `SPHINXDIRS`, in the form an option has. The task
  hands each to make as an argument, `HEADER_CHECK=FILE`, so the log's
  command line names the file.
- `--cuda-capabilities` and `--cuda-version` of `tasks/knix/build/vllm`
  are nixpkgs' settings `cudaCapabilities` and `cudaVersion`, in the
  form an option has. The task hands both to `tasks/knix/files/vllm.nix`
  with `--argstr`.
- `--config` of the kvcache and vllm tasks is the file `vllm serve`
  takes as `--config`. systemd runs the server, not the task, so the
  task hands vLLM nothing: the file's name is the instance of
  `vllm@.service`, which reads the copy `tasks/vllm/config` wrote.

`--unit` of `tasks/krecords/run`, `tasks/kernel/record`,
`tasks/fio/record`, `tasks/fio/passed` and `tasks/kvcache/record` has
the name of krecord's option and another value (I1). The task takes the
directory that `tasks/systemd/run --directory` named, and krecord's
`--unit` takes the `stderr` file in it.

A kernel task reads `ARCH` and `LLVM` from the environment (I2), and a
QEMU task `CC` and `CXX`. A step names one on the unit's line, as
`--setenv=LLVM=1`, and the unit gets no other (U3). A task run by hand
with no unit still takes one left exported in the shell, with nothing
on its command line, which is what I3 refuses for a task's own inputs.
make takes both as arguments too, `LLVM=1 ARCH=arm64`, as it takes
`HEADER_CHECK`, and a task hands them to it after `--`. Three things
keep that from replacing the environment:

- A record's `--command` is written on the record's step, apart from
  the task's line. An argument after `--` reaches the record only in
  the unit's command line.
- An option for each, `--llvm` and `--arch`, is one more word on every
  one of some forty tasks: a usage line has one form, and no option of
  it may be left out.
- A task that takes them as arguments alone must drop them from its
  environment, or both ways stay open.

No step names `ARCH`, `CC` or `CXX` on a unit's line, and
`engines/dagu/config.yaml` passes none of them from the developer's
shell. A workflow that needs one declares it as an input and hands it to
`tasks/systemd/run` with `--setenv`, as `kernel` does for `LLVM`.

## 9. Review

Check each changed task against T1 to T7, I1 to I4, O1, U1 to U8 and R1.
A finding names the rule, the file and line, what fails, and the smaller
design.

[kdevops]: https://github.com/linux-kdevops/kdevops
[kresults]: https://github.com/linux-kdevops/kresults
