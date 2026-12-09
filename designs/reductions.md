<!-- SPDX-License-Identifier: copyleft-next-0.3.1 -->

# Reductions

Each layer has one job (`designs/tasks.md`, 1): a tool does the work,
a task holds the commands a developer would type, systemd runs what
lasts, and a workflow orders, repeats and chooses. This page measures
how far the tree keeps to that, and lists what can still be removed.
Every item is open until its change is made, and is deleted then.

## 1. Size of each layer

The lines are those `wc --lines` counts in the committed files, and for
the tasks the lines that are neither blank nor a comment.

| Layer                          | Files | Lines |
|--------------------------------|-------|-------|
| Tasks, without their comments  |   151 |  2936 |
| Files of tasks, under `files/` |   259 |  4322 |
| Workflows of Dagu              |    47 |  4524 |
| Designs                        |    12 |  3950 |
| Pages of `docs/`               |    32 |  7472 |
| Tests                          |    11 |  1134 |

The tasks keep the rules. None runs `sudo`. None calls another task
but `tasks/systemd/run`, whose tool takes a task as its operand. None
holds a command in `sh -c` but `tasks/systemd/run`, for the command a
unit runs as it stops (`designs/units.md`, 5). The median task has 15
lines that are neither blank nor comments. The workflows, the designs
and the pages are each larger than the tasks, so that is where a cut
pays.

## 2. Parity of the suites

A reduction keeps the suites alike. What one suite has as a task or a
workflow of its own, every suite has, and what is shared is shared by
all of them. A file that two of three suites share leaves the third to
be explained, which costs a reader more than the repeated lines do.

- `suite-machine` makes a machine of any family, since the steps are
  the same for all four but the one that writes a family's setting of
  the machine.
- Each suite keeps its disk workflow. `blktests-disk` has two steps for
  fio's tree that the disks of fstests and pynfs have no use for, so
  one workflow for the three would hold steps that two of them skip.
- Each suite keeps its run workflow. `blktests` records and resumes a
  run that was cut short, and `fstests` and `pynfs` do not. One
  workflow for those two alone would break the parity.
- Each suite of tests has a setup task and a workflow of one step for
  its start, `SUITE-setup` and `SUITE-start`.
- No suite has a `group` task. What a machine runs is an input of
  `series-machine` for every family, and no task reads it from the
  machine's name.
- Each suite's record task names the machine's results itself, under
  the machine's state directory.

## 3. Workflows

- `kernel-check` holds 26 calls of three workflows, each 8 to 16
  lines that differ in the check's name and its option. A list that a
  `foreach` walks would halve the file. It stays as it is: each check
  is a step with its own condition, which a reader finds by its name
  and a rerun starts from.
- `suite-machine` takes `disk` beside `family` because the fio family
  has no disk of its own. A fio disk made as an overlay of blktests',
  or one family for both, removes the input.
- A step that runs a task in a unit repeats the tree's path in the
  unit's directory, in its two properties and in the task's option
  (`designs/workflows.md`, W1).

## 4. Tasks

- The three setup tasks of `tasks/libguestfs` each loop over the files
  they upload to build virt-customize's options. The loop stays:
  `virt-customize --copy-in` copies a directory as a directory, and
  the units go beside the system's own.
- The build, install and uninstall tasks of smatch and of sparse have
  the same body but for the tool's name. They stay apart: a task is
  named for what a developer asks for (T2), and the six files are 70
  lines.
- 15 tasks of `tasks/kernel` each carry make's variables for a
  reproducible build, and six tasks the lines that read a tree's
  commit and its address. They stay: a task sources no file
  (`designs/units.md`, 2).
- `tasks/krecords/files/tools` is a program of 47 lines with a loop and a
  branch for each package manager. It finds which package or store
  path a tool came from, for the record. It stays in Bash and here: it
  runs in the machine under test, which alone can ask its package
  manager, and krecord there would make Python and krecord a
  requirement of every guest and bare-metal machine.

## 5. Designs and pages

- `designs/guests.md` is 1059 lines, and its sections run 8, 9, 9d,
  9e, 9a, 9c, 9b. It holds three subjects: how a guest boots, how a
  suite runs in a machine, and how a series is tested. A file for
  each, numbered in order, loses no rule and lets a change be reviewed
  against the one it touches. `designs/machines.md` took the sections
  on a task's machine and on remote machines, and `designs/units.md`
  the units of a suite in a machine.
- The designs are longer than the tasks they rule. A rule whose reason
  is a measurement keeps the measurement. A passage that describes
  what the code does, as a list of a workflow's steps, repeats the
  code and goes.
- Every task has a `##` header, and its page under `docs/tasks/` says
  again what the task does. The pages are prose that orders the tasks
  into a procedure, so a list built from the headers would replace
  part of each and needs an extension of Sphinx to build it.

## 6. Environment

`designs/tasks.md`, 8, lists what a task's environment holds beyond
I2. A task run by hand clears none of it, and a unit of
`tasks/systemd/run` hands the task `PATH` and `HOME` alone.
