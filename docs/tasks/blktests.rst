.. SPDX-License-Identifier: copyleft-next-0.3.1

========
blktests
========

`blktests`_ tests the block layer and its drivers. Its tests load modules
and make devices, which no user on a host may do
(:doc:`/getting-started/requirements`). blktests therefore runs as root
in a guest. The guest boots the kernel under test
(:doc:`/getting-started/guest`), built with the ``blktests``
:term:`profile <Profile>`. blktests is built from your tree in the
guest's disk, with the guest's own compiler and libraries. It is
installed as root's ``~/.local/lib/blktests`` in the guest, and the
guest mounts root's ``~/.local/lib`` over ``~/.local/lib`` of your home
(:doc:`libguestfs`):

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/kernel/merge_config --directory ~/linux \
       --profile guest+blktests+block-layer
   $ tasks/libguestfs/install \
       --add ~/.local/state/qemu-system/guest/work.qcow2 \
       --distribution debian-14 --profile blktests
   $ tasks/libguestfs/blktests \
       --add ~/.local/state/qemu-system/guest/work.qcow2 \
       --copy-in ~/blktests
   $ tasks/libguestfs/blktests-setup \
       --add ~/.local/state/qemu-system/guest/work.qcow2

:src:`tasks/libguestfs/blktests` writes the commit of your blktests tree
to ``~/.local/lib/blktests/version``, so that a record can name the
commit. Beside that file, the task writes ``url``: the address of the
commit on the first remote of the tree that has the commit and an
``https`` address. Each install replaces the install before it whole. A
test that your tree removed is therefore gone from the guest. The task
also makes the user ``blktests``, as whom a few tests run commands.

:src:`tasks/libguestfs/blktests-setup` installs in the disk what a run
needs besides the suite: the units, the config and the directory of the
results (:doc:`libguestfs`). The ``blktests`` profile holds the build
dependencies of blktests and the tools that its tests call.

Run a group
===========

:src:`tasks/blktests/start` runs a group, or one test of a group, in a
machine, on the kernel that the machine runs. The task returns when the
group is done:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/blktests/start --host guest --group loop
   $ tasks/blktests/start --host guest --group block/001
   $ tail --follow \
       ~/.local/state/qemu-system/guest/blktests/7.3.0-rc5-00135-g0123456789ab/results/loop.stdout

The task starts the unit ``blktests@GROUP.service`` of the machine's
service manager and waits for it. It reaches that manager as
:cmd:`systemctl` does with ``--host``. The unit is a file of the
machine's disk. It runs blktests' ``check`` as root, with root's
capabilities. The unit of a single test has a dash in place of the slash
of the test's name, as ``blktests@block-001.service``.

The task succeeds when the group ran, whatever its tests found. A failed
test is written to the group's records as a failure, and is not a
failure of the task. The task fails when the group did not run: when
``check`` itself returned an error, when the guest stopped, or when the
guest did not boot. When a run of the group is still going in the
machine, for example a run that a stopped workflow left there, the task
starts no second run. The task then waits for that run and reports how
it ended.

In the machine, as root, you run the same command line with ``--host
.host``. The task then starts the unit on the machine's own service
manager. A guest has your home at its host path, so the checkout is
there under the same name as on the host.

blktests runs each nvme test once on each transport of its
``NVMET_TRTYPES`` variable. Where the variable is unset or empty, the
config names all four transports: loop, tcp, rdma and fc. The unit reads
the variable from ``/etc/blktests/environment`` in the machine, and a
machine without the file runs all four.
:src:`tasks/libguestfs/write` writes the file in the disk of a stopped
guest, which the ``suite-machine`` workflow does for a machine with
transports of its own:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/libguestfs/write \
       --add ~/.local/state/qemu-system/blktests-nvme-tcp-series/work.qcow2 \
       --write /etc/blktests/environment:NVMET_TRTYPES=tcp

:src:`tasks/blktests/check` runs a group by hand, as root in the
machine. It runs the commands of the unit in your terminal and starts
no unit. It reads ``NVMET_TRTYPES`` from its environment, and one
transport takes a quarter of the time:

