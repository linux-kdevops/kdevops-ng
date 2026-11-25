<!-- SPDX-License-Identifier: copyleft-next-0.3.1 -->

# Guests

A guest boots the kernel a tree built on a distribution's own
userspace. This page holds why its parts are as they are, so a change
starts from the reasons. The tasks are in `tasks/libguestfs`,
`tasks/dracut` and `tasks/kernel`, and `docs/tasks/` says how to run
them.

## 1. A directory for each method

`tasks/libguestfs` makes a guest from a distribution's cloud image:
it downloads the image, makes the guest's disk as an overlay of it,
and sets the disk up with `virt-customize`. The directory is named for
the method, so another way to make a guest gets a directory beside it
and the two share no task. A machine that is no local QEMU guest, as a
cloud instance, has no task yet. What makes it exist is a directory
beside `tasks/qemu-system`, written when one is needed.

## 2. The kernel comes from the build

QEMU loads `build/arch/<arch>/boot/bzImage` itself, so a rebuild
reaches the guest at its next start, with nothing installed in its
disk. The modules come the same way: `tasks/kernel/modules_install`
puts them in `build/mod-install/`, the host shares that directory over
virtiofs, and the guest mounts it over `/usr/lib/modules`. The mount
point is `/usr/lib/modules`, not `/lib/modules`: `/lib` is a link on a
merged-usr root, and systemd refuses a mount whose path runs through a
link.

The release names the commit: `tasks/kernel/merge_config` always merges
`CONFIG_LOCALVERSION_AUTO=y`, so a build is `7.3.0-rc5-00135-gHASH` and
never `7.3.0-rc5+`, and a tree with changes not committed says so. The
same commit builds the same files on any host: `tasks/common/kbuild`
gives make the commit's date as `KBUILD_BUILD_TIMESTAMP`, one user, host
and version, and maps the tree's path out of the debug information. An
option a profile lacks is a fragment added to the profile:
`merge_config` takes no option to enable one.

The directory is replaced in one rename (`mv --exchange` of a
directory made beside it), and the one it replaced stays as
`build/mod-install.old` until the next run: the guest that runs holds
the old inode, and a share emptied or half filled under it fails the
guest's next module load. The engine makes the kernels before it stops
the machines, so a guest runs while the modules are made.

Two things are built in, since the guest uses them before it can load
a module (`tasks/kernel/files/profiles/guest`):

- virtiofs, which mounts the share that holds the modules;
- vsock, which systemd's ssh generator has sshd listen on early in the
  boot.

## 2a. A machine that stands in for bare metal installs its kernel

A kernel for real hardware is installed, not loaded by QEMU: `make
install` hands the image to the distribution's `installkernel`, which
makes the initramfs and the bootloader's entry. What that needs of a
`.config`, and whether a distribution boots the result, is tested on
a machine of the `disk` family before it is on a host nobody can
reset.

- The machine's file names no kernel. The firmware, SeaBIOS, starts
  the image's GRUB, and the distribution's kernel boots first and
  stays in the menu, the way back from a kernel that does not boot.
  With the drop-in `20-uefi.conf` the firmware is OVMF, and the kernel
  needs the `uefi` profile: without the EFI stub and x86's handover
  protocol Fedora's GRUB loads no kernel, and Debian's and Ubuntu's
  boot it the BIOS way, with no `/sys/firmware/efi`. The install
  refuses a kernel without the stub where UEFI booted the machine: the
  other way to learn it is a machine that waits at GRUB's menu.
- Fedora's installkernel does not make a release with `rt`, `auto`,
  `uki` or `64k` in its name the default, and `dirty` has `rt`: a
  build of a tree with changes not committed installs and the old
  kernel boots. A worktree's build is never dirty.
- The install runs in the guest, as root (principle 1), from the tree
  at its path in the home share: `kernel-install@.service`, which a
  task on the host starts with `systemctl --host`, as a suite's unit
  (section 8). `tasks/kernel/install` is the same line for a machine a
  developer is on.
- `modules_install` and `install` compile nothing, so the guest has
  make and strip and no compiler. All three distributions installed a
  build in 8 s.
- The disk has no share of the host's modules: `modules_install` would
  write through it into the host's build.
- `10-machine.conf` has `nodefaults=`, and Debian's kernel resets the
  machine after GRUB where it finds no display card, so the family
  adds one.
- An image's root has no room for a second kernel: Ubuntu's had 61 MiB
  free. The disk is resized and the profile grows the root.
- Fedora's kernel enforces SELinux, and root's home is on a share that
  holds no label, so sshd refuses the key. The profile sets permissive.

## 3. The initrd, and why dracut makes it

The kernel builds its root file system's driver as a module, so it
cannot mount the guest's root itself. An initrd made for that kernel
loads the driver and mounts the root, then the modules share.

The share is a line of the guest's own `/etc/fstab`, marked
`x-initrd.mount`, which the initrd's systemd reads from the root it
has mounted. A `dracut --mount` line in the initrd's own fstab did the
same on most boots and hung some: systemd found an ordering cycle
between that mount and `local-fs.target`, broke it by dropping a job,
and at times the job it dropped was the root's mount. With the line in
the guest's fstab no cycle is reported.

`dracut` makes it on every distribution the project supports, Debian
included, where the distribution's own tool is `mkinitramfs` of
initramfs-tools. That one cannot do it:

- It reads the modules from `/lib/modules/<release>` of the host and
  takes no option for another directory (`MODULESDIR` in
  `/usr/sbin/mkinitramfs`). The build's modules would have to be
  installed in the host's root, which needs root and leaves a kernel's
  modules on a host that never boots it (principles 1 and 4).
- It has no option for a mount of its own. The modules share would
  need a hook under `/etc/initramfs-tools`, again the host's.

`dracut --kmoddir` reads the modules where the build put them, and it
runs without root. Its keyboard and font
modules, `i18n` and `console-setup`, write under `/var/lib` and fail
without root, and a guest on a serial console and ssh needs neither, so
the task leaves them out.

