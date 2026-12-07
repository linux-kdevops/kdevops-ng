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

`docs/terms.rst` defines the words these rules use, and the ones to
avoid. A place is a directory a task works in, such as a worktree or a
build directory. A file or a tree that a task works on is not a place,
whatever its path. An engine's own words name only that engine's things,
as "DAG" and "step" are Dagu's.

[kdevops] is written in Ansible, whose layers map as:

| Ansible                                           | kdevops-ng     |
| ------------------------------------------------- | -------------- |
| playbook, and a task's `when`, `loop`, `register` | workflow       |
| task: a name, a module and its arguments          | task           |
| module: `community.general.make`                  | tool: `make`   |
| role defaults and variables                       | `tasks/common` |

An Ansible task carries its own conditions and loops; here those are the
workflow's (T5). An Ansible module wraps its tool to run it on a managed
host and to report what changed. A task runs where it is started and its
tool reports for itself, so nothing stands between the two (T1).

## 2. The rules

### T1. The tool does the work

A task calls the tool built for the job and copies no logic a tool holds.
It runs the tool by its own command line, and its log is those lines as
Bash traces them, so a developer can run any of them again. Shell that
tasks share, under `tasks/common`, gives a task values, such as a place or
an argument array, and never a function that runs the tool for it. A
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
tasks, as `check/` would be. A test a developer runs once by hand, to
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
- A tool that writes its output in place gets the old one removed
  first, as `tasks/kernel/kconfig` removes `.config` before `make`, so
  a target that fails leaves no new name beside an old file.
- A task notices work already done where redoing it is slow or not
  repeatable, as `tasks/libguestfs/download_image` does for an image in
  place that passed its checks.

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

A function in `tasks/common` that runs `make` puts its own call in the
log, a line no developer can run, and gives the logic T5 keeps out of a
task somewhere to hide. An argument array, `"${make[@]}"`, shares the
arguments and prints as the command.

## 4. A task's inputs and results

- I1. A task takes options, `--option VALUE`, each naming what it works
  on. Its usage line shows the one form it accepts. `--help` prints the
  usage, and arguments of any other form print it and fail. An option is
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
  nothing of the group it runs.
- I2. A task takes from the environment only what exists without
  kdevops-ng. One kind is a variable its tool reads
  that says what to build or check, under the tool's name, as kbuild reads
  `ARCH` and `LLVM`. The task sets no default for it: unset, the tool's
  own default holds, as GCC does without `LLVM`, and the log names each
  one that is set. The other kind is what every program is given: `HOME`,
  `TMPDIR` and XDG's directories.
- I3. A task takes nothing else: no JSON, no file of settings, no variable
  of an engine's.
- I4. A task whose commands hold one call of its tool takes the tool's
  own arguments after `--`, and its usage line ends in
  `[-- ARGUMENT...]`. The tool gets them as they are, after the task's,
  so a task names an option only for what it must bind (T3) and the
  tool's manual covers the rest. A run with them files no record: a
  record names the command of the task, and that run was another one.
  These take none: a task with two calls of a tool or with none, a task
  that only reports facts, a task whose tool is krecord, since its
  arguments are a record's identity, and a task whose run another task
  records, as a suite's start. No workflow passes any.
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
  variable is one a kernel developer already exports, and the log names it
  (I2).
- Operands without a name. `--ref v7.3` says in the log what `v7.3` is.

## 5. Writing a task

`tasks/kernel/kconfig` shows the form: the header, the prelude, the
inputs and values, then the commands.

- The header is the lines that start with `##`: the usage line, a sentence
  of what the task does, the command that runs it by hand, and where its
  tool's output goes. `--help` prints it, and arguments of another form
  print it on the standard error and exit with status 2 (I1). What else
  the task does is its page's in `docs/`, so the header holds at most six
  lines of prose, a workflow's too, under each of its usage lines.
- `tasks/common/task` comes first. It sets Bash's strict mode, gives
  `transcript`, and reads the usage line as the one form the task takes:
  each `--option VALUE` of it, in its order, becomes the variable of the
  option's name, and what follows `--` becomes `arguments` where the
  line ends in `[-- ARGUMENT...]` (I4). A task names the options it
  reads in one
  `: "${option:?}"` line, which tells shellcheck they are set, and tests
  nothing else of them. A path a unit takes is made absolute with
  `realpath`.
- Above `transcript` are the values the commands need, such as a place
  or an argument array of `tasks/common`. It stays short, and holds
  nothing a developer would type.