.. code-block:: console
   :caption: guest
   :class: cmd-guest

   $ tasks/blktests/check --group block
   $ NVMET_TRTYPES=tcp tasks/blktests/check --group nvme

The task succeeds when the group ran, whatever its tests found. It
keeps the results where the unit keeps them, and no record is written
of its run.

Results
=======

A group's results go to ``/var/lib/blktests/KERNELRELEASE/results`` in
the machine, where KERNELRELEASE is the release of the kernel that the
machine runs. In a guest, ``/var/lib/blktests`` is a link to
``blktests/`` of the machine's state directory, which the host shares.
The host therefore has the results under
``~/.local/state/qemu-system/NAME/blktests/KERNELRELEASE/results``,
where NAME is the name of the machine. Two machines, for example two
transports of the nvme group, keep their results apart, and so do two
kernels in one machine:

.. code-block:: text

   ~/.local/state/qemu-system/guest/blktests/7.3.0-rc5-00135-g0123456789ab/results/
   ├── machine/            the guest's processors and memory, blktests' commit, the kernel
   ├── block-003.stdout    what check printed, and block-003.stderr
   ├── block-003.done      check ended, pass or fail: how the unit ran it
   ├── block-003.exclude   the tests a run that stopped got through
   └── block/003/          the group or test asked for
       └── nvme-QEMU_NVMe_Ctrl_nvme0_1/  the device, or nodev
           └── block/
               └── 003     status, runtime, description, exit status, date

The files of a group are named after the group, and the files of a
single test have a dash in place of the slash of the test's name, as
``loop-001.stdout``. A test that failed leaves its output beside the
test's file, as ``003.out.bad``, ``003.full`` and ``003.dmesg``. When a
run starts, the unit removes the files that an earlier run of the same
group or test left. It expects the records of that earlier run to be
written already. ``machine/kernel`` names the build that ran: its
release, and the first twelve digits of the sha256 of its ``.config``.
With it, the tasks that read the results never take the results of
another build for the results of this build. The unit writes the output
of ``check`` to the files as the output comes, and not to the guest's
journal. That output is where blktests says why a test did not run, and
a :term:`record <Record>` reads the reason from there.

:src:`config <tasks/blktests/files/config>` is the file that ``check``
sources. It names the NVMe namespaces of the machine as the devices of
the tests that need a device. Each such test runs once on each namespace
and overwrites it. The second namespace has metadata, which a few tests
ask of their device. The group being run chooses the devices, as the
section on parallel guests describes. The config names the namespaces by
the links that udev makes from the namespace id and the serial of the
controller. The kernel's names follow the order of its scan, so a record
named after a kernel name could hold either namespace. The records
therefore take the long names. The machine reads the config from
``/etc/blktests/config`` of its disk. A change to the file of the
checkout takes effect once ``blktests-setup`` has run again on the disk
of the stopped guest. `blktests' own page`_ lists the other settings
that the config can make.

.. literalinclude:: ../../tasks/blktests/files/config
   :language: bash
   :caption: tasks/blktests/files/config
   :start-at: dev_group=

Test requirements
=================

A machine shows which tests it cannot run only when each test runs,
unless blktests' ``check`` stops at the requirements of each test. The
``--require-only`` option of ``check`` does that. The option needs a
blktests tree that has it, and whose nvme tests take the kernel's name
of a device from the device's sysfs directory, as the links of the
config need. Install such a tree, and
:src:`tasks/blktests/requirements` prints the tests of a group that the
machine cannot run, each with its reasons. The task runs as root in the
machine, on the kernel that the machine runs:

.. code-block:: console
   :class: cmd-guest

   $ tasks/blktests/requirements --group nvme
   nvme/047 (tr=loop) (test different queue types for fabric transports) [not run]
       nvme_trtype=loop is not supported in this test
   nvme/064 => nvme-QEMU_NVMe_Ctrl_nvme0_1 (exercise the nvme metadata usage with passthrough commands) [not run]
       /dev/disk/by-id/nvme-QEMU_NVMe_Ctrl_nvme0_1 does not have metadata

