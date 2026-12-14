<!-- SPDX-License-Identifier: copyleft-next-0.3.1 -->

# Suites

A suite is a test program kdevops-ng runs on the kernel under test,
built from a developer's tree: fio, blktests, fstests and pynfs today.
This page is the pattern every suite follows, on a guest and on bare
metal, and what a new one adds. The reasons are in `designs/units.md`,
7, and in `designs/guests.md`, sections 5 and 7 to 10, and 9b for fio.

## 1. Sources of a suite's parts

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
- The monitors of ebpf-syscall are programs of a tree under review as
  well, and not a suite: `tasks/libguestfs/ebpf-syscall` builds them
  in the disk like fio, and each is linked in `/usr/local/bin`. kvio
  is left out, since it needs cargo.
- In a guest of the Nix store, the packages come from the system of
  the flake (`designs/guests.md`, 1a).

## 2. Build and install

A build of a tree lies at `~/.local/lib/PKG`, where UAPI.9 puts a
user's files, PKG being the name the suite's own install gives it. The
path is one on every machine, and the build at it is the one made for
that machine.

- In a guest: `tasks/libguestfs/SUITE --add FILE --copy-in TREE`
  builds in the disk with the guest's compiler and libraries, and
  installs into `/root/.local/lib/PKG`, which `customize` mounts over
  the shared `~/.local/lib`. It makes the users the suite's tests run
  as too, where the suite has any. Its layer is listed in
  `tasks/libguestfs/files/layers`.
- `tasks/libguestfs/SUITE-setup --add FILE` installs in the disk what
  a run needs besides the suite (`designs/units.md`, 7):
  - the units that run the suite, and the units that make a device or
    an export its tests ask for, from
    `tasks/libguestfs/files/SUITE/units`;
  - `/etc/SUITE`, the list of tools a record names and, where the
    suite has one, its config;
  - `/usr/lib/SUITE`, the four files of `tasks/krecords/files`;
  - the `tmpfiles.d` lines that make `/var/lib/SUITE`, where the units
    keep the results.
- On bare metal: `tasks/SUITE/build` and `tasks/SUITE/install` build on
  the host for the user alone, only for a suite that runs as a user.
  A suite that needs root, as blktests, fstests and pynfs do, runs in
  guests alone and has no host build.
- Each install writes `version`, the commit, and `url`, where it can be
  read, beside the build. A suite built both ways takes one list of
  build options for both, as `tasks/fio/files/configure`, so the two
  differ by their libraries alone.

## 3. Run of a suite

A suite of tests runs as a unit of the machine's disk.
`tasks/SUITE/start --host NAME ...` starts the unit with `systemctl`
and waits for it.

- NAME is a guest, reached with `systemctl --host`, or `.host` on the
  machine itself, as root.
- A workflow runs the start on the machine's node, through a workflow
  of one step, `SUITE-start` (`designs/units.md`, 7).
- A second task runs the same commands by hand in the machine, with no
  unit: `tasks/blktests/check`, `tasks/fstests/check` and
  `tasks/pynfs/testserver`.
- The unit's `facts` and `done` commands are in `designs/units.md`,
  7.
- The machine that runs a job names the job's tools, as the run
  starts. `/usr/lib/SUITE/tools` writes `machine/tools` from the list
  in `/etc/SUITE/tools`, a copy of the suite's `files/tools`. A later
  task has another `PATH` and may run on another machine, so krecord
  reads that file with the results and looks up no tool.
- A setting that differs by machine is a variable the suite reads
  itself, as blktests' `NVMET_TRTYPES` and fstests' `HOST_OPTIONS`
  (I2), in `/etc/SUITE/environment` (`designs/units.md`, 7).

fio is one program and has no unit in the disk.

- `tasks/fio/start` is a plain task (`designs/units.md`, 7, and
  `designs/guests.md`, 9b).