- Below `transcript` are the commands. The log shows each after a `$`
  prompt, as it ran. A command that makes or removes a file or a
  directory, as `mkdir`, `ln` or `rm`, takes `--verbose`, so the log
  shows what changed. A task that fails ends it with its name and the
  exit status of the last command shown.
- Every option takes its long form where its tool has one, `--parents`
  and not `-p`, in a task, a workflow, a doc and a commit message alike.
  A developer runs a logged line again, and a long option says what it
  does without the tool's manual. An option with no long form keeps its
  short one, as `git -C` does.
- A task changes no file that a tree it is given tracks. It writes there
  only where its tool keeps what it makes apart from the sources, as
  kbuild's `O=` keeps a build in `build/` of the tree.

## 6. The unit a task runs in

- U1. A task runs its tool as a transient unit of the developer's service
  manager: `"${unit[@]}"` of `tasks/common/unit`, before the tool's
  command. systemd writes the tool's standard output and standard error
  to two files, `stdout` and `stderr`, in `build/logs/` of the tree, in a
  directory named for the task (`designs/output.md`). `tail` shows
  their lines as they come. The task's status says whether the tool ran
  properly (U7). No task captures or times a tool's output itself, and
  none reads it back from the journal, which drops lines of a unit that
  prints fast. A task
  that needs what a tool printed reads the file. A task with no tool to
  run, only commands on files, as `tasks/smatch/uninstall`'s `rm`, starts
  no unit. Nor does one that leaves no record and runs nothing a tree
  holds, as `tasks/pgpkeys/verify`'s `git verify-commit`, the `go build`
  of `tasks/dagu/build`, which compiles a tree and runs none of it, the
  `nix build` of `tasks/knix/closure`, which Nix's daemon runs,
  `tasks/libguestfs/download_image`'s `curl` or the `virt-customize` of the
  tasks beside it, whose commands run in its appliance and not on the
  host: a unit would give it nothing to limit, keep or measure.
- U2. The unit is named for the task and the task's process, as
  `kernel-build-12345.service`, so a drop-in for `kernel-build-.service`
  reaches every run of the task. A suite's run in a guest is named
  for what it runs instead, `blktests-start-GROUP.service`, so a later
  run joins one still going (`designs/guests.md`, 8). Whether two runs
  may work on one directory at a time is the workflow's to say. A run
  starts with its two files empty, so the directory holds the last run
  of a task, and of a task that checks one object or file, the last run
  on each.
- U3. The unit gets none of the caller's environment. `tasks/common/unit`
  names `PATH` and each of the tool's variables that is set with
  `--setenv`, which puts them in the log (I2). The unit does get the
  environment of its service manager, and with it the manager's locale,
  so `tasks/common/unit` sets `LC_ALL=C.UTF-8`: a task that reads a
  tool's messages, as make's line for a target a tree lacks, reads them
  untranslated. Nothing of kdevops-ng's
  own goes through the unit's environment. Nor does what a distribution
  sets for its compiler to find a library, as Nix's `NIX_CFLAGS_COMPILE`
  and `PKG_CONFIG_PATH`: such a variable says nothing of what to build
  (I2), so the flake's compilers and pkg-config are wrapped to find
  their libraries with `PATH` alone.
- U4. The unit's settings are options of `systemd-run` on the logged
  line: the directory it runs in, what it sees read-only (principle 4),
  what it may write. `tasks/common/unit` holds the ones every unit takes
  and a task or its `tasks/common` file adds its own in `settings`.
  Nothing is installed on the host for a task to run, and the line
  reproduces the run on any host (principle 5). The line is not trimmed:
  `--unit=`, `PrivateUsers=yes` and the producer's tree stay on it,
  whatever a shorter one would save. A task whose tool needs root's
  capabilities in a guest, as blktests' `check` and `nvme format`, sets
  `PrivateUsers=no` on the line, for a guest's manager alone
  (`designs/guests.md`, 8).
- U5. A limit, a timeout or one more writable path is a drop-in under
  the task's name, as `kernel-build-.service.d`, the developer's or a
  workflow's to write under `~/.config/systemd/user/`. No task takes an
  option or a variable for one.
- U6. A task that is interrupted stops its unit, with the `systemctl`
  line in the log. `systemd-run` leaves the unit running when a signal
  ends it.
