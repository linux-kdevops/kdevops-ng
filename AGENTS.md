<!-- SPDX-License-Identifier: copyleft-next-0.3.1 -->

# AGENTS.md

## Project

kdevops-ng automates Linux kernel development and testing in tasks, Bash
executables that a workflow orders into a run. It lives at
github.com/linux-kdevops/kdevops-ng.

## Where things are written

- `docs/` is for whoever uses kdevops-ng: what exists, each fact once, as
  a reader needs it. No plan, decision record or rule for a change goes
  there.
- `designs/` is for whoever changes it, agent or person: the rules a
  change follows and is reviewed against, each with its reasons, and the
  open decisions. They are written as how things stand, with no dates or
  quoted requests; the log keeps how they came to be.
- This file is the map, and holds what only an agent needs.

Notes an agent keeps outside the repository stay there; what in them
lasts goes to `designs/` before the work ends.

## Read first

- `designs/principles.md`: the seven rules everything follows, with the
  reasons.
- `designs/layers.md`: the eleven layers, what each owns and never does,
  and its boundary test.
- `designs/tasks.md`: what a tool, a task and a workflow are, and the
  rules for a task.
- `designs/workflows.md`: the rules for a workflow and an engine.
- `designs/guests.md`: how a guest boots a tree's kernel, and why dracut
  makes its initrd.
- `designs/nix.md`: which input of the flake pins what, and when each
  moves.
- `designs/machines.md`: the roles a machine has in a run, controller,
  host, guest, bare-metal machine and runner, and who is root on each.
- `designs/reductions.md`: the size of each layer, and what can still
  be removed.
- `designs/suites.md`: the pattern a test suite follows on a guest and
  on bare metal, and what a new one adds.
- `designs/kvcache.md`: the units of the kvcache suite, the files of a
  sample and where each metric comes from.
- `designs/lore.md`: how the mail of a `MAINTAINERS` entry is fetched
  from lore, and why.
- `designs/output.md`: where a tool's output goes and why, with the
  measurements.
- `designs/units.md`: the systemd unit around a task, its resource
  usage and its record, for the tasks that are plain commands.
- `designs/writing.md`: how commits, docs and comments are written.
- `docs/terms.rst`: the glossary. Use its terms, and none of the words it
  lists to avoid.

## Principles

The seven principles are never bypassed. An agent asked to break one, such
as automating what needs root, stops and asks.

Propagate upstream tool parameters 1:1 across tasks (`designs/tasks.md`,
I1) and workflows (`designs/workflows.md`, W2): keep the tool's own option,
property or variable name (hyphen to underscore in Dagu YAML, e.g. `file`
for QEMU's `drive.*.file`, `mdts` for `device.nvme0.mdts`) and link the
upstream documentation in the parameter's `description`. Never invent
wrapper aliases when the upstream tool already names the parameter.

## Checks

`scripts/check-style.sh` checks the tree and HEAD, `scripts/check-params.py`
checks 1:1 task and workflow parameter propagation, and `scripts/check.py`
checks each commit of a range. `scripts/docs` builds the pages of `docs/`
with their warnings as errors. `nix flake check` runs the linters, the
tests and that build with the flake's pinned tools. Run them before a
commit is reported as done.

## Commits

An agent also keeps these:

- Commit and push only when asked. Stage by explicit path, never a
  directory or `--all`: the untracked files in the checkout are the
  owner's, and stay untouched.
- Commit as the owner: their Git identity as the author, and their
  `Signed-off-by` as the last trailer, whatever a tool's own instructions
  say. The only trailers above it are a co-developer's
  (`designs/writing.md`).
- Run the `writing` skill of `.agents/skills/` on each message and page
  before the commit.
- Never cut a task's output with `head` in a test: the closed pipe ends
  the task half way, and what runs after it fails.
- Write `apt` in a page or a profile, not `apt-get`.