On Debian and Ubuntu the program is in `dracut-core`. The `dracut`
package replaces initramfs-tools and makes the host's own initrd again,
which is not ours to change.

## 4. One guest profile, and one for a distribution that asks more

`guest` lists what any distribution's userspace boots on. `AUDIT` is
off in it, as `core/systemd.config` sets it. Debian's cloud image
starts no audit daemon. Fedora's does: `auditd.service` and
`audit-rules.service` fail without the option, the boot ends
`degraded`, and a workflow that waits for `running` never goes on.

What one distribution's userspace needs beyond the others goes in a
profile of its own, joined as `guest+fedora+<subsystem>`: the shared
profile stays what every guest needs, and no guest builds another's
options. `fedora` has one fragment, `core/audit.config`. The units are
not masked in the image instead: the guest then runs as Fedora ships
it, and the image's setup has no branch for a distribution. The price
is a build of its own, and so records of its own, for a Fedora guest.

## 5. The disk is set up before the first boot

A cloud image expects cloud-init to name the machine and bring its
keys. `tasks/libguestfs/customize` disables cloud-init and does it with
`virt-customize` on the stopped disk, which takes seconds and needs no
boot.

- Root's `authorized_keys` holds the one key the task is given.
- The developer's home mounts at the path it has on the host, so a
  tree and the checkout are at one path on both sides.
- That home is root's home in the guest. A login lands in the
  developer's files with their shell's settings, and a file either side
  makes there is the developer's on the host, since virtiofsd maps the
  guest's root to them. `/etc/passwd` is edited for it: `usermod`
  refuses a user that runs a process, as root does in the appliance.
- Read-only mounts cover `~/.ssh`, `~/.config/systemd` and
  `~/.local/share/systemd` of that home in the guest. The guest's root
  owns every file of the share, and could otherwise read the
  developer's keys, add a key ssh trusts on the host, or a unit the
  developer's service manager starts at the next login. The rest of
  the home is open to it, which is the price of one path on both sides.
- Over `~/.ssh` the disk's `/root/.ssh` is mounted, with the key. A
  setting of sshd cannot name another place: for a connection over
  vsock systemd starts sshd with `AuthorizedKeysFile` on its command
  line, which a file under `/etc/ssh` does not override.
- A file for systemd-networkd asks for DHCP on every Ethernet card.
  Debian's and Ubuntu's images run networkd with no configuration once
  cloud-init is off. Fedora's runs NetworkManager, which asks by itself,
  and its networkd is off, so the one file serves all three and the
  task has no branch for a distribution.
- A card no DHCP server answers, as one on a segment guests share,
  takes a link-local address, and multicast DNS, which
  systemd-resolved leaves off, names each guest `NAME.local`. Guests
  thus reach each other by name with no address written for any of
  them, and no task has to know which guests share a segment.
- Each fstab line the task adds carries the option `x-kdevops-ng`,
  which mount ignores, so a second run finds and removes the lines of
  the first.

A disk is made by layers (`tasks/common/layer`): `overlay`, `customize`,
`install`, `blktests`, each changing `work.qcow2` in place, which
a kill leaves half made and a timestamp cannot tell from a whole one.
Each task writes `layers/NAME` of the disk's directory last. It removes
its own file and the later ones first, and `overlay`, which makes the
disk anew under a temporary name, all of them. The file of the last
layer of a disk is what an engine takes as the disk's target.

## 6. What a test needs is a profile

A guest that tests a subsystem needs that subsystem's tools. They are
listed where the kernel's options for it are: a profile of the same
name, under `tasks/libguestfs/files/profiles`, joined with `+` as the
kernel's are. The file holds virt-customize's own commands, which
`--commands-from-file` reads, so the task adds no format of its own
and a profile can do whatever virt-customize can. libguestfs has no
name for such a file; "profile" is this project's.

A package's name is its distribution's, and one tool may have three.
The profiles are thus kept for each family, `debian`, `fedora` and
`ubuntu`, and the task picks the directory from the distribution's
name, the part before its release. A profile is repeated where the
three agree: a file that reads the same is clearer than a rule for
when they share one.

## 7. A suite is installed for the developer, and runs from their home

A test suite, as fio, blktests or fstests, is built on the host from
the developer's tree and installed for that user alone, under
`~/.local/lib/SUITE`, where UAPI.9 puts a user's files (principle 2).
Nothing of it goes to a system directory and no step needs root. A
guest mounts the developer's home at the same path (section 5), so the
one install serves the host, a guest and bare metal at one path, and
no task tells them apart.

- The tree is the developer's, given to the task, so the guest runs the
  commit they have checked out, and a test under review is tested
  before it is merged.
- The build links the host's libraries, and a guest has them only where
  it runs the host's distribution and release. A build turns off each
  optional library the suite would take wherever the host has it, and
  the suite's profile in the disk installs the rest. A guest of another
  distribution needs a build of its own, which no task makes yet.
- The suite's own files, its jobs or tests, stay in the checkout or the
  suite's tree, which the guest sees at the same path too.
- What a run prints and keeps goes to `build/logs/` of the Linux tree
  whose kernel ran (`designs/output.md`): the results belong to that
  build, and the tree is at one path on every machine.

fio follows this (9b). blktests and fstests are still built in the
disk by `virt-customize`, with their units installed there and their
results on a share of their own (sections 9 and 10), and are to move
to it.

## 8. A suite's task runs where the suite is

`tasks/blktests/check` runs the suite's own command on the machine it
is started on, and opens no connection. How it gets started in the
guest is the developer's, or a workflow's (T5): ssh today, an engine's
own transport later. The home share makes that one command: the
checkout is in the guest at its host path.