``check`` skips a test that could run with the reason ``requirements
met``, and the task leaves such tests out of what it prints. Every group
takes under a minute on a machine of two vCPUs. The task writes no
records. A record of that skip would stand over the verdict of a full
run, and the skip says nothing about the kernel.

The answer depends on the kernel, the disk and the config. One machine
therefore gives the answer for every machine of the family that shares
them. The task reads ``NVMET_TRTYPES`` from its environment, as
``tasks/blktests/check`` does, and checks the nvme group on all four
transports where the variable is unset. The ``blktests-requirements``
workflow builds the kernel, makes the disk from your blktests tree, and
makes the machine ``blktests-requirements``. It then asks about each
group of ``groups`` in that machine. Dagu runs that step in the machine,
so the machine has to be a node of Dagu's inventory
(:ref:`engines-dagu-nodes`):

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start blktests-requirements -- \
       directory=~/linux copy_in=~/blktests 'groups=["block","nvme"]'

Records
=======

A :term:`record <Record>` of a test is stored under the build of the
kernel that the test ran on. A series' tests are therefore compared with
its base's tests in the same way as its build is compared with the
base's build (:doc:`/records`). One task on the host writes the guest's
results to records, with the ``blktests`` command of kresults'
:cmd:`krecord`:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/blktests/record --directory ~/linux --machine guest \
       --shape HEX --group loop

:src:`record <tasks/blktests/record>` takes the results from the
machine's state directory, under the release of the kernel that the tree
built (`Results`_). ``--group`` is the group that the machine runs, the
one that ``resume`` asks about below. ``machine/kernel`` there names the
build of the tree, so the guest has to have run that build. The machine
also has to be running, because the record names its QEMU. Each test
gets a record, named after the device that the test ran on:

.. code-block:: text

   ~/.local/state/krecords/linux/v7.3/blktests/block-layer/guest/x86_64/gcc/
   └── blktests/
       ├── nodev/loop/001.json
       └── nvme-QEMU_NVMe_Ctrl_nvme0_1/block/003.json

The record names the machine under test and the commit of blktests,
both taken from ``machine/`` of the results, and the QEMU that the
machine runs. The record links the commit where a remote of your
blktests tree with an ``https`` address has the commit. A test that did
not run is a skip, with the reason that blktests printed. A group that
did not run is one skip, ``nvme-QEMU_NVMe_Ctrl_nvme0_1/block.json``. A
test that runs once for each condition has a record for each condition,
in the directory that blktests names for the condition:
``nvme-QEMU_NVMe_Ctrl_nvme0_1_tr_loop/nvme/035.json``.

Run the task again after another group: the records already written are
left as they are. The task prints ``filed=yes``. It prints
``filed=no``, and succeeds, when there is nothing to write yet: no
results, or results of another build. A failure to write the records is
a failure of the task.

The records also hold the guest's console since the group first
started, which QEMU writes to ``console.log`` in the machine's state
directory. A test that was running when the guest crashed or hung left
no result of its own. Its record marks the test as failed, with the
console from the test's start as its output, and the console line that
shows the crash.

A group that ran to the end, whose ``.done`` file the results hold, gets
one more record, ``blktests/GROUP.json``. That record carries ``HEX``,
the machine's shape from :src:`shape <tasks/qemu-system/shape>`. As the
unit ends, it writes into ``.done`` what the guest's service manager
shows of the unit. From that file, the record has an entry for each of
the unit's two runs of ``check``, with:

- the command line;
- its start and stop times;
- ``check``'s own exit status, 1 where a test failed.

Nothing in the group's record is worked out from the tests, except the
number of tests written to records.

For a series' run, written after its base's run, the task also prints
the lines that :cmd:`krecord` prints for each test whose verdict differs
from the base's verdict:

