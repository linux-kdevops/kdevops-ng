<!-- SPDX-License-Identifier: copyleft-next-0.3.1 -->

# Reductions

Each layer has one job (`designs/tasks.md`, 1): a tool does the work,
a task holds the commands a developer would type, systemd runs what
lasts, and a workflow orders, repeats and chooses. This page measures
how far the tree keeps to that, and lists what can still be removed.
Every item is open until its change is made, and is deleted then.

## 1. Size of each layer

| Layer                         | Files | Lines |
|-------------------------------|-------|-------|
| Tasks, without their comments |   140 |  1690 |
| `tasks/common`                |    21 |   557 |
| Files of tasks, under `files/`|   201 |  3751 |
| Workflows of Dagu             |    43 |  3930 |
| Designs                       |    11 |  2940 |
| Pages of `docs/`              |    37 |  7505 |
| Tests                         |    10 |  1035 |

The tasks are the smallest layer, and keep the rules: none runs
`sudo`, none calls another task, and none holds a command in `sh -c`
but `tasks/pynfs/start`, for a wait that systemd has no setting for.
The median task has 10 lines that are not comments. The weight is in
the workflows, the designs and the pages, so that is where a cut pays.

## 2. Parity of the suites

A reduction keeps the suites alike. What one suite has as a task or a
workflow of its own, every suite has, and what is shared is shared by
all of them. A file that two of three suites share leaves the third to
be explained, which costs a reader more than the repeated lines do.

- `suite-machine` makes a machine of any family, since the steps are
  the same for all four.
- Each suite keeps its disk workflow. `blktests-disk` has two steps for
  fio's tree that the disks of fstests and pynfs have no use for, so
  one workflow for the three would hold steps that two of them skip.
- Each suite keeps its run workflow. `blktests` records and resumes a
  run that was cut short, and `fstests` and `pynfs` do not. One
  workflow for those two alone would break the parity.
- Each suite keeps its `group` task, though the ones of fstests and
  pynfs print a constant. `series-machine` asks
  `tasks/FAMILY/group` which group a machine's name runs, and blktests
  reads it from the name. A default in a workflow would serve two
  suites and not the third.
- `tasks/common/results` finds a machine's results for every suite's
  record task.

## 3. Workflows

- `kernel-check` holds 26 calls of three workflows, each 12 to 16
  lines that differ in the check's name and its option. A list that a
  `foreach` walks would halve the file. It stays as it is: each check
  is a step with its own condition, which a reader finds by its name
  and a rerun starts from.
- `suite-machine` takes `disk` beside `family` because the fio family
  has no disk of its own. A fio disk made as an overlay of blktests',
  or one family for both, removes the input.

## 4. Tasks

- The four tasks of `tasks/libguestfs` that add a suite to a disk each
  loop over the suite's unit files to build `--upload`, `--chown` and
  `--chmod` options. The loop stays: `virt-customize --copy-in` copies
  a directory as a directory, and the units go beside the system's
  own.
- The build, install and uninstall tasks of smatch and of sparse have
  the same body, since `tasks/common/tool` holds what differs. They
  stay apart: a task is named for what a developer asks for (T2), and
  the six files are 17 lines.
- `tasks/common/tools` is a program of 47 lines with a loop and a
  branch for each package manager. It finds which package or store
  path a tool came from, for the record. It stays in Bash and here: it
  runs in the machine under test, which alone can ask its package
  manager, and krecord there would make Python and krecord a
  requirement of every guest and bare-metal machine.
- A task reads its suite's parameters from the machine's name:
  `tasks/common/group`, `tasks/common/fstests` and `tasks/common/pynfs`
  parse it, and each workflow repeats the pattern in its schema. I1
  asks for an option for each thing a task works on. A name that
  carries them says what a machine tests wherever it is listed, and
  costs 46 lines and a format that two layers must agree on.

## 5. Designs and pages

- `designs/guests.md` is 1034 lines, and its sections run 8, 9, 9d,
  9e, 9a, 9c, 9b. It holds three subjects: how a guest boots, how a
  suite runs in a machine, and how a series is tested. A file for
  each, numbered in order, loses no rule and lets a change be reviewed
  against the one it touches. `designs/machines.md` took the sections
  on a task's machine and on remote machines.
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
I2. A list of the variables a task keeps would replace the loop that
unsets the ones in lowercase.