The guest's systemd is the second way to start a group:
`blktests@.service`, a unit file of the guest, since it stays there
(principle 3), installed with the suite. `systemctl` starts it, in the
guest or from the host with `--host`, which is systemctl's own option,
so nothing of the project carries the transport here either. The unit
is one-shot: `start` returns whether the group ran, not its verdict,
which is the record's (U7), and with `--no-block` the group outlives
the session that started it, which a command over ssh does not.
Blocking or not is the caller's to choose on that line.

Two tasks on the host act on a guest this way, `tasks/blktests/start`
and `tasks/qemu-system/is-active`: each runs `systemctl
--host`, so a workflow has a task to call for it and still holds no
command. They cannot run in the guest, where `tasks/blktests/check`
and plain `systemctl` do the same without a connection. The first
fails until the guest takes one, and the workflow repeats it (T5).

A task that ran ssh itself could not run it in a unit. A unit of the
developer's service manager that is sandboxed at all runs in a user
namespace, where the files root owns are nobody's, and ssh refuses a
configuration that neither root nor the developer owns.

## 9. A suite's config and results lie with the guest

A kernel task works in a tree, on its sources and its build, and its
output goes to that tree's `build/`. A suite works in a guest: its
results are of that machine, its devices and its userspace as much as
of the kernel. They go to the guest's state directory on the host,
`blktests/` there, which the machine's file shares under the tag
`blktests` and the guest mounts at `/var/lib/blktests`.

- The kernel's build is the first directory inside: its release and
  the first twelve digits of the sha256 of its `.config`. The guest
  boots whatever kernel its machine file names, so the name is what
  ties a result to a build, and one build's results outlast the boot
  of another's. The release alone does not: it stays as it is when the
  `.config` changes, and results of the build before were filed as
  this one's. The guest hashes `/proc/config.gz`, which holds the
  build's `.config` byte for byte, and the host the file itself.
- A unit's settings take specifiers and no hash, so
  `suite-machine@blktests.service` links the directory as `/run/blktests`
  and the service's settings name the link.
- Neither the unit nor the task takes a tree. A template's instance
  holds one name, the group, and the task needs nothing more.
- The share is its own, not a path of the home share, which would put
  the host's layout in a unit file of the guest.
- A mount unit, not a line of fstab. It is the suite's file, installed
  and replaced with it, where a line would have each run of the
  install edit a file `customize` owns.
- Nothing mounts it at boot: the service asks for it with
  `RequiresMountsFor=` and the task starts it. A machine without the
  share boots as before, and both fail there before a test runs, so
  no run leaves results in the disk by mistake.
- The directory is not in a tree's `build/`, so `mrproper` leaves the
  machine able to start.
- `machine/` under the build holds what a record of a test names
  and the suite's results lack: the guest's `/proc/cpuinfo`,
  `/proc/meminfo` and arch, the links under `/dev/disk/by-id` and
  `/dev/mapper` in `devices`, since a suite names a device by its
  link's basename alone, and the commit of the suite with the
  address to read it at, which the install wrote into the disk. The
  address is that of the first remote of the developer's tree that has
  the commit and an `https` address, and empty where none has: a
  commit no public tree holds has no link. They are copied as they are,
  with `cp`, before each run. The reader on the host takes what it needs, so the
  guest runs no code of the project and needs none of its tools.
- What the suite prints goes to two files under the build, named for
  what was asked, as a task's output goes to files (`designs/output.md`):
  blktests says why a test did not run nowhere else, and the journal
  drops lines. The unit's settings write them, the task's `tee`. The
  files are on the host as they grow, so a run is followed there.
- A requirements-only run leaves no record. `blktests-requirements@.service`
  writes what `check --require-only` prints to the share beside the group's
  own files, and check's per-test files to a private `/tmp`, because a
  record reads every result file under the build. Filed, a skip of
  "requirements met" would be the latest entry of the test's record,
  which the site shows over the full run's verdict, and it says nothing
  about the kernel. `tasks/blktests/requirements` prints from that
  file and runs no unit of the host (U1).
- A unit of its own, `suite-machine@blktests.service`, makes
  `machine/` and copies the facts. systemd opens a unit's output files
  before it runs any of its commands, and before it makes a
  `StateDirectory=`: a unit whose output lies in a directory it makes
  itself fails with status 209. The service requires that unit, which
  does not stay active and so runs again before each group.
- The machine's QEMU is named on the host, by the record task, from
  the machine's running process: nothing in the guest names the build
  of the QEMU it runs on. A record made after the machine has started
  again on another QEMU would name the wrong one.
- The records are made on the host, by a task that takes the tree: the
  commit, the `.config` and the profiles are there, and they name
  which results are that build's. A test's date is the guest's
  local time, which a cloud image keeps in UTC.
- The suite's config is a file of the same directory, read as
  `/var/lib/blktests/config`. It names devices the machine's file
  defines, so the two are kept on the host side by side, and a change
  to it needs no stop of the guest and no write to its disk. The
  project's file is one to copy and change, as a machine's is. The
  unit and the task always name it: a machine has a config, though it
  may set nothing.

## 9d. A group resumes from the test it was at

A group runs for hours, and the host, the guest or the developer may
stop it before the last test. Rerunning the whole group would repeat
every test that ended, so the rerun starts where the run stopped.

- The share holds the state, since it outlasts the guest and is on the
  host: `GROUP.stdout` shows how far check got, and the unit writes
  `GROUP.done` when its main run of check ends having run: check
  exited 0, or 1 for a test that failed, whatever the tests found (U7).
  The file holds what `systemctl show --property=ExecStart` says of the
  unit then, the line, the stamps and the exit status of each run of
  check, so the record of the group's run is check's and the manager's
  and none of it is worked out. A unit stopped, or a guest that
  crashed, ends with no exit of check's and writes none. No file of the
  engine says where a group was.
