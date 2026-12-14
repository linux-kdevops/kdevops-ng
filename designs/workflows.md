<!-- SPDX-License-Identifier: copyleft-next-0.3.1 -->

# Workflows and engines

A change to a workflow or an engine is reviewed against these rules, and
a finding cites one by its number. `designs/tasks.md` says what a tool, a
task and a workflow are, and holds the rules of a task.

## 1. The rules

### W1. A workflow holds only control flow

It names the tasks, their order and loops, the conditions and retries, and
what runs as the run ends. It carries no command or flag of a tool, and no
place but the files a rerun goes by (section 3). Everything else about
the work is in the tasks, so a workflow
written for another engine writes the control flow again and nothing more.

Two kinds of step carry options that no task holds, since a unit and a
record are steps around a task (`designs/units.md`, 1):

- A step that runs a task in a unit names what the unit may read and
  write, and the tool's variables, as options of `tasks/systemd/run`
  (U4). `tasks/systemd/run` cannot know what a task writes.
- A step that writes a record names krecord's arguments (R1).

### W2. A workflow gives a task its inputs in the task's forms

It passes an option on the task's command line, and hands the task a
tool's variable in the step's environment or with `--setenv` on the line
of the task's unit (I1, I2, U3). Its own inputs are its engine's: how
they are declared, given and checked is that engine's way (section 2). An
input keeps the upstream tool's option, field or variable name where one
exists (`ref` for `--ref`, `ARCH` for kbuild's, `model` for vLLM's
`--model`), and its schema `description` links to the official upstream
documentation for that parameter so MCP clients such as Dagu's expose
its semantics directly.

### W3. A workflow started with only what it works on runs

Each of its inputs but that one has a default that works.

### W4. A workflow leaves no step between two workflows

It goes from what its developer starts with to what they asked for. Steps
that two workflows run alike are a workflow of their own, which both
call, as `engines/dagu/dags/kernel.yaml` is for `series`. A step a person runs
between two workflows is one they forget: a disk not made again after
the blktests tree changes runs the old suite.

### W5. A rerun redoes only what did not finish

A workflow cut off by a Ctrl+C, a failure, a reboot of the host or a
crash of a guest is run again, and it does again only what did not end.
The engine keeps a run's state: retried, a run starts at the step that
failed, with what the steps before it gave. Started anew, it runs every
step, and each task then does only what is left (T4, T6): a worktree
that is there stays, make builds what changed, and a check or a group
whose run the records hold is asked for and skipped (R7). A series takes
hours to build and test, and a rerun that spent them again for one step
cut off near the end would not be run.

### W6. A finding is a result, and a run that found one ran

A workflow's status, and each step's, says whether its work was done:
it is the tasks' (designs/tasks.md, U7). A check or a test that ran
succeeded, whatever it found, and blocks nothing: a failed test or a
warning is in the records, which is where a developer reads it. An
operation the next step needs, as applying the series, building a
kernel or making a disk or a machine, stops what needs it when it does
not succeed, since nothing after it can run. A run whose every step ran
ends with status 0.

### W7. A verdict that differs from the base's is run again before it stands

A test that failed on the series and passed on its base, or passed where
the base failed, may be unstable and have changed by chance: one run of
each kernel cannot tell. The workflow runs each such test again a number
of times on both kernels before a developer reads the difference as the
series'. One pass runs the whole list once on each kernel, at once, and
is a step: it files both kernels' records and commits them, so each pass
is a sample the records hold.

The list is the records' answer, `tasks/blktests/turned`, and no line a
filing printed: a group that a crash cut is filed in more than one
filing, the test that crashed in the first, and what a filing printed
is gone when the run that read it is.

The passes are the workflow's loop. blktests' `check` has no option to
repeat a test. fstests' `check` has `-i`, `-I` and `-L`, but
blktests' results hold only the last run of a test, and only a run filed
is a sample, so each pass is filed before the next starts. A pass runs
every test of the list before the next runs any again, as fstests' `-i`
repeats the whole list rather than one test several times in a row, so a
test's samples are spread over the run.

## 2. Engines

An engine runs the workflows written for it. kdevops-ng is tied to none,
and any number can be supported at once: the tasks are the same for all.

- E1. An engine's workflows are under `engines/<engine>/`, in the engine's
  own language and layout. Supporting an engine adds that directory and
  changes no task.
- E2. A workflow belongs to its engine. No format defines one for every
  engine: with nothing to translate it into each engine's language, it
  would be a second copy to keep. A workflow wanted under another engine
  is written again there, which W1 keeps cheap.
- E3. An engine can drive the tasks when it can run a command with
  arguments and an environment, read the `name=value` lines a task prints
  and branch on one or pass it on, repeat a task for each item of a list,
  and run a task again until it passes.
- E4. An engine chooses the machine that runs a step. It places a step
  that acts in the machine under test on that machine, a node of its
  inventory: a suite's start, which takes `--host .host` there, and the
  tasks that run as root in the machine, as `tasks/kernel/install`,
  `tasks/nvme/format` and `tasks/fio/start` (`designs/units.md`, 7).
  The steps that make a machine, wait for it and read its results run
  on the host, and the machine is the task's option
  (`designs/machines.md`, 5).

The engine is [Dagu]. A workflow is a YAML file under
`engines/dagu/dags`, and each of its steps runs one task or another
workflow, and nothing else: no step holds a command of a tool, a pipe
or a line of shell (W1). A step that runs its task in a unit puts
`tasks/systemd/run` and the unit's options before the task's command
line. A step that needs a fact of its task runs the
task through `engines/dagu/facts`, the engine's reader, which hands
Dagu the `name=value` lines the step names and counts a list against
the length its task prints (O1). A condition is on a fact or on an
input, and a step that waits is a task that fails until its goal is
reached, under the engine's retry. What a workflow would otherwise work
out itself, as the time before it files or the build of a suite in a
disk, is a task that prints it. What a machine runs is an input: no
task and no workflow reads it from the machine's name.

