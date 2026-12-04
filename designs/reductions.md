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

## 2. Workflows

- One workflow per suite repeats another. `fstests-disk` and
  `pynfs-disk` differ in the suite's name, its package profile and the
  task of the last layer, and `blktests-disk` adds fio's tree. One
  `suite-disk` with the suite as an input removes about 120 lines.
  `suite-machine` already replaced three such workflows.
- `fstests` and `pynfs` differ in the names of the two tasks they run.
  `blktests` adds the steps that record and resume a run cut short. A
  suite's run can be one workflow once fstests and pynfs resume as
  blktests does, or if blktests' extra steps skip where a suite has no
  such task. About 65 lines go for the first two alone.
- `kernel-check` holds 26 calls of three workflows, each 12 to 16
  lines that differ in the check's name and its option. A list of
  checks that a `foreach` walks would cut the file from 428 lines to
  under 200. No run has tried a `foreach` whose items carry a
  condition each.
- `suite-machine` takes `disk` beside `family` because the fio family
  has no disk of its own. A fio disk made as an overlay of blktests',
  or one family for both, removes the input.

## 3. Tasks

- The identity of a build, the release and the hash of `.config`, is
  computed in `tasks/common/results`, `tasks/fstests/record` and
  `tasks/pynfs/record`. `tasks/common/kbuild` can hold it once.
- `tasks/fstests/record` and `tasks/pynfs/record` differ in the
  suite's name alone, and `tasks/blktests/record` in what
  `tasks/common/results` gives it. One file under `tasks/common`,
  which each sources, leaves three tasks of a header and two lines.
- `tasks/fstests/group` and `tasks/pynfs/group` print a constant,
  `group=auto` and `group=all`. A constant is a default of the
  workflow's input, and the task that checks the machine's name is
  `start`.
- The four tasks of `tasks/libguestfs` that add a suite to a disk each
  loop over the suite's unit files to build `--upload`, `--chown` and
  `--chmod` options. `virt-customize --copy-in` takes a directory at
  once. Whether it leaves the owner and the mode the units need has not
  been tried.
- The build, install and uninstall tasks of smatch and of sparse have
  the same body, since `tasks/common/tool` holds what differs. They
  stay apart: a task is named for what a developer asks for (T2), and
  the six files are 17 lines.
- `tasks/common/tools` is a program of 47 lines with a loop and a
  branch for each package manager. It finds which package or store
  path a tool came from, for the record. That is a producer's work,
  and krecord could do it for every producer.
- A task reads its suite's parameters from the machine's name:
  `tasks/common/group`, `tasks/common/fstests` and `tasks/common/pynfs`
  parse it, and each workflow repeats the pattern in its schema. I1
  asks for an option for each thing a task works on. A name that
  carries them says what a machine tests wherever it is listed, and
  costs 46 lines and a format that two layers must agree on.

## 4. Designs and pages

- `designs/guests.md` is 1227 lines, and its sections run 8, 8a, 8b,
  9, 9d, 9e, 9a, 9c, 9b. It holds four subjects: how a guest boots,
  how a suite runs in a machine, how a series is tested, and fio on
  bare metal. A file for each, numbered in order, loses no rule and
  lets a change be reviewed against the one it touches.
- The designs are longer than the tasks they rule. A rule whose reason
  is a measurement keeps the measurement. A passage that describes
  what the code does, as a list of a workflow's steps, repeats the
  code and goes.
- Every task has a `##` header and most have a section of a page under
  `docs/tasks/` that says the same. A page that is built from the
  headers leaves the page to hold what a header cannot: the order of
  tasks in a procedure, and the reasons.

## 5. Environment

`designs/tasks.md`, 8, lists what a task's environment holds beyond
I2. A list of the variables a task keeps would replace the loop that
unsets the ones in lowercase.