- `tasks/blktests/resume` turns `GROUP.stdout` without `GROUP.done`
  into `GROUP.exclude`, which the guest's config adds to `EXCLUDE`. check
  prints a test's line when it starts and again with its status when it
  ends, so the last line shows the test that was running. That test is
  excluded as well where `tasks/blktests/record` listed it in
  `GROUP.crashed`, from the `crashed=` facts of krecord's reading of
  the console: it stopped the guest, and running it again would stop
  it again with no end. A test cut off by a host reboot or a stop
  crashed nothing and runs again; the console decides, and its parse
  is kresults'. Its verdict is the record's. A test that ran several ways,
  as nvme/012 on each transport, is excluded whole: `EXCLUDE` names
  tests, not runs of them.
- The unit's `ExecStartPre=` removes the group's results, its files and
  `GROUP.done`, and keeps `GROUP.exclude`. The files are filed by then:
  record, resume, start, record is the order. A resume that finds a
  run with nothing printed keeps the file, and one that finds some
  adds to it, so a run that stops again loses none of the earlier
  exclusions.
- A run the guest still has is not a stopped one: `tasks/blktests/is-active`
  prints whether `blktests@GROUP.service` is `activating` or `active`,
  since `systemctl is-active` calls a running oneshot unit inactive.
  `tasks/blktests/record` prints `filed=no` and succeeds with nothing
  to file, so its failure is a real one and an engine need not ignore
  its status.
- A group that ended is a whole run the next time, and `resume` removes
  its exclude file. Stopping a run by hand and starting it whole is
  removing the group's `.stdout`.
- A crash must end the run, not hold it: `panic=-1` restarts the guest
  at once on a panic. `hung_task_panic=1` and `softlockup_panic=1` are
  not set: a hung task that recovers, as nvme/044 on rdma in 369
  seconds, would become a panic filed as a failure, and the serial
  console at loglevel 7 can itself trip a soft lockup in a chatty test.
  A hang is bounded by a time limit for each test, not by a panic (the
  next item). The words are the blktests family's
  (`families/blktests/cmdline`), not every guest's: a developer's guest
  that hangs is to be looked at, and one
  that restarts hides what it printed. QEMU keeps the guest's reboot
  in the same unit, so the console of the crash is in the journal
  after it.
- A test that hangs must end, and no panic ends one: blktests'
  `TEST_TIMEOUT` (`tasks/blktests/files/config`) stops it in a systemd
  scope and fails it, and the group goes on. The limit is under twice
  the slowest pass, once `TIMEOUT` caps fio: block/011 waited 11 hours
  on requests whose timeout never fired, and a limit of 1800 s, above
  its 1230 s pass, still cost half an hour a run. Its kernel log, with
  the stacks of the blocked tasks, is kept whatever the other kernel did. Processes
  that SIGKILL does not end, in uninterruptible sleep, wedge the device:
  every later test would hang on it, so `check` fails the test with the
  stacks, writes `GROUP.wedged`, stops all runs, and exits 3. That is a
  group that did not end (U7): the unit fails with 3 and writes no
  `GROUP.done`, which is how the host tells it from `check` failing to
  run. `tasks/blktests/resume` reads the mark: it excludes the wedged
  test and every test that ran, since the wedged one has a result and
  would run again, and prints `reset=yes`. The mark lies inside the
  directory the next start removes, so the host files it first. The
  guest is reset, not waited on, because a wedged device frees itself
  only when the request does. The scope needs `busctl` in the guest,
  and no profile installs it: the `systemd` of the Debian 14 and Fedora
  45 cloud images has it. A 11 hour hang of block/011 on 2026-11-21
  is why a limit exists at all; it stays below what any test needs.
- A guest that hangs without a panic answers nothing. The host's wait
  is ssh's, since `systemctl --host` is systemctl's own option and no
  task wraps it (T1): `ConnectTimeout`, `ServerAliveInterval` and
  `ServerAliveCountMax` of the developer's guests file bound it to
  6 minutes, and the file is the developer's, so a page says what to add
  and no task writes it. `tasks/blktests/is-active` turns the failure
  into `active=unreachable`, a fact the engine resets on.
- A machine that is wedged, or that answers nothing, is reset, not
  stopped: `tasks/qemu-system/reset` sends SIGKILL to the QEMU, as
  `stop` would ask a guest that cannot answer to power off over ssh,
  then starts it. SIGKILL and not QMP's system_reset: the unit's QMP
  socket is the generator's, for its own stop, and no task writes to
  it. The guest's disk keeps what it
  wrote, and the namespaces start empty as at every start. A reset is
  safe to run twice: an ended unit has nothing to kill, and a failed one
  starts as any other.
- The console is `console.log` in the machine's state directory, the
  log file of QEMU's serial chardev, which `10-machine.conf` names: the
  guest cannot say what it printed as it died, and its own journal is
  lost with the disk's last writes. QEMU appends to it, so a resumed
  group keeps its console across a reset or a panic, and `resume`
  empties it where a group starts afresh. It is not the host's journal
  of the machine's unit, which drops lines of a unit that prints fast:
  of 30,001 lines a guest wrote to its console the journal kept 26,670
  and the file all. A crash whose lines are lost leaves a test with no
  verdict, and none is invented.
  blktests writes `run blktests TEST at DATE` to `/dev/kmsg` before each
  test, so the host finds where a test began.

## 9e. A run of a base is found before its machine is made

Several series share one base, and its groups would run again for each.
What decides whether a run repeats an earlier one is kresults' rule,
since it holds the records (`krecord blktests --find`): the commit, the
`.config`'s digest, the blktests build, the QEMU and the machine's shape.
The tasks give it the facts and run nothing of their own:

- The shape is the SHA-256 of the files that make the machine, which
  exist on the host before it boots, so it is known before the machine
  is made. The family lists them, in `families/NAME/shape`, and
  `tasks/qemu-system/shape` hashes their names with them, from the top
  of the checkout and in the C locale's order, so the home it lies in
  does not change it. A workflow reads the same list for what makes a
  machine again, and names no file of it.