A workflow's inputs are Dagu's params, declared with a JSON Schema in
the workflow's file, each with its default (W3), and named for the
option it becomes with `_` for `-`: Dagu takes no `-` in a name. A path
is given unquoted to a task, so that the shell opens a `~`. Dagu also
exports each input to a step's environment, where a task must find
none (I3): a task assigns each variable of its own before it reads it,
and a unit of `tasks/systemd/run` gets `PATH` and `HOME` alone of the
step's environment.
An input in capitals is a tool's own variable (I2), as `LLVM`,
`NVMET_TRTYPES` and `HOST_OPTIONS`. A step that runs a kernel task in a
unit writes `--setenv=LLVM=${LLVM}` on the unit's line. Dagu hands such
an input on to a workflow that the step runs, unless that workflow
declares an input of the same name, whose default then replaces it.
`series-machine` declares `NVMET_TRTYPES` and passes it to
`suite-machine`, with the `HOST_OPTIONS` of the machine's section.
`suite-machine` writes each to a file of the machine, which the suite's
unit reads (`designs/units.md`, 7). `env_passthrough` of
`engines/dagu/config.yaml` hands `NVMET_TRTYPES` from the developer's
shell to a workflow run alone.

What Dagu does with an input shapes a workflow, each seen in a run:

- A step's command opens a `~` that starts a word and expands
  `${HOME}`. The default of an input does neither, so a default names
  no path under the home but as a word of its own, as
  `~/.ssh/guests.pub`, and the disk workflows write
  `root:file:${HOME}/.ssh/guests.pub` in the step.
- `foreach` walks a list of objects, and a step reads a key as
  `${foreach.run.find}`. An object without a key the step names fails
  the step, so the schema requires every key, an empty one too.
- An input is no shell: `;`, `$(...)` and backticks reach a task as
  text.
- A workflow passes an input on to a workflow it runs as it is
  written, and expands the home only in a variable of its own. Handed
  on as `${HOME}/.local/state/b4/...`, a tree reached git as a
  directory named `${HOME}/...`. `series-trees`, `prep-kernel`,
  `prep-qemu`, `prep-fio` and `fio-limits` therefore name the b4
  directory once, as the variable `B4` under `env`, and build each
  worktree's path from it. The workflow they run then receives
  `/home/USER/.local/state/b4/...`.
- A tree that a step names in a property of a unit is written under
  `${HOME}`, since a property takes an absolute path
  (`designs/units.md`, 3).

Dagu is run from a terminal, `dagu start`, and holds a run's state under
`~/.local/state/dagu`. No distribution but Nix ships it, and elsewhere
the branch kdevops-ng runs is built by `tasks/dagu` (principle 2).

A run fits a free CI runner: 4 processors, 16G of memory, 6 hours a
job, and artifacts as the only state between jobs. A series and its
base may thus run on different hosts, and what compares them is their
records.

## 3. How a rerun knows what ended

W5 rests on three things, and on no file of the engine's own:

- Dagu's state of a run. `dagu retry` starts a run again at the step
  that failed, and gives it the outputs of the steps before.
- The tasks. Each reaches its goal from whatever an earlier run left
  (T4) and leaves nothing half made (T6), so a step that runs again
  after it ended does no harm, and little work where its tool sees what
  is done, as make does.
- The records and the guest. `tasks/kernel/found` says whether the
  records hold a check's run, and a workflow skips the check where
  they do. Where a group was is the guest's
  (designs/guests.md, 9d): a run that starts again files what the last
  one left and resumes the group.

What a task wrote last and what a guest's share holds say what ended
under any engine, so a run whose state was lost does no harm by
starting anew.

## 3a. Open

- A run started again runs every pass of W7 again, the ones that ended
  too: nothing says which did.
- `tasks/blktests/turned` lists a test where any run of it on the
  series' commit turned, so one that an earlier run's passes showed to
  be unstable is run again by each later run.
- The base's machine and kernel are made where the records hold its
  group's run as well, since `tasks/qemu-system/binary` reads the QEMU
  the run is matched on from the machine's unit.
- `blktests-disk` makes both layers of the disk each time it runs, the
  packages too.
- A run started again builds each earlier commit of the series again,
  and then the last: the worktree moves through them, and make builds
  what each changes.
- Nothing removes a series' four worktrees and their builds.
- `series` builds the base's kernel whether or not a check or a group
  will need it.
- No workflow hands another a list a step printed. Dagu writes a
  workflow's inputs to the one it runs as a line of `name="value"`
  words, and puts a step's output into that line as it is, so the
  quotes of a JSON list end the word. `series-pass` asks
  `tasks/blktests/turned` itself for what `series-machine` asked
  already.
- No workflow runs another under a `parallel` step. In Dagu at
  `v2.19.2-84-gbacb1851ed10`, a step that is tried again in a workflow
  two levels under such a step leaves its run `queued`, and the step
  fails. `foreach` over the same list has no such fault.
- `dagu start` exits 0 where its run was cancelled, by `dagu stop`, a
  `SIGTERM` or a `SIGINT`: the task's unit stops and the later steps
  are skipped, and the exit status is that of a run that passed.

## 4. Review

Check each changed workflow against W1 to W7, E1 and E4. A finding names the
rule, the file and line, what fails, and the smaller design.

[Dagu]: https://github.com/dagucloud/dagu