- ``introduced=TEST DEVICE`` for a test that failed where the base's run
  passed, or that crashed the machine where the base's run did not fail;
- ``fixed=TEST DEVICE`` for a test that passed where the base's run
  failed.

``DEVICE`` is the directory of the test's record, as ``nodev_tr_tcp``.

Reuse a run
===========

A group on a tree is the same run as an earlier run when the commit, the
``.config``, the blktests build, the QEMU and the machine's shape match,
and the earlier run ran to the end. :src:`baseline
<tasks/blktests/baseline>` asks :cmd:`krecord` before the machine runs,
in the tree that the machine would run on. It prints ``found=yes`` with
the ``record=``, ``run=``, ``started=``, ``status=`` and ``tests=`` of
the latest such run, or ``found=no``:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/blktests/version \
       --add ~/.local/state/machines/blktests-debian-14/work.qcow2
   version=c4a4ba7c9f37
   $ tasks/blktests/baseline --directory ~/linux-base --find nvme \
       --shape HEX --blktests c4a4ba7c9f37 \
       --qemu /usr/bin/qemu-system-x86_64
   found=no

``--find`` is the group. ``--blktests`` is the build of blktests that
the run names. :src:`version <tasks/blktests/version>` prints the build
that a disk holds, which it reads from the disk with :cmd:`virt-cat`.
``--qemu`` is the QEMU program that
the machine will run. The records name that program too, and
:src:`binary <tasks/qemu-system/binary>` prints it for a machine that is
made (:doc:`qemu-system`). A tree with uncommitted changes never
matches. One reused run is one sample, so it cannot show that a test is
unstable. Run the group again where that matters.

Resume a stopped group
======================

A group's tests run one after the other, and the guest, the host or you
may stop the group before its last test. The guest of a machine of the
blktests family restarts itself when the kernel panics, instead of staying
up with no test running. ``panic=-1`` on its kernel command line does
this, and :src:`machine <tasks/qemu-system/machine>` takes that command
line from the family's ``cmdline`` file. Copy the words to a machine
file of your own.

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/blktests/resume --directory ~/linux \
       --machine blktests-nvme-tcp-series --group nvme
   resume=yes

:src:`resume <tasks/blktests/resume>` reads what the group printed. A
group with a ``.stdout`` file and no ``.done`` file stopped. For such a
group, ``resume`` writes ``GROUP.exclude`` beside those files and prints
``resume=yes``. ``GROUP.exclude`` lists the tests whose lines come
before the last line, and the test that crashed the guest. The next run
of the group skips those tests. Write the records of what the stopped
run left first, with ``record``, because the next run empties its
directory. The skipped tests keep the records they have, and the test
that stopped the guest is written to the records as failed.

A run that stops again adds its tests to the file. A run that ends, with
a pass or a fail, writes ``.done``, and the next run is a whole run
again: ``resume`` prints ``resume=no`` and removes the file. ``resume``
does the same for a run that stopped before the machine's disk was last
made, because that run may have used another blktests, or another build
of the tree.

A group that the guest is still running has not stopped, and ``resume``
would mislead there. :src:`is-active <tasks/blktests/is-active>` prints
``active=yes`` while the machine that ``--host`` names runs a
``blktests@...`` unit, of a group or of a single test, and ``active=no``
otherwise. A oneshot unit is
``activating`` while its tests run, so ``systemctl is-active`` alone
answers that the unit is not active. A guest that answers nothing gives
``active=unreachable``, once ssh gave up on it (:ref:`guest-ssh`), and
needs a reset.

Hangs without a panic
---------------------

A test that runs past its limit fails, and the group goes on.
:src:`files/config <tasks/blktests/files/config>` sets
``TEST_TIMEOUT=600`` as that limit, and ``TIMEOUT=60``, the most seconds
that a test runs ``fio``. The limit belongs to blktests
(Documentation/running-tests.md, "Hard Time Limits"). It is a systemd
scope that the guest's ``check`` opens through ``busctl``, which the
guest's ``systemd`` provides. Before ``check`` stops the test, it has
the kernel log the stacks of its blocked tasks. The record of a run that
timed out keeps that kernel log.