- `tasks/blktests/record --shape` files a group's whole run with it
  where the unit wrote `GROUP.done`, and an interrupted group is no run.
- `tasks/blktests/baseline` runs `--find` in the base tree. The `.config`
  is the one `merge_config` made, so no build is needed to ask. The
  QEMU is the program the caller names, since none runs yet and the
  machine's own file may change it in a drop-in.
- The base's records are filed, with its console, before its series':
  the series' log is kept only where it regressed against them.
- A check of the base is found object by object, for the objects this
  series changes (`tasks/kernel/objects`), never for the base as a
  whole. An earlier series on the same base checked the objects it
  changed, so a base whose commit and `.config` match still lacks the
  checks of the others: those are run, and the base is built for them.

## 9a. A suite runs in several guests at once

A group of blktests is the unit a guest runs, so the groups are what
runs side by side: a machine for each, on the series' kernel and on
its base's. Nothing deals tests out and nothing merges results: each
machine's share is recorded by itself, and the records of one build
lie together.

The `series` workflow, `engines/dagu/dags/series.yaml`, runs them for
two trees (section 9c): it builds both kernels, makes the disk from the
blktests tree again and makes each machine on it. The disk is what a
machine's overlay stands on, so it stops a machine that exists first.
The two machines of a name run at once, each in a run of
`engines/dagu/dags/blktests.yaml`, whose lines Dagu keeps with its
logs.

- A machine is named for the suite, the group and the kernel,
  `blktests-nvme-tcp-series`, with a name of the series after it where
  two are tested at once. The suite comes first, so the family's
  drop-in directory, `blktests-.qemu.d`, holds what every machine of
  the suite shares, its share among them: `%i` in a value is the
  machine's name.
- A machine's own file holds what no prefix of its name selects: its
  vsock number, which the generator takes as a number, and its kernel.
  `tasks/qemu-system/machine` writes it from a file with two marks, with
  a number made from the machine's name, the first 28 bits of its
  SHA-256 and 3: two tasks at once cannot take the same, as they could
  the one above the highest in use, and a second run makes it again.
  systemd-vmspawn derives its own from the machine's name too, and no
  utility of systemd gives one: machined only keeps what it is told.
  The generator passes a `[QEMU]` line on as written, so it gives none.
  The kernel is not a link in the state directory: the
  generator has systemd make a share that lies there, and that would
  reach into the developer's tree.
- `tasks/qemu-system/family` makes the family's directory equal to
  the repository's, so a line the repository no longer has goes too. The
  family's file runs as it is, with no line
  a developer must change first, so a workflow makes a machine with no
  step by hand. What a series asks of its machines is added, never
  edited in: `tasks/qemu-system/qemu` writes a drop-in of the
  machine's own that names the QEMU a tree built, and a namespace's
  options go in a drop-in of the family, as `set=device.ns0.NAME=VALUE`
  lines, QEMU's own way to set a property of a device by its id. A
  second `device=` line would be a second device, so the family's
  namespaces have ids for it. `tasks/qemu-system/drop-in` copies such
  a file into a machine's own directory, which `remove` deletes with
  the machine, and the ones worth keeping lie in
  `tasks/qemu-system/files/drop-ins`.
- The root a kernel command line names differs by distribution, the
  first partition on Debian and Ubuntu, a btrfs subvolume of the third
  on Fedora. The distribution's file under
  `tasks/libguestfs/files/images` says it, beside where its image
  comes from, and `tasks/qemu-system/machine` reads it there, so the
  machine's file has it and no family's file is per distribution.
- `download_image` leaves a link named for the distribution beside
  the image, `debian-14.qcow2`, so a workflow names an image without
  the file name its distribution gave it.
- The disk the machines are overlays of lies with the images,
  `~/.local/state/machines/blktests-<distribution>/`, one for each
  distribution, and the machines of every suite are overlays of it
  (section 9b). `engines/dagu/dags/blktests-disk.yaml` makes it over a
  layer of the packages alone, and makes both again each time it runs.
  The machine's own is a task of
  `qemu-system`, since a machine is what it works on, and it finds the
  family's files by the first word of the name, under
  `tasks/qemu-system/files/families`; `files/machines` there keeps the
  machines a developer copies and names. What a suite adds to a
  machine is the suite's task, as `tasks/blktests/config`.
- `tasks/qemu-system/remove` takes a machine away: its file and its
  state directory, the disk and the shares with it. It leaves what
  the machine shares with others, the family's lines and the disk it
  is an overlay of: removing one machine must not break the next.
  Each has a task of its own, `remove-family` and
  `tasks/libguestfs/remove`, and `engines/dagu/dags/family-remove.yaml`
  runs all three for a family, the machines first.
- A long group splits by what its config sets, the transports of nvme.
  The config reads the transport from the machine's name, so every
  machine has the same file and the same disk, any of them can run any
  transport, and the split needs no option of a unit or a task. A
  machine named for no transport runs them all.
- Each machine's disk is an overlay of one disk that has the packages
  and the suite, which no machine starts. A machine is made in
  seconds and downloads nothing.
- The namespaces are raw sparse files the machine's unit removes and
  makes at each start, with `cache=unsafe`, `discard=unmap` and
  `detect-zeroes=unmap`: a test's data is of no use after it, a flush
  that reaches the disk is time lost, and a discard gives the room
  back. They are not `null-co`, which drops what is written: tests
  that make a file system or verify what they wrote, and the metadata
  of a namespace, need it back. QEMU has no block driver that keeps
  its data in memory; a file on tmpfs would, at the price of the
  host's memory for every byte written.
- The fan-out is a workflow's. `engines/dagu/dags/blktests-machine.yaml`
  makes a machine from its name, and `engines/dagu/dags/blktests.yaml`
  starts it, waits for the boot, runs the groups it is given and files
  the records, whether a group passed or not. `series-machine.yaml`
  runs the two machines of a name at once. How many run at once is the host's
  processors and memory over what the family's file gives a machine.
  More guests than processors make tests that measure time fail.