- U7. A task's status says whether the work was done, and what a tool
  found is not that. Two kinds of task differ here.
  - An operation the next step needs, as applying a series, configuring
    or building the kernel, installing its modules, making the initrd, a
    disk or a machine, fails its task when it does not succeed, with its
    record where it makes one, and stops what depends on it: nothing
    after it can run.
  - A check or a test, as blktests, fio, sparse, smatch or checkpatch,
    never fails on what it found. A failed test or a warning is filed in
    the record with the tool's own `exit` (R2), shown by the site, and
    leaves the task at status 0: a finding blocks nothing, and a status
    that reports it makes a run that worked look like one that did not.
    It fails where the work could not be done: the tool did not start,
    crashed or was stopped by a signal, usage was wrong, a guest did not
    boot, or results could not be filed.
  A check tells the two apart from what the tool leaves where the tool's
  status mixes them: checkpatch.pl ran where it printed its summary, and
  `fio` where its document names jobs. A tool that can say it itself
  does: blktests' `check` exits 1 where a test failed and 2 for an error
  of its own, so its units take 1 for success and hold no test. The task
  runs the unit with `|| status=$?` so
  that krecord still gets the tool's real status, then judges, and ends
  with `exit "$status"` only for a run that did not happen. A flag that
  turns a finding into an exit status, smatch's `--fatal-checks` and
  sparse's `-Wsparse-error`, stays, since the record keeps the tool's
  verdict: the task tells a finding from a compile or kbuild failure by
  the checker's own diagnostics for the object. A check that did not
  run because the tree or the host has not what it runs is a skip, as a
  test a suite did not run is: a result, filed with the tool's own line
  as its reason, and no failure of the task. make says so of a target
  an older tree lacks, and kbuild of a checker it could not use, where
  it exits 0 and would leave a pass for a check that did not happen.
  The task gives `krecord` the line as `--skip`, and ends well where
  its log holds it. `tasks/common/checks` has make's line once, for
  every check. The records never take a skip for a run they hold (R7),
  so the check is tried again.
- U8. A check runs make's target where the kernel's Makefile has one,
  as `make includecheck` or `make clang-tidy`, and the tree's script
  only where it has none, as `scripts/kernel-doc`. The target is how a
  developer runs the check, and it keeps up with the tree: no task
  copies the files a target reads or the flags it gives its tool.

## 7. Records

kdevops-ng is a producer of [kresults] records, in version 2 of the
format: its `validate` accepts every file a task leaves.

- R1. A task that leaves a record names `krecord`'s options in
  `record`, with the command as a developer types it at the top of the
  tree, and `tasks/common/unit` makes them the unit's `ExecStopPost=`.
  `krecord` takes the record's name and the variables to record from
  kresults' `commands.json`, where a command gets its line before a task
  records it. No shell of a task builds the record. The one part a
  task's script writes is the tools of a machine under test, which
  `tasks/common/tools` names on that machine as the run starts
  (`designs/suites.md`, 3): `krecord` runs on another machine, later.
- R2. systemd runs `krecord` as the tool exits, pass or fail, with the
  exit status. `krecord` reads the unit's `stderr` file, the tool's
  warnings and errors, and writes the record. A tool whose standard
  output is its report, as `checkpatch.pl`'s, or holds its findings, as
  smatch's under kbuild, is recorded whole: its task names both files in
  `outputs`. No such tool runs under `make --silent`, which sends the
  standard output of what kbuild runs to `/dev/null`. What else
  a record holds, when two runs are equal and how a tree with changes
  not committed is filed are kresults' to say, and no task repeats them.
  What a run took is `krecord`'s to read too, from the unit's own cgroup
  as `ExecStopPost=` runs it: processor time, the memory peak, the time
  stalled on each, and bytes read and written where the service manager
  has the `io` controller. A test in a guest is counted there: blktests
  keeps the files of each test's cgroup beside its result, and `krecord`
  reads those. No task times or measures its tool, and no workflow reads
  a counter.
  A tool that a signal ended, from `systemctl stop` or a timeout, ran to
  no result: `krecord` files a record only where `EXIT_CODE` is
  `exited`, which holds for any status the tool ends itself with.
- R3. Records go to `krecords` under `XDG_STATE_HOME`, `~/.local/state`
  where it is unset: `krecord`'s own default and the unit's
  `StateDirectory=`, a plain directory and a Git repository. systemd
  before 254 keeps a user unit's state under `~/.config` whatever the
  variable says, so such a host sets the variable to that directory and
  the two agree. No task and no workflow names the directory: one that
  did looked where `krecord` had not filed. A machine's state directory
  follows the same variable, and `tasks/qemu-system/state-directory`
  prints it for a workflow. Only `tasks/krecords/commit` commits the
  records (R6), and nothing pushes.