When the processes of the test survive ``SIGKILL`` in uninterruptible
sleep, the device is wedged, and every later test would hang on it.
``check`` then records the test as failed, with the processes and their
kernel stacks. It writes ``GROUP.wedged`` in the group's directory,
stops every run, and exits 3. The unit fails with 3 and writes no
``.done``. ``resume`` then prints ``reset=yes`` beside ``resume=yes``,
and excludes the wedged test and every test that ran. The guest needs a
reset (:doc:`qemu-system`) before the group goes on. Otherwise
``resume`` prints ``reset=no``. A group started again while the mark is
still in place fails at once with 3.

To run a stopped group whole instead, remove its ``.stdout`` and
``.exclude`` files from the results directory (`Results`_). A test that
ran on several transports or devices, as ``nvme/012``, is skipped whole
once any of its runs started.

Parallel guests
===============

A group runs in one guest, and a host has room for more than one guest.
Each group gets a guest of its own on the series' kernel and another on
the base's kernel, and the guests run side by side. The names below tell a
reader the suite, the group, the transport and the kernel of each
machine. Where two series are tested at once, a name of the series
follows:

.. code-block:: text

   blktests-block-series        blktests-block-base
   blktests-nvme-tcp-series     blktests-nvme-tcp-base
   blktests-nvme-rdma-series    blktests-nvme-rdma-base

No task reads the group or the transport from a machine's name.
``--group`` names the group, and ``NVMET_TRTYPES`` the transports. The
nvme group is the long one, and it is split by transport: each of its
machines has one transport in its ``/etc/blktests/environment``, and
the machines share one config file.

The machines form a family, as qemu-system-generator reads one.
``blktests-.qemu.d`` of ``~/.config/qemu/systemd`` holds the settings
that every machine named ``blktests-*`` has, taken from
:src:`tasks/qemu-system/files/families`:

- ``20-devices.conf`` in ``blktests/blktests-.qemu.d``: the devices of
  the groups that need more than two namespaces. These are a SCSI disk,
  a second NVMe controller with four namespaces, and a third controller
  with two zoned namespaces.
- ``10-machine.conf``: the lines that the machines of every suite share.

A machine's own file is written from ``template.qemu`` there, with its
vsock number and its kernel. The disks under test are sparse files that
the machine makes empty at each start, so they take no room until a test
writes to them.

The two zoned namespaces have 256 zones of 4M each. The zbd group runs
on the first zoned namespace, and on ``/dev/mapper/blktests-zoned``, a
device-mapper device over the second zoned namespace.
:src:`blktests-zoned.service
<tasks/libguestfs/files/blktests/units/blktests-zoned.service>` makes
that device at boot, because zbd/007 asks for one. The scsi group runs
on the SCSI disk alone. Every other group runs on the namespaces of the
first controller, and also on the SCSI disk unless the group is nvme.
The unit that runs a group names the group to the config in
``BLKTESTS_TESTS``, and so does :src:`tasks/blktests/check`. blktests'
own ``check`` run without either has no such name, and the config then
chooses the devices as for a group other than zbd and scsi.

blktests runs a test on a device of the test's own, its
``fallback_device()``, only when ``TEST_DEVS`` is empty, and it decides
that once for each run of ``check``. The config's ``fallback_tests``
names the tests that only their own device serves. The one test there
is scsi/009. It needs a SCSI disk with atomic writes, which the SCSI
disk of QEMU does not have, so it runs on a scsi_debug disk. The unit
therefore runs ``check`` twice on the same machine:

- The first run loads :src:`fallback <tasks/blktests/files/fallback>`
  after the config. ``fallback`` empties ``TEST_DEVS`` and runs those
  tests alone.
- The second run loads the config alone, and runs the rest of the group
  on the devices above. Among those tests are block/007 and zbd/001 to
  006, which have a device of their own too.