- A machine has 4G: with 2G the kernel killed a test of the block
  group under KASAN. The unit has `OOMPolicy=continue`, so a test
  that is killed fails and the group goes on.

## 9c. A series goes from its Message-ID to records

The `series` workflow, `engines/dagu/dags/series.yaml`, is the
workflow of 9a for a series posted on a list. The Message-ID is the one
input it needs:
the trees, the base and the range all follow from it, so one Message-ID
goes in and records come out, and every other input has a default
(W3).

- The series and its base are two worktrees of the caller's tree under
  `~/.local/state/b4/<Message-ID>/`, which is where principle 4 puts
  what tasks share: in the directory of the tool that owns it, and b4
  applies the series there. The Message-ID gives the name,
  so a second run finds them. The workflow takes a Message-ID of
  letters, digits and `._@+=-` alone, so the name is the ID as posted.
  `tasks/git/worktree` adds a worktree and leaves one it finds (T4), so
  `git worktree add` is a task and not a command of the workflow (W1).
- The base is what the cover letter names, read from `tasks/b4/mbox`'s
  `base_commit=` line (O1). A series that names none stops the workflow:
  no range and no base can be named, and a guess from the tree's
  remotes is what R5 rules out.
- The profile's default is the one every blktests group runs on. A
  series of another subsystem names its own.
- A word of `machines` is a machine without the kernel it boots,
  `blktests-<shard>`, and gives one machine on each kernel, so the
  caller bounds the load by the length of the list and the workflow
  counts no processor.
- `machines` is empty by default, so no machine starts unless asked:
  every machine at once is more memory than a host has.
- A check or a group that fails stops nothing that does not need it:
  the tools say what they found and the records hold it, and the run
  ends as failed where a step did not run. A build that fails stops
  what needs its kernel.
- Machines are named without the series, so one series runs at a time.
- b4 shazam looks for a later revision of a series and applies that,
  on that revision's base, while the thread, the range and the records
  are of the Message-ID given. `tasks/b4/shazam` therefore names the
  revision, read from the subject of the thread `tasks/b4/mbox` kept,
  so mbox runs first. A later revision is another Message-ID and
  another run.

- A series no list has is a b4 prep branch, and the `prep` workflow
  takes the tree that has it checked out. b4 says what the series is,
  `tasks/b4/prep`, so nothing guesses a base (R5). Its worktrees are
  named for the change-id, which a series has before it has a
  Message-ID. They are not the developer's own tree: only what is
  committed is built, a record is never of a tree half edited, and the
  tree is free for the hours a run takes. The series is named as
  `BASE..BRANCH`, so its record has the branch as its ref though the
  worktree is detached.
- What `series` and `prep` do alike is `series-trees` (W4): each only
  says what the series is.
- Each commit of a series is built, in the series' worktree and the
  last one last, since `git bisect` may stop at any. A worktree for the
  earlier commits would keep the last one's build as it was over a
  rerun, at the price of one more tree and build for each series.
- A series and its base are built and checked with GCC and with LLVM:
  `clang-tidy` and `clang-analyzer` need LLVM's build, and a commit may
  build with one compiler alone. LLVM's two builds have worktrees of
  their own, `series-llvm` and `base-llvm`. One build directory holds
  one compiler's objects, and two compilers in it would build both
  kernels whole on every run (W5). The machines boot GCC's kernels.
- `LLVM` is an input of the workflows that build or check, handed down
  to each: Dagu gives a step an input's value over the environment's,
  so a workflow cannot leave it to the shell that started the run.

## 9b. fio runs from the developer's home

fio is the first suite to follow section 7, and differs from blktests
in these.

- `tasks/fio/build` and `tasks/fio/install` build it from the
  developer's tree into `~/.local/lib/fio`, with a link in
  `~/.local/bin`, and write the commit and its address beside it for a
  record to name. `--disable-native` keeps the build from being tuned
  to the host's processor, which QEMU may model otherwise.
- Nothing of fio is in the disk: the `fio` profile installs the
  libraries the build links, libaio and zlib, and no unit.
- `tasks/fio/start` runs fio as one transient unit, as U1 has every
  task do. A guest's system manager runs it as root, reached with
  `systemd-run --host`; on bare metal the developer's own manager does,
  named by the machine `.host`, systemd's name for the local host.
  `tasks/common/unit` takes the guest as `$host`, so the line is the
  same but for that option.
- The unit's `ExecStartPre=` and `ExecStopPost=` are two scripts of
  `tasks/fio/files`, which the guest reads from the checkout. Before
  fio: the machine's processors and memory, what the device is and its
  counters. After: fio's exit status, the counters again, the line the
  manager ran and the unit's cgroup counters. Each writes its own log,
  since fio's standard error is the record's output. `ExecStartPre=`
  fails, with the reason in that standard error, where the running
  kernel is not of the tree's release, so a host that did not boot the
  kernel under test files nothing as its; where fio does not run, as
  in a guest of another distribution; and where an atomic job's block
  is larger than the device's `atomic_write_unit_max_bytes`, for which
  fio says only `EINVAL`.
- The job is a file of `tasks/fio/files/jobs` and names no device: fio
  expands `${DEVICE}`. The device is chosen when the job runs, so a
  machine has no config. The task takes it as a link of
  `/dev/disk/by-id`, which survives a renumbering, and `ExecStartPre=`
  writes the kernel's name for it to the unit's `EnvironmentFile=`,
  which systemd reads after `ExecStartPre=` has run: a real drive's
  link holds its serial number or EUI, which would reach the record
  through anything fio prints of the file.
