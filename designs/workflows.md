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

### W2. A workflow gives a task its inputs in the task's forms

It passes an option on the task's command line and sets a tool's variable
in the task's environment (I1, I2). Its own inputs are its engine's: how
they are declared, given and checked is that engine's way (section 2). An
input keeps the name of what it becomes: `ref` for `--ref`, `ARCH` for
kbuild's.

### W3. A workflow started with only what it works on runs

Each of its inputs but that one has a default that works.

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
is a step: it files the base's records, then the series', and commits
them, so each pass is a sample the records hold and a run cut off redoes
only the passes that did not end (W5).

A list longer than a bound is not run again, and the run says so. A
series that changes that many verdicts broke something wide, which more
samples do not make plainer, and ten passes of a long list outlast the
six hours a free GitHub runner gives a job.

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

A run fits a free CI runner: 4 processors, 16G of memory, 6 hours a
job, and artifacts as the only state between jobs. A series and its
base may thus run on different hosts, and what compares them is their
records.

## 4. Review

Check each changed workflow against W1 to W7 and E1. A finding names the
rule, the file and line, what fails, and the smaller design.

[Dagu]: https://github.com/dagucloud/dagu
