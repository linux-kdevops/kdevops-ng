<!-- SPDX-License-Identifier: copyleft-next-0.3.1 -->

# Output of a unit

A task's unit writes what the task and its tool print to two files, and
everything that reads the output reads those files. `tasks/systemd/run`
is the code, and rules U1 and U2 of `designs/tasks.md` the short form.
This page holds the reasons and the measurements, so a change to it
starts from them. `designs/units.md`, 4, holds the measurements of the
unit's streams.

## 1. Files

```text
build/logs/<subsystem>-<task>/stdout
build/logs/<subsystem>-<task>/stderr
build/logs/<subsystem>-<task>/<object>/stdout    of one object or file
```

- The caller names the directory, as `--directory` of
  `tasks/systemd/run`. A workflow names one in `build/` of the tree a
  task is given, which is the one place in a tree a unit may write
  (principle 4). A tree with no build of its own gets a `build/` for
  them.
- No directory is named for the commit. A run empties its two files
  first, so nothing grows and nothing needs removing, and the record
  says which commit a run was on. `build/logs/` sits beside kbuild's own
  directories, so no task could tell which others to delete.
- A task that checks one object or file has a directory for each, so
  two checks of one tree do not share a file.
- A file a later task reads, as a series' cover mail, goes in the
  directory of the task that wrote it.
- A suite's unit in a machine writes its two files beside the suite's
  results, named for the run (`designs/units.md`, 7).

## 2. Journal

The journal drops lines of a unit that prints fast. A unit that printed
30,001 lines gave back 24,991, and an empty line was gone. The same unit
writing to a file kept 30,002 of 30,002. A record or a task that reads a
tool's output back must get all of it, so neither reads the journal.

The journal also needed setup on the host: storage on disk for a user's
journal, and the identifier trick, since journald names a line's unit
only while the process that wrote it lives.

## 3. Files written by systemd

`StandardOutput=append:FILE` and `StandardError=append:FILE` are
settings on the logged `systemd-run` line. No task writes the two files
with shell of its own, and the files are complete when a record task
reads them, after the unit ended.

- Two files, not one. A record holds a tool's warnings and errors, its
  standard error (R2). The order between a line of one file and a line
  of the other is lost, which costs a record nothing: a compiler's
  warning names its own file.
- `append:`, with the files emptied before the run. `truncate:` empties
  them again as each command of the unit starts, `ExecStopPost=`
  included, which prints the unit's last lines into `stderr`.
- No `--pipe` for a unit that wraps a task either. A unit that has its
  caller's streams writes to a closed pipe once the caller is gone, so
  no later caller can wait for it, and `systemd-run --host` refuses
  `--pipe` for a remote machine (`designs/units.md`, 4).
- No `tee` for the two files. `systemd-run --pipe` hands the unit the
  caller's own streams and overrides `StandardError=`, so a file would
  need a pipeline around the task. A setting takes one target: systemd
  has no file-and-terminal form.
- The lines the unit prints as it stops land in `stderr`, each after
  the mark `unit:`, and krecord leaves them out of the recorded output
  (`designs/units.md`, 6).

## 4. Tail and its sleep

With the output in files the terminal shows nothing, so `tail --follow`
shows the two files as they grow. `tail --pid=PID` reads what is left
and exits once PID is gone. `tasks/systemd/run` cannot be that process,
or tail would print after it returned, and killing tail outright can
lose the last lines. So it starts a `sleep infinity` for tail to watch,
and ends it when the unit is done.

Showing nothing while the tool runs and printing the files at the end
would drop both lines. A build then looks hung for minutes.

## 5. Name of the unit

`<subsystem>-<task>-<pid>.service`, the pid being that of
`tasks/systemd/run`.

- A name the caller knows. `systemd-run --wait` leaves its unit running
  when it is interrupted, and `tasks/systemd/run` stops it by name
  (U6).
- No directory in it. Whether two runs may work on one tree at a time
  is a workflow's to say (T5), and the name refuses nothing.
- The dashes are systemd's own prefix form: a drop-in in
  `kernel-build-.service.d/` reaches every run of the task (U5).

## 6. Working directory

`systemd-run` looks up a command named by a relative path from the
directory it is started in. `tasks/systemd/run` passes `--same-dir`, so
the unit runs in the caller's directory, where the task's path is
found. A task whose tool is a script of the tree changes to the tree
itself, as `tasks/kernel/checkpatch` does for `scripts/checkpatch.pl`,
as a developer would.