- `tasks/fio/prepare` captures machine and device facts, tool builds
  and job environment before `tasks/fio/start` runs `fio`.
- A suite that measures a device keeps udev from reading it during a
  run via a declarative `nowatch` rule (`90-nvme-nowatch.rules` in
  guest images, and root's udev rule on bare metal).

## 4. Results and records

- Results go to `/var/lib/SUITE/KERNELRELEASE/results` in the machine.
  For a guest that is
  `~/.local/state/qemu-system/MACHINE/SUITE/KERNELRELEASE/results` on
  the host. The directory holds `machine/`, whose `kernel` names the
  build that ran.
- `tasks/SUITE/record` writes the records on the host with `krecord`,
  and prints `filed=no` for results of another build of the tree, or
  where no results exist. A new suite needs its reader in kresults.
  The reader changes the record format, so the owner approves it.
- `requirements`, `baseline` and `turned` follow the blktests tasks of
  the same names, where the suite has such a task.
- `tasks/SUITE/version` prints the build of the suite that a disk
  holds, read from the disk with `virt-cat`, and `baseline` takes it as
  krecord's `--SUITE BUILD`. The tree a disk was made from may have
  moved since: on one host the disk held `c4a4ba7c9f37` and the tree
  described `fdd0d0c263a4`. The task fails where `virt-cat` does, as on
  a disk that a running machine holds. A suite in a closure of the Nix
  store would print its build from the closure, and no suite runs from
  a closure.
- fio's results go to `build/logs/fio-start/JOB/` of the Linux tree,
  and `tasks/fio/record` reads them there.
- A host that stays on the kernel its distribution built, as one whose
  vendor ships the driver for that kernel alone, has no build to boot.
  DIR is then that kernel's source at the commit of its package, with
  the three files of a build that a record task reads, written by the
  developer: a copy of `/boot/config-RELEASE` as `build/.config`, a
  name in `build/.config.name` and the running release in
  `build/include/config/kernel.release`. Every record task then takes
  the tree as it takes a built one, with no branch for it, and the
  record names a commit and a `.config` as any other does. Nothing
  checks the commit or the config: the developer checks out the tag of
  the package and copies the file.

## 5. Parts of a new suite

1. A profile for each family of distributions, with what the suite
   builds with and calls.
2. `tasks/libguestfs/SUITE`, building in the disk into
   `/root/.local/lib/PKG`, and its layer in `tasks/libguestfs/files/layers`.
3. `tasks/libguestfs/SUITE-setup`, and the suite's units under
   `tasks/libguestfs/files/SUITE/units`.
4. `tasks/SUITE/build`, `install` and `uninstall` only where the suite
   runs as a user on bare metal.
5. `tasks/SUITE/start`, `record` and `is-active`, the task that runs
   the suite by hand, and `files/tools` with the tools whose build
   changes what the suite reports. `baseline` and `turned` take
   krecord's `--find` and `--turned`, and `version` prints the suite's
   build in a disk.
6. A family under `tasks/qemu-system/files/families/SUITE` with its
   `shape` list, which names the setup task and the files it uploads.
7. The workflows `SUITE-disk`, `SUITE-start` and `SUITE`, whose input
   `find` is what the records find the machine's runs by.
   `suite-machine` and `series-machine` serve every family. Each takes
   the new family's name in its `family` input, and `suite-machine`
   takes an input for a setting of the machine where the suite has
   one.
8. A page under `docs/tasks/` with its Requirements, for the host's
   packages.
9. The reader in kresults.

The suites stay alike (`designs/reductions.md`, 2): what one has as a
task or a workflow of its own every suite has, under the same name and
with the same options.

## 6. Open

- A suite of tests run from the distribution's package, for one whose
  tree is not under review, would need a task to find it outside
  `~/.local/lib`. Only fio is found by `PATH`.
- Nothing adds a machine to the engine's inventory
  (`designs/units.md`, 9).
