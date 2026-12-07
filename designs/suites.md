<!-- SPDX-License-Identifier: copyleft-next-0.3.1 -->

# Suites

A suite is a test program kdevops-ng runs on the kernel under test,
built from a developer's tree: fio, blktests, fstests and pynfs today.
This page is the pattern every suite follows, on a guest and on bare
metal, and what a new one adds. The reasons are in `designs/guests.md`,
sections 5 and 7 to 10, and in 9b for fio.

## 1. Where a suite's parts come from

A suite's parts come from these places.

- The distribution's packages give what a suite builds with and what
  its tests call: compilers, headers, nvme-cli, xfsprogs, an NFS
  server. In a guest, a profile of `tasks/libguestfs/install` installs
  them, one file for each family of distributions,
  `tasks/libguestfs/files/profiles/{debian,fedora,ubuntu}/SUITE`. On a
  host, root installs them from the list on the suite's page
  (principles 1 and 2).
- A suite that is a tree of tests, as blktests, fstests and pynfs are,
  is built from the developer's tree, so a run tests the commit they
  have checked out and a record names it. It is never the
  distribution's package.
- A suite that is one program, as fio is, is run by its name from
  `PATH`, and no task names the directory of an install. A host takes
  it from the distribution's package, from the Nix shell or from an
  install of the developer's tree, and changes among them by `PATH`
  alone. In a disk that `tasks/libguestfs/fio` built, the tree's build
  is first on `PATH`, as `/usr/local/bin/fio`, ahead of the
  distribution's fio that the `blktests` profile installs. blktests'
  own tests then run that build too.
- In a guest of the Nix store, the packages come from the system of
  the flake (`designs/guests.md`, 1a).

## 2. Where a suite is built and lies

A build of a tree lies at `~/.local/lib/PKG`, where UAPI.9 puts a
user's files, PKG being the name the suite's own install gives it. The
path is one on every machine, and the build at it is the one made for
that machine.

- In a guest: `tasks/libguestfs/SUITE --add FILE --copy-in TREE`
  builds in the disk with the guest's compiler and libraries, cleaning
  first, and installs into `/root/.local/lib/PKG`, which `customize`
  mounts over the shared `~/.local/lib`. Its layer is listed in
  `tasks/common/layer`.
- On bare metal: `tasks/SUITE/build` and `tasks/SUITE/install` build on
  the host for the user alone, only for a suite that runs as a user.
  A suite that needs root, as blktests, fstests and pynfs do, runs in
  guests alone and has no host build.
- Each install writes `version`, the commit, and `url`, where it can be
  read, beside the build. A suite built both ways takes one list of
  build options for both, as `tasks/fio/files/configure`, so the two
  differ by their libraries alone.
- The disk holds what the guest itself needs for the suite as well: the
  users its tests run as, the units that make a device a test asks
  for, an NFS export. It holds no unit that runs the suite and no share.

## 3. How a suite runs

`tasks/SUITE/start --directory DIR --host NAME ...` runs the suite
once on the kernel the Linux tree in DIR built, as one transient unit of
`tasks/common/unit`.

- NAME is a guest, reached with `systemd-run --host`, or `.host`: the
  user's own manager on bare metal, or root's in a guest a developer is
  on.
- A suite that needs root's capabilities sets `privileged`, which a
  guest's manager alone accepts. One that runs for hours sets
  `unit_name`, so a later start joins a run still going. One that runs
  from its own directory sets `working_directory`. One whose runs share
  a machine's directory sets `stem`, which names the two files of each
  run, as `GROUP.stdout`.
- `tasks/common/facts`, or a script of the suite's own as fio's
  `before`, is an `ExecStartPre=` that keeps the machine's facts, the
  install's commit and the kernel's build.
- The machine that runs a job names the job's tools, as the run
  starts. `tasks/common/tools` writes `machine/tools` from the list in
  the suite's `files/tools`: each tool as that machine's `PATH` has it,
  with its build, which is the commit of an install, a path of the Nix
  store or the distribution's package. A later task has another `PATH`
  and may run on another machine. `record` therefore hands krecord
  that file, and krecord looks no tool up. `tasks/common/done` is the
  `ExecStopPost=` that writes `.done` where the run ended having run.
- A suite that measures a device keeps udev from reading it during a
  run, as fio's `before` does with `nowatch` (`designs/guests.md`, 9b).
- Config is a file of the checkout. What differs by machine is an
  option of the start, as fstests' `--section`, or a variable the suite
  reads itself, as blktests' `NVMET_TRTYPES` (I2), so a machine has no
  config of its own.

## 4. Results and records

- Results go to `build/logs/SUITE-start/MACHINE/` of the Linux tree,
  beside `machine/`, whose `kernel` names the build that ran.
- `tasks/SUITE/record` files them on the host with `krecord`, and
  prints `filed=no` for results of another build of the tree or none.
  A new suite needs its reader in kresults, which is a change of the
  format and the owner's to approve.
- `is-active` asks for the start's unit by name. `requirements`,
  `baseline` and `turned` follow blktests' where the suite has the like.
- `tasks/SUITE/version` prints the build of the suite that a disk
  holds, read from the disk with `virt-cat`, and `baseline` takes it as
  krecord's `--SUITE BUILD`. The tree a disk was made from may have
  moved since: on one host the disk held `c4a4ba7c9f37` and the tree
  described `fdd0d0c263a4`. A suite in a closure of the Nix store would
  print its build from the closure, and none runs there yet.

## 5. What a new suite adds

1. A profile for each family of distributions, with what the suite
   builds with and calls.
2. `tasks/libguestfs/SUITE`, building in the disk into
   `/root/.local/lib/PKG`, and its layer in `tasks/common/layer`.
3. `tasks/SUITE/build`, `install` and `uninstall` only where the suite
   runs as a user on bare metal.
4. `tasks/SUITE/start`, `record` and `is-active`, on
   `tasks/common/unit`, `facts` and `done`, and `files/tools` with the
   tools whose build changes what the suite reports. `baseline` and
   `turned` take krecord's `--find` and `--turned`, and `version`
   prints the suite's build in a disk.
5. A family under `tasks/qemu-system/files/families/SUITE` with its
   `shape` list, and the workflows `SUITE-disk` and `SUITE`, whose
   input `find` is what the records find the machine's runs by.
   `suite-machine` and `series-machine` serve every family.
6. A page under `docs/tasks/` with its Requirements, for the host's
   packages.
7. The reader in kresults.

The suites stay alike (`designs/reductions.md`, 2): what one has as a
task or a workflow of its own every suite has, under the same name and
with the same options, and what is shared is shared by all.

## 6. Open

- A suite of tests run from the distribution's package, for one whose
  tree is not under review, would need a task to find it outside
  `~/.local/lib`. Only fio is found by `PATH` yet.