- A drive's numbers depend on what it was written with before, so a
  series can start with `precondition`, fio's SPRandom, once on the
  base's machine. It writes the physical capacity once at offsets that
  leave the drive as steady state does; kdevops fills the drive twice
  and writes at random until fio's `ss=` check holds, hours a drive. A
  discard before each sample would give every sample the same state
  too, a new drive's, which no one runs a drive in. The samples take
  turns after it, so what each changes falls on both kernels. A run of
  it that ends in an error stops the workflow (`tasks/fio/passed`),
  since a start succeeds where fio ran.
- A start is one sample. Its files go to `build/logs/fio-start/JOB/`
  of the Linux tree and replace the start before. Repeating is the
  workflow's (T5).
- The numbers are not extracted in the guest: `tasks/fio/record` on
  the host reads fio's JSON with `jq`, so a change to the metrics needs
  no new disk. The jobs of a file that starts several set
  `group_reporting`, which gives fio one entry in `jobs[]`, and the
  write direction of that entry is what the metrics are. The counts of
  writes and merges come from the device's `stat`, since fio gives no
  `disk_util` for a device named by a link. A sample starts at
  `job_start`: `timestamp_ms` is when fio wrote the document.
- A pass means the job ran to the end. Whether its numbers are good is
  for the records to say, against another build's.
- The machine's record names its QEMU and its shape, and the host's
  neither: `krecord` writes it as not virtual. The device's facts then
  say what the shape did.
- On bare metal, root once gives the developer the namespace with a
  udev rule (`docs/tasks/fio.rst`), and that open is enough for
  `nvme id-ctrl` and `id-ns`. The kernel under test is root's to
  install, with `tasks/kernel/install`, and a reboot. A profile makes a
  guest's kernel, which lacks the host's drivers: `kernel-host`
  configures with `make localmodconfig`, from the running kernel's
  configuration and loaded modules, the host's own answer to what it
  boots with.
- A device passed through is given by its PCI address:
  `tasks/qemu-system/passthrough` writes the drop-in, once it has
  checked what root sets up, the binding to `vfio-pci`, the group's
  node and a group of one device, where QEMU would only fail to
  start. The device goes to one running machine at a time, so
  `fio-series` with `alone` starts each for its sample.
- The drop-ins kept for a namespace, as the MAM one, are in
  `tasks/qemu-system/files/drop-ins`, for the machines of any family.
- The fio family's machines are blktests machines with their processors
  pinned, on the same disk: `blktests-disk` makes it with the profile
  `blktests+fio`.

## 10. Where a suite's files go in the guest

The guest's paths follow the UAPI group's file hierarchy
specification, which gives a package these: `/usr/lib/<package>/` for
what is its alone, private programs included, `/etc/<package>/` for
the machine's configuration of it, and `/var/lib/<package>/` for its
persistent data. It does not name `/usr/local`, and advises against
`/opt`.

- blktests is one directory of scripts, tests and helpers that run
  from where they lie, so it is installed as `/usr/lib/blktests`, with
  `prefix=/usr/lib` in place of its Makefile's `/usr/local`.
- Its configuration is given to `check` with `--config`: its own
  default is a `config` file inside its directory, which `/usr` is not
  the place for. `/etc/blktests/config` would be the specification's
  place, in the guest's disk. It is in the share instead (section 9).
- Its results go to `/var/lib/blktests`, given with `--output`
  (section 9). Its own default is `results/` inside its directory.

## 11. The console is a log

A machine's serial console is its unit's log. `TERM=dumb` on the
kernel's command line has systemd write it as plain text. Without it a
boot writes about 570 colour sequences and a handful of queries a
terminal answers: journald stores such lines as binary, and shown
whole they make the reader's terminal type the answers into its shell.

## 12. The image

A distribution is a file under `tasks/libguestfs/files/images`, sourced
by the task: the URLs, and the commands that import the distribution's
key, verify the checksums' signature and check the image. A
distribution that signs nothing leaves the first two empty. The key
goes into a gpg home made for the run, which holds no other, so a good
signature is that key's. The image reaches its directory only when it
has passed.

The images lie in one directory of the host, `~/.local/state/machines`
in the docs, and each guest's disk is an overlay of one by its path: a
distribution is downloaded once however many guests run it. The
directory is the user's `/var/lib/machines`, as `~/.local/state` is a
user's `/var/lib`. It is not under `~/.cache`: an overlay does not
open without its image, and a cache is what may be emptied. The tasks
take the directory and the image as options and name no default.

The images are Debian 13 and 14, Ubuntu 26.04 and Fedora 44 and 45. An
interim release, as Ubuntu 26.10 with nine months of support, gets no
file.

Debian signs neither its cloud images nor their checksums. Ubuntu and
Fedora sign the checksums, with keys the host's `ubuntu-keyring` and
`distribution-gpg-keys` packages hold.

## 13. What blktests lacks

The blktests profile runs with full coverage: KASAN, `DEBUG_VM` and
`DEBUG_ATOMIC_SLEEP` are in it, and no test is left skipped for a
kernel option or a guest program the tree can provide. `IKCONFIG` is a
module there, which `modules-load.d` loads in the guest. Requirements
are not compared against a base: one machine checks every group. QEMU
is not patched for a test unless it is broken.

No task relies on a change upstream blktests has not taken, except
`check --require-only` (section 9), the tests' device names, the path
of tracefs, how the nbd group reads `nbd-client`'s options, where
`make install` puts the sg programs, the limit on each test, the files
of its cgroup and check's status for its own errors, which go upstream
first. Its
patches, in the order they are offered:

1. Requirements alone. `check --require-only` stops each test after
   its requirement checks and skips it with "requirements met". A whole
   suite then shows in a minute what a machine lacks. A fix it found
   goes with it. A module that a group's own `group_requires()` loads is
   never unloaded, and the next run skips the tests that need it
   unloaded.
2. The kernel's name from sysfs. `TEST_DEVS` may name a device by a
   link, which stays with the namespace while the kernel's names follow
   the scan. nvme/039, 046, 049, 050, 059 and 067 built the kernel's
   name from the `TEST_DEV` string, and bcache's tests and md/003 from
   the devices of their array, and fail on a link. They would read it
   from `TEST_DEV_SYSFS` and `TEST_DEV_ARRAY_SYSFS_DIRS`, as block/005
   does.