- R4. A run that leaves no record still does its work. `krecord` says why
  in one line of the log, and a host without `krecord` gets env's line
  that it is missing. No task tests for either.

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
  build it needs: `tasks/kernel/found` and `tasks/blktests/baseline` run
  `krecord find` from the tree's `build/.config`, which `merge_config`
  makes, and print `found=yes|no`. What counts as the same run, the
  commit, the `.config`, the command and the builds of the tools the
  record names, is kresults' rule, so a task passes the facts and holds
  none of it. A run that found warnings is found: the record keeps the
  tool's verdict (U7). `krecord find` takes the options `krecord run`
  files the run with, and `tasks/common/checks` holds them once for
  each check of `tasks/kernel`: the check's task and the three `found`
  tasks read them there, so neither can ask for a run the other would
  not file.

## 8. Open

- `tasks/fio/record`, `tasks/fio/install` and `tasks/fstests/requirements`
  write files through a redirection, which Bash's trace does not show,
  so their logs do not name those files (section 5).
- No task removes a machine's drop-in. A developer removes the file and
  starts `qemu-system-generator.service`.

A task's environment holds more than I2 names:

- A task's own shell keeps every variable in capitals, since
  `tasks/common/task` unsets the others alone. A task that runs its
  tool with no unit hands them all to the tool, as `GIT_DIR` to git or
  `GOFLAGS` to `go build`, and `nproc` reads `OMP_NUM_THREADS` for a
  build's `--jobs`. A list of the variables a task keeps would close
  it. In Nix's shell the tasks without a unit would then lose what the
  shell exports for its compilers, which no run has tried.
- Bash reads the file `BASH_ENV` names before a task's first line, so
  no task can refuse it. Dagu drops the variable, and a run by hand
  does not.
- A unit gets what its service manager holds besides the locale:
  `SSH_AUTH_SOCK`, and whatever `~/.config/environment.d` or a desktop
  session put there. No log shows it.
- The log shows `--setenv=PATH` and not the directories, so the line
  alone does not say which tools ran. Nix's shell names over a hundred
  of them, which the line would then carry on every run.

- `systemd-run --wait` prints what a unit took as the unit ends, to the
  stream that `tail` is still writing the tool's output to. Where
  `tail` is behind, the two mix inside a line: of 200000 lines read
  through a slow pipe, 3 runs of 10 showed a line as `153966
  Finished with result: success`. The files in `build/logs/` are
  whole. A fact that a tool prints through a unit can be cut the same
  way, which `engines/dagu/facts` catches for a list by its length and
  not for a single fact. `--quiet` would end it and drop the time,
  the CPU time and the memory that the log shows of each unit.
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
- `--version` of `tasks/pynfs/start` is the directory of pynfs whose
  `testserver.py` runs, `nfs4.0` or `nfs4.1`. pynfs has no option for
  it, and the spelling is the one krecord's `--find` takes.
- `--header-check` and `--sphinxdirs` are make's variables
  `HEADER_CHECK` and `SPHINXDIRS`, in the form an option has. The task
  hands each to make as an argument, `HEADER_CHECK=FILE`, so the log's
  command line names the file.
- `--directory` of the suite and fio tasks becomes the working
  directory of the unit, where a developer would `cd`.

A kernel task reads `ARCH` and `LLVM` from the environment (I2), and a
QEMU task `CC` and `CXX`. The log names each one that is set, as
`--setenv=LLVM=1`. A variable left exported in a shell still changes
the next task with nothing on its command line, which is what I3
refuses for a task's own inputs. make takes both as arguments too,
`LLVM=1 ARCH=arm64`, as it takes `HEADER_CHECK`, and a task hands them
to it after `--` today. Three things keep that from replacing the
environment:

- A run with arguments after `--` files no record (I4), and a workflow
  builds with LLVM for its records. The record would have to hold
  make's arguments, or the two variables be options.
- An option for each, `--llvm` and `--arch`, is one more word on every
  one of some forty tasks: a usage line has one form, and no option of
  it may be left out.
- A task that takes them as arguments alone must drop them from its
  environment, or both ways stay open.

## 9. Review

Check each changed task against T1 to T6, I1 to I4, O1, U1 to U8 and R1.
A finding names the rule, the file and line, what fails, and the smaller
design.

[kdevops]: https://github.com/linux-kdevops/kdevops
[kresults]: https://github.com/linux-kdevops/kresults