A unit for one test ends the first run at once, and runs a listed test
on its own device in the second run. A test that fails in the first run
stops neither run, and its record still says that it failed. The same
holds for an error of ``check`` itself in the first run. The unit
succeeds when the second run ran, as the description of ``start`` above
says.

No machine downloads or installs anything. Three :term:`workflows
<Workflow>` that Dagu runs (:doc:`/engines/dagu`) do that work, and none
of the three needs a file changed by hand. The first workflow makes one
disk from a distribution's image, with the packages and blktests from
your tree in it. No machine starts that disk itself:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start blktests-disk -- \
       distribution=debian-14 copy_in=~/blktests

The workflow downloads the image to ``~/.local/state/machines`` when the
image is not there yet, and makes two disks beside it:

- ``blktests-debian-14-packages``, with ``overlay``, ``customize`` and
  ``install`` of :doc:`libguestfs`;
- ``blktests-debian-14``, an overlay of the first disk, with
  ``blktests`` and ``blktests-setup``.

Root takes the key ``~/.ssh/guests.pub``. The packages are those of
``profile``, or of ``blktests`` without ``profile``, with ``+fio`` added
when ``fio`` names your fio tree. Making the disk again leaves the
machines' disks without their backing file.

The second workflow makes a machine from its name, its tree and its
distribution, with a disk that is an overlay of the disk that the first
workflow made:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start suite-machine -- \
       machine=blktests-nvme-tcp-series family=blktests disk=blktests \
       directory=~/linux NVMET_TRTYPES=tcp
   $ dagu --config engines/dagu/config.yaml start suite-machine -- \
       machine=blktests-nvme-tcp-base family=blktests disk=blktests \
       directory=~/linux-base NVMET_TRTYPES=tcp

The second workflow runs these tasks:

- :src:`family <tasks/qemu-system/family>` of :doc:`qemu-system` makes
  the family's directory in ``~/.config/qemu/systemd`` equal to the
  directory in the repository.
- :src:`machine <tasks/qemu-system/machine>` writes the machine's file,
  with a vsock number that no other machine has, and the root of its
  distribution's image.
- ``overlay`` makes the disk under the machine's name, as an overlay of
  the first disk.
- ``write`` writes ``NVMET_TRTYPES`` to ``/etc/blktests/environment`` of
  that disk, where the input names a transport (`Run a group`_).

The guest takes the machine's name as its host name from the machine's
file, and root's key comes from the first disk.

The family's file runs as it is, and what a series asks of its machines
is added beside that file. With ``qemu``, the workflow has a machine run
the QEMU that a tree of yours built, through :src:`qemu
<tasks/qemu-system/qemu>` of :doc:`qemu-system`. With ``drop_in``, the
machine takes the lines of a file, through :src:`drop-in
<tasks/qemu-system/drop-in>`. Such a file holds the options that a
series tests on a namespace, and sets them by the device's id, ``ns0``
or ``ns1``. :src:`tasks/qemu-system/files/drop-ins` holds the drop-in
files kept in this repository:

.. literalinclude:: ../../tasks/qemu-system/files/drop-ins/20-nvme-mam.conf
   :language: ini
   :caption: 20-nvme-mam.conf
   :start-at: [QEMU]

``30-nvme-mam-multipath.conf`` adds such a namespace, shared by the two
controllers of one subsystem, so the guest has a multipath head over two
paths. ``20-nvme-mam-16k-2m.conf`` sets up the namespace of
``20-nvme-mam.conf`` with an atomic boundary of 16k, on a controller
that takes 2 MiB in a command.

:src:`remove <tasks/qemu-system/remove>` takes a machine away again,
with its disk and what its guest left. A workflow takes away everything
that these two workflows made: every machine of the family, the family's
lines, and, with ``distribution``, the disk that the machines were
overlays of. The images and the records stay:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start family-remove -- \
       family=blktests distribution=debian-14