3. tracefs where it is. blktests looks for it at
   `/sys/kernel/debug/tracing`, which debugfs mounts only in a kernel
   built with `TRACEFS_AUTOMOUNT_DEPRECATED`: tracefs moved to
   `/sys/kernel/tracing` in 2015, and a kernel of the profiles has no
   automount. blktrace/002 is then skipped.
4. `nbd-client`'s options from its usage. The nbd group looks for `-L`
   in `nbd-client --help`, which nbd 3.27.1 answers with a segfault:
   its `args.c` passes a NULL format to `vsnprintf()`. Run with no
   arguments it prints the same usage, as releases back to 3.24 do.
5. The sg programs where the tests look. `make install` puts
   `sg/syzkaller1` and `sg/dxfer-from-dev` in `src/`, and scsi/001 and
   scsi/002 look in `src/sg/`.
6. A limit on each test. `TIMEOUT` bounds only the tests that read it.
   `blktests@.service` is a oneshot, whose start timeout systemd leaves
   off: a hung test holds the group, the workflow and the machine.
   `check` would run each test in a transient scope,
   `blktests-GROUP-NNN.scope`. Its `RuntimeMaxSec=` is `TEST_TIMEOUT`,
   or for one test an entry `group/nnn:seconds` of `TEST_TIMEOUTS`. A
   test past it fails and the run goes on. The suite's config then sets
   the two.
7. A hung task fails the test. `_check_dmesg` does not match "blocked
   for more than". A test during which a task blocked for six minutes
   passed, its trace in no record. With the pattern, the test fails and
   the trace goes to its `.dmesg`, which the record holds.
8. What each test took. The scope of patch 6 has a cgroup of the test
   alone, which went with the scope. `check` copies its files to
   `TEST.cgroup/` beside the result, with the scope's I/O accounting
   on, and `krecord blktests` files them as the run's `resources`: a
   group's are its tests' totals and their greatest peaks.
9. A status for check's own errors. `check` exited 1 for a failed test
   and for an option it does not know alike. It exits 2 for its own
   errors, so `blktests@.service` takes 1 for success and holds no
   test of what check printed. A name that matches no test is still a
   warning and exit 0, as upstream has it.

These stay with the project:

- Running a test again, or until it fails, is a workflow's (T5).
  `engines/dagu/dags/blktests.yaml` files each run before the next, and its
  `--repeat N` and `--until-fail yes` would repeat the list and stop at
  the first failure. A loop inside `check` would write each run of a
  test over the one before.
- A limit on a whole run is the caller's: `--property=RuntimeMaxSec=`
  on the `systemd-run` line.
- A test device's name is not the namespace's. With native multipath
  a namespace's disk is numbered in the order the scan finds it: on one
  machine of eight, `nvme0n1` was namespace 2, and on another the names
  changed during a boot. A record is named for the device, so one name
  on two kernels may be two namespaces. The config names each namespace
  by udev's link by namespace id.
- What a group asks of a machine comes from where it belongs. The
  disk has `blkzone` (`util-linux-extra` on Debian and Ubuntu) and
  `multipathd` masked, by links the profile makes: the srp group
  starts its own and is not run while one is. `/etc/fscrypt.conf`,
  without which zbd/014 skips, is made in the guest by
  `blktests-fscrypt.service`, which the group's unit waits for:
  fscrypt reads the mount table of the root it runs on. The kernel
  profile has PCIe's hot plug, which block/019
  needs to bring back the device whose link it broke, and the `crc32c`
  driver of the bcache group. The family's machines have the NVMe
  controller and a SCSI disk in slots that take a hot plug, a second
  controller of four namespaces for the tests that take several
  devices, and a third of two zoned ones for the zbd group. The config
  chooses the test devices by the group, which the unit gives it as
  `BLKTESTS_TESTS`, because check sources it before it has read the
  groups. The scsi group runs on the SCSI disk alone and the nvme group
  on the namespaces alone: a device a group's tests skip would file a
  skip for each test. The config names the arrays and sets
  `USE_RXE=1`: rnbd runs on no other driver, and the nvme group's rdma
  transport and srp move from siw to rxe with it.

### What runs here

A fallback device is used only when `TEST_DEVS` is empty, and blktests
decides that once for a run of `check`. So each unit runs `check` twice
on the same machine: first with `tasks/blktests/files/fallback` loaded
after the config, which empties `TEST_DEVS` and runs only the config's
`fallback_tests`, then with the config alone, which leaves those out.
The first run's failure is ignored, as systemd stops a unit at its
first failed command, so a failed test stops neither run. The second
run ends the unit well where the group ran, and writes `GROUP.done`. A
machine of its own for the fallback cost a boot and a run of every group
for scsi/009 alone, and a second unit template would copy each unit.

`fallback_tests` lists only what no device of the machine serves. A
test with a fallback that runs on the machine's devices runs there
alone: a run on its fallback as well only repeats it, and a listed test
left in the second run files a skip beside its result.

zbd/001 to 007 run on the zoned controller, zbd/007 on a device-mapper
device over one of its namespaces, which needs a zoned `TEST_DEV` that
no fallback makes. scsi/009 needs atomic writes, which QEMU's `scsi-hd`
has not, and is the one test in `fallback_tests`: it runs on its
scsi_debug fallback in the first run.

These run nowhere here:

- nvme/056 needs the NVMe/TCP offload series, which is not in mainline,
  a NIC with that offload and a second host.
- nvme/066 needs TCG Opal, and QEMU's NVMe Security Send and Receive
  handles only SPDM. QEMU is not patched.
- srp/003 and srp/004 need dm's legacy request path, which 6a23e05c2fe3c
  removed in v4.20.