The third workflow runs groups in a machine and writes their records. It
starts the machine, waits for the guest to boot, and runs each group or
test of ``group``. It then writes the records of what each group or test
left, whether it passed or not. Dagu runs ``start`` in the machine, so
the machine has to be a node of Dagu's inventory
(:ref:`engines-dagu-nodes`):

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml \
       start blktests -- machine=blktests-nvme-tcp-series \
       directory=~/linux shape=HEX find=nvme 'group=["nvme"]'

``find`` is the group of blktests that the machine runs, which
``record`` and ``resume`` take as ``--group``. The transports are the
machine's own, from its ``/etc/blktests/environment``
(`Run a group`_). ``shape`` is
the shape that :src:`shape <tasks/qemu-system/shape>` prints of the
files that made the machine, and the records name it. The workflow
returns when the group is done. Its status is 0 when the group ran and
its records were written, whatever its tests found. When a test cut the
group short, with the guest down or hung, the run fails once the records
of what the group left are written. The same command line run again
resumes the group. The ``series`` workflow runs the two machines of a
series side by side (:doc:`/engines/dagu`).

The tasks of the workflow also run alone. :src:`tasks/blktests/start`
runs a group in a machine from the host, and :src:`is-active
<tasks/qemu-system/is-active>` of :doc:`qemu-system` says whether a
machine has booted. Both tasks reach the machine as ``systemctl --host``
does.

Size the machines to the host. Each machine takes the processors and
memory that the family's file names. When there are more guests than
the host has processors, the tests that measure time fail.
``systemctl --user stop machines.target`` stops all the machines.

Base kernel
===========

A series' tests are compared with the same tests on its base, so the
base needs those tests too. That takes a second guest that boots the
base's kernel, built with the same profiles. Make the second guest as
the first was made, with a state directory, a disk set up for blktests
and a vsock number of its own. Name the base's tree in its machine's
file. Give the second guest the QEMU and the devices of the first guest,
so that the kernel is the only difference. Then run the same groups,
and write their records with the base's tree:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/blktests/start --host guest-base --group loop
   $ tasks/blktests/record --directory ~/linux-base --machine guest-base \
       --shape HEX --group loop

For a series posted on a list, the ``series`` workflow does all of this
from the series' Message-ID, with ``machines`` (:doc:`/engines/dagu`).

The series' page then says of each test how it went on both kernels:
``passes on both``, or what the series changed.

Confirm a changed verdict
=========================

One run of a test is one sample. A test that failed on the series and
passed on its base may fail on either kernel the next time. Run the test
again on both kernels before you believe the difference. The machines
are up, so each run takes only the test's own seconds, and its record
joins the earlier records:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml \
       start blktests -- machine=blktests-nvme-tcp-series \
       directory=~/linux shape=HEX find=nvme \
       'group=["nvme/033","nvme/034"]'
   $ dagu --config engines/dagu/config.yaml \
       start blktests -- machine=blktests-nvme-tcp-base \
       directory=~/linux-base shape=HEX find=nvme \
       'group=["nvme/033","nvme/034"]'

``group`` takes tests as it takes groups, in one list. A test given
twice runs twice, and each run is written to the records. A test that
fails does not stop the next one, and the status is 0 when the records
of every run were written. The page shows the last run on each kernel,
and every run under it. A test that passes and fails on the same kernel
is unstable on that kernel, whatever the last runs on the two kernels
say.

:src:`turned <tasks/blktests/turned>` asks the records which tests
changed verdict, for a group and the tree of a series:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ NVMET_TRTYPES=tcp tasks/blktests/turned --directory ~/linux \
       --turned nvme
   test=nvme/033
   test=nvme/045
   tests=2

A test is listed when a run of it on the series' commit, under the
tree's ``.config``, failed and the base's run passed, or passed and the
base's run failed. A test that changed verdict on a transport that
``NVMET_TRTYPES`` leaves out is not listed. The ``series`` workflow runs each
listed test again on both kernels, ten times unless ``confirm`` says
otherwise.

.. _blktests: https://github.com/linux-blktests/blktests
.. _blktests' own page: https://github.com/linux-blktests/blktests/blob/master/Documentation/running-tests.md
