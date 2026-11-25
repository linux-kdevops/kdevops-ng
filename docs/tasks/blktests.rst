.. SPDX-License-Identifier: copyleft-next-0.3.1

========
blktests
========

`blktests`_ tests the block layer and its drivers. It runs in a guest
that boots the kernel under test (:doc:`/getting-started/guest`), built
with the ``blktests`` :term:`profile <Profile>`, and runs as root there:
it loads modules and makes devices, which no user on a host may do
(:doc:`/getting-started/requirements`). blktests is built on your host
from your tree and installed for you alone, as ``~/.local/lib/blktests``.
A guest mounts your home at the same path, so it runs that install, of
the commit you have checked out, with nothing of it in the disk:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/blktests/build --directory ~/blktests
   $ tasks/blktests/install --directory ~/blktests
   $ tasks/kernel/merge_config --directory ~/linux \
       --profile guest+blktests+block-layer
   $ tasks/libguestfs/install --directory ~/.local/state/qemu-system/guest \
       --distribution debian-14 --profile blktests
   $ tasks/libguestfs/blktests --directory ~/.local/state/qemu-system/guest

:src:`tasks/blktests/install` writes the commit as
``~/.local/lib/blktests/version``, and its address on the first remote
of the tree that has the commit and an ``https`` address as ``url``
beside it, for a record to name. The install replaces the one before
whole, so a test your tree removed is gone from it.
:src:`tasks/libguestfs/blktests` sets the disk up for blktests: the user
``blktests`` a few tests run commands as, and the units that make the
devices a few tests ask for. The ``blktests`` profile holds what
blktests and its tests need of the guest, among them the libraries your
host's build links, so the guest runs your host's distribution and
release.

Running a group
===============

:src:`tasks/blktests/start` runs a group, or one test of it, in the
machine that boots the kernel a Linux tree built, and returns when it is
done:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/blktests/start --directory ~/linux --machine guest --group loop
   $ tasks/blktests/start --directory ~/linux --machine guest --group block/001
   $ tail --follow ~/linux/build/logs/blktests-start/guest/loop.stdout

The task runs blktests' ``check`` as one unit of the guest's service
manager, reached as :cmd:`systemctl` reaches it with ``--host``, as
root with root's capabilities. It succeeds where the group ran,
whatever its tests found: a failed test is the group's result, filed in
its record, and not the task's failure. A group that did not run, as
``check``'s own error, a guest that stopped or one that did not boot,
fails it. The unit is ``blktests-start-GROUP.service``, a test's with a
dash for the slash. A run still going in the guest, as one a workflow
that stopped left there, is joined: the task waits for it and says how
it ended.

In the guest, as root, the line is the same with ``--machine .host``,
and runs the group on the guest's own manager: the guest has your home
at its host path, so the checkout and the tree are there under the
names they have on the host.

The results
===========

A group's results go to ``build/logs/blktests-start/NAME/`` of the tree,
where NAME is the machine's: the results are of the kernel that tree
built, and two machines on one tree, as two transports of the nvme
group, keep theirs apart:

.. code-block:: text

   ~/linux/build/logs/blktests-start/guest/
   ├── machine/            the guest's processors and memory, blktests' commit, the kernel
   ├── block-003.stdout    what check printed, and block-003.stderr
   ├── block-003.done      check ended, pass or fail: how the unit ran it
   ├── block-003.exclude   the tests a run that stopped got through
   └── block/003/          the group or test asked for
       └── nvme-QEMU_NVMe_Ctrl_nvme0_1/  the device, or nodev
           └── block/
               └── 003     status, runtime, description, exit status, date

A test that failed leaves its output beside it, as ``003.out.bad``,
``003.full`` and ``003.dmesg``. A run starts with the files of what it
was asked for removed, once what an earlier run left is filed.
``machine/kernel`` names the build that ran, its release and the first
twelve digits of the sha256 of its ``.config``: the tasks that read the
results take none of another build of the tree for this one's.
``check``'s output goes to the files as it comes, on the host, and not
to the guest's journal: it is where blktests says why a test did not
run, and a :term:`record <Record>` reads it there.

:src:`config <tasks/blktests/files/config>`, which ``check`` sources,
names the machine's NVMe namespaces as the devices of the tests that
need one, which run once on each and overwrite it. The second has
metadata, which a few tests ask of their device. The group being run
chooses them, as the section on several guests says. It names them by
the links udev makes from the namespace id and the controller's serial,
because the kernel's names follow the order of its scan and a record
named for one could hold either namespace; the long names are the
records'. The guest reads it from your checkout, so a change to it
counts from the next run. `blktests' own page`_ lists what else it can
set.

.. literalinclude:: ../../tasks/blktests/files/config
   :language: bash
   :caption: tasks/blktests/files/config
   :start-at: dev_group=

What a machine lacks
====================

Which tests a machine cannot run shows only from a run of each, unless
blktests' ``check`` stops at what a test requires, with its
``--require-only``. That needs a blktests tree that has the option and
whose nvme tests take the kernel's name of a device from its sysfs
directory, as the config's links need. Install it, and
:src:`tasks/blktests/requirements` prints the tests of a group that the
machine cannot run, each with its reasons:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/blktests/requirements --directory ~/linux --machine guest \
       --group nvme
   nvme/047 (tr=loop) (test different queue types for fabric transports) [not run]
       nvme_trtype=loop is not supported in this test
   nvme/064 => nvme-QEMU_NVMe_Ctrl_nvme0_1 (exercise the nvme metadata usage with passthrough commands) [not run]
       /dev/disk/by-id/nvme-QEMU_NVMe_Ctrl_nvme0_1 does not have metadata

The workflow takes ``--requirements yes`` for the same after the
machine has booted, and ``--group "block loop nvme"`` lists several
groups. A test that could run is skipped with ``requirements met``,
which the task leaves out. Every group takes under a minute on a
machine of two vCPUs. Nothing is recorded: that skip would stand over
the verdict of a full run, and says nothing about the kernel.

The answer is the kernel's, the disk's and the config's, so one machine
gives it for every machine of the family that shares them. One whose
name names no transport checks the nvme group on all four.
The ``blktests-requirements`` workflow builds the kernel, makes the
disk from your blktests tree and that machine, and asks about each
group of ``groups`` on ``blktests-requirements``:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start blktests-requirements -- \
       directory=~/linux copy_in=~/blktests 'groups=["block","nvme"]'

The records
===========

A :term:`record <Record>` of a test lies under the build of the kernel
it ran on, so a series' tests are set against its base's as its build
is (:doc:`/records`). One task on the host files what the guest left,
with kresults' :cmd:`krecord` ``blktests``:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/blktests/record --directory ~/linux --machine guest \
       --shape HEX

:src:`record <tasks/blktests/record>` takes the machine's results in
the tree's ``build/logs``, where ``machine/kernel`` names the tree's
build, so the guest has to have run that build, and the machine has to
be running: the record names its QEMU. Each test gets a record, named
for the device it ran on:

.. code-block:: text

   ~/.local/state/krecords/linux/v7.3/blktests/block-layer/guest/x86_64/gcc/
   └── blktests/
       ├── nodev/loop/001.json
       └── nvme-QEMU_NVMe_Ctrl_nvme0_1/block/003.json

The record names the machine under test and the commit of blktests,
from ``machine/`` of the results, and the QEMU the machine runs. It
links the commit where a remote of your blktests tree with an
``https`` address has it. A test that did not run is a skip, with the
reason blktests printed. A group that did not run is one skip,
``nvme-QEMU_NVMe_Ctrl_nvme0_1/block.json``. A test that runs once for
each condition has a record for each, in the directory blktests names
for it: ``nvme-QEMU_NVMe_Ctrl_nvme0_1_tr_loop/nvme/035.json``. Run the
task again after another group: what is filed already is left as it
is. It prints ``filed=yes``, or ``filed=no`` and succeeds where there is
nothing to file yet: no results, or results of another build. A
failure to file is a failure of the task. The records also hold the
guest's console since the group first started, which QEMU writes to
``console.log`` in the machine's state directory: a test that was
running when the guest crashed or hung left no result of its own, and
is filed as failed, with the console from its start as its output and
the console's line that shows the crash.

A group that ran to the end, whose ``.done`` the results hold, is filed
as one more record, ``blktests/GROUP.json``, with ``HEX``, the machine's
shape from :src:`shape <tasks/qemu-system/shape>`. The unit writes into
``.done`` what the guest's service manager shows of it as it ends, and
the record has an entry for each of its two runs of ``check`` from
that: the line that ran, when it started and stopped, and ``check``'s
own exit status, 1 where a test failed. Nothing in it is worked out
from the tests but how many were filed.

Of a series' run, filed after its base's, it also prints the lines
:cmd:`krecord` prints for each test whose verdict differs from the
base's: ``introduced=TEST DEVICE`` for one that failed where the base's
run passed, or crashed the machine where it did not fail, and
``fixed=TEST DEVICE`` for one that passed where the base's failed.
``DEVICE`` is the directory of the test's record, as ``nodev_tr_tcp``.

Reusing a run
=============

A tree's group is the same run as an earlier one when the commit, the
``.config``, the blktests build, the QEMU and the machine's shape match,
and it ran to the end. :src:`baseline <tasks/blktests/baseline>` asks
:cmd:`krecord` before the machine runs, in the tree it would run on,
and prints ``found=yes`` with the ``record=``, ``run=``, ``started=``,
``status=`` and ``tests=`` of the latest such run, or ``found=no``:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/blktests/baseline --directory ~/linux-base \
       --machine blktests-nvme-base --shape HEX --copy-in ~/blktests \
       --qemu /usr/bin/qemu-system-x86_64
   found=no

``--copy-in`` is the blktests tree you install, whose commit the run
names, and ``--qemu`` is the QEMU program the machine will run,
which the records name too, and which
:src:`binary <tasks/qemu-system/binary>` prints for a machine that is
made (:doc:`qemu-system`). A tree with changes not committed never
matches. One reused run is one sample, so it cannot show a test as
unstable: run the group again where that matters.

A group that stopped
====================

A group's tests run one after the other, and the guest, the host or you
may stop it before the last. The guest of a machine named for blktests
restarts itself where the kernel panics, instead of staying up with no
test running: ``panic=-1`` is on its kernel command line, which
:src:`machine <tasks/qemu-system/machine>` takes from the family's
``cmdline`` file. Copy the words to a machine file of your own.

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/blktests/resume --directory ~/linux --machine blktests-nvme-tcp-series
   resume=yes

:src:`resume <tasks/blktests/resume>` reads what the group printed. A
group with a ``.stdout`` and no ``.done`` stopped: ``resume`` writes
``GROUP.exclude`` beside them, the tests whose lines are before the last
one, and the test that crashed the guest, and prints ``resume=yes``.
The group's next run skips them. File what the stopped
run left first, with ``record``, since the next run empties its
directory. The skipped tests keep the records they have, and the one
that stopped the guest is filed failed. A run that stops again adds its
tests to the file; a run that ends, pass or fail, writes ``.done``, and
the next one is a whole run again, so ``resume`` prints ``resume=no``
and removes the file. So does a run that stopped before the machine's
disk was last made, which may have run another blktests, or one of
another build of the tree.

A group the guest is still running is not stopped, and ``resume`` would
mislead there. :src:`is-active <tasks/blktests/is-active>` prints
``active=yes`` while the guest's ``blktests-start-GROUP.service`` is running,
and ``active=no`` otherwise; a oneshot unit is ``activating`` while its
tests run, so ``systemctl is-active`` alone says no. A guest that
answers nothing is ``active=unreachable``, once ssh gave up on it
(:ref:`guest-ssh`), and needs a reset.

A hang that no panic ends
-------------------------

A test that runs past its limit fails and the group goes on:
:src:`files/config <tasks/blktests/files/config>` sets
``TEST_TIMEOUT=600``, and ``TIMEOUT=60``, the most seconds a test runs
``fio``. The limit is blktests' (Documentation/running-tests.md, "Hard
Time Limits"), a systemd scope the guest's ``check`` opens through
``busctl``, which the guest's ``systemd`` has. Before it stops the test,
``check`` has the kernel log the stacks of its blocked tasks, and the
record of a run that timed out keeps its kernel log.

Where the processes of the test survive ``SIGKILL``, in uninterruptible
sleep, the device is wedged and every later test would hang on it.
``check`` then records the test as failed with the processes and their
kernel stacks, writes ``GROUP.wedged`` in the group's directory, stops
every run, and exits 3. The unit fails with 3 and writes no ``.done``.
``resume`` then prints ``reset=yes`` beside ``resume=yes``, and excludes
the wedged test and every test that ran: the guest needs a reset
(:doc:`qemu-system`) before the group goes on. ``reset=no`` otherwise.
A group started again with the mark still in place fails at once with 3.

To run a stopped group whole instead, remove its ``.stdout`` and
``.exclude`` under ``build/logs/blktests-start/MACHINE/`` of the tree. A
test that ran on several transports or devices, as ``nvme/012``, is
skipped whole once any of its runs started.

Several guests at once
======================

A group runs in one guest, and a host has room for more than one: each
group gets a guest of its own, on the series' kernel and on the base's,
and they run side by side. A machine is named for the suite, the group
and the kernel, with a name of the series after it where two are
tested at once:

.. code-block:: text

   blktests-block-series        blktests-block-base
   blktests-nvme-tcp-series     blktests-nvme-tcp-base
   blktests-nvme-rdma-series    blktests-nvme-rdma-base

The nvme group is the long one, and splits by transport: the config
sets ``NVMET_TRTYPES`` to the transport in the machine's name, so the
machines share one file, and a machine named for none runs all four.
:src:`group <tasks/blktests/group>` prints the group a name gives, as
``group=``, for a workflow to start.

The machines are a family, as qemu-system-generator reads one.
``blktests-.qemu.d`` of ``~/.config/qemu/systemd`` holds what every
machine named ``blktests-*`` has, from
:src:`tasks/qemu-system/files/families`: in ``blktests/blktests-.qemu.d``,
the devices of the groups that need more than two namespaces
(``20-devices.conf``), a
SCSI disk, a second NVMe controller of four namespaces, and a third of
two zoned ones; and
``10-machine.conf``, the lines every suite's machines share. A
machine's own file is written from ``template.qemu`` there, with its
vsock number and its kernel. The disks under test are sparse files the
machine makes empty at each start, so they take no room until a test
writes.

The two zoned namespaces have 256 zones of 4M. The zbd group runs on the
first and on ``/dev/mapper/blktests-zoned``, a device-mapper device over
the second that
:src:`blktests-zoned.service
<tasks/libguestfs/files/blktests/units/blktests-zoned.service>`
makes at boot, because zbd/007 asks for one. The scsi group runs on the
SCSI disk alone, and every other group on the namespaces of the first
controller, with the SCSI disk unless it is the nvme group. The unit
that runs a group names it to the config in ``BLKTESTS_TESTS``;
``check`` run by hand has none, and the config then chooses as for a
group other than zbd and scsi.

blktests runs a test on a device of its own, its ``fallback_device()``,
only when ``TEST_DEVS`` is empty, and decides that once for a run of
``check``. The config's ``fallback_tests`` names the tests that only
their own device serves: scsi/009, which needs a SCSI disk with atomic
writes, which QEMU's has not, and runs on a scsi_debug disk. So the unit
runs ``check`` twice on the same machine. The first run loads
:src:`fallback <tasks/blktests/files/fallback>` after the config, which
empties ``TEST_DEVS`` and runs those tests alone. The second loads the
config alone and runs the rest of the group on the devices above,
block/007 and zbd/001 to 006 among them, which have a device of their
own too. A unit for one test ends the first run at once, and runs a
listed test on its own device in the second. A test that fails in the
first run stops neither run, and its record still says it failed, as
does ``check``'s own error there. The unit ends well where the second
run ran, as ``start`` says above.

No machine downloads or installs anything. Three
:term:`workflows <Workflow>` that Dagu runs (:doc:`/engines/dagu`) do
the work, and none needs a file changed by hand. The first makes one
disk of a distribution's image, with the packages and the setup blktests
asks of a guest, which no machine starts, and builds and installs
blktests from your tree in your home:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start blktests-disk -- \
       distribution=debian-14 copy_in=~/blktests

It downloads the image to ``~/.local/state/machines`` where none is
there, and makes two disks beside it: ``blktests-debian-14-packages``
with ``overlay``, ``customize`` and ``install`` of :doc:`libguestfs`,
and ``blktests-debian-14``, an overlay of that one with ``blktests``.
Root takes the key ``ssh_inject`` names, ``~/.ssh/guests.pub``
without it, and the packages are those of ``profile``, ``blktests``
without it: ``blktests+fio`` for the fio family's machines.
Making the disk again
leaves the machines' disks without what they are made of.
The second makes a machine from its name, its tree and its
distribution, with a disk that is an overlay of that one:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start blktests-machine -- \
       machine=blktests-nvme-tcp-series directory=~/linux
   $ dagu --config engines/dagu/config.yaml start blktests-machine -- \
       machine=blktests-nvme-tcp-base directory=~/linux-base

It runs three tasks. :src:`family <tasks/qemu-system/family>` of
:doc:`qemu-system` makes the family's directory in
``~/.config/qemu/systemd`` equal to the repository's.
:src:`machine <tasks/qemu-system/machine>` writes the machine's file,
with a vsock number no other machine has and the root of its
distribution's image. ``overlay`` makes the disk, under the machine's name:
an overlay of the first. The
guest takes the machine's name as its host name from the machine's
file, and root's key is the first disk's.

The family's file runs as it is, and what a series asks of its
machines is added beside it. With ``qemu`` the workflow has a machine
run the QEMU a tree of yours built, through
:src:`qemu <tasks/qemu-system/qemu>` of :doc:`qemu-system`. With
``drop_in`` the machine takes the lines of a file, through
:src:`drop-in <tasks/qemu-system/drop-in>`: the options a series tests
on a namespace, which the file sets by the device's id, ``ns0`` or
``ns1``. :src:`tasks/qemu-system/files/drop-ins` has
those kept here:

.. literalinclude:: ../../tasks/qemu-system/files/drop-ins/20-nvme-mam.conf
   :language: ini
   :caption: 20-nvme-mam.conf
   :start-at: [QEMU]

``30-nvme-mam-multipath.conf`` adds such a namespace that the two
controllers of one subsystem share, so the guest has a multipath head
over two paths.
``20-nvme-mam-16k-2m.conf`` is the first with an atomic boundary of
16k, on a controller that takes 2 MiB in a command.

:src:`remove <tasks/qemu-system/remove>` takes a machine away again,
with its disk and what its guest left. A workflow takes away all that
these made: every machine of the family, the family's lines, and with
``distribution`` the disk the machines were overlays of. The images
and the records stay:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start family-remove -- \
       family=blktests distribution=debian-14

The third runs groups in a machine and files their records. It
starts the machine, waits for the guest to boot, runs each group or
test of ``group``, and records what each left, whether it passed or
not:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start blktests -- \
       machine=blktests-nvme-tcp-series directory=~/linux shape=HEX \
       'group=["nvme"]'

``shape`` is the shape :src:`shape <tasks/qemu-system/shape>` prints
of the files that made the machine, which its records name. It returns
when the group is done, with status 0 where it ran and was filed,
whatever its tests found. A group that a test cut short, the guest
down or hung, fails the run once what it left is filed, and the same
line again resumes it. The ``series`` workflow runs the two machines of
a series side by side (:doc:`/engines/dagu`).

The workflow's tasks run alone as well:
:src:`tasks/blktests/start` runs a group in a machine's guest from the
host, and :src:`is-active <tasks/qemu-system/is-active>`
of :doc:`qemu-system` says whether a guest has booted. Both reach the
guest as ``systemctl --host`` does.

Size the machines to the host: each takes the processors and memory the
family's file names, and more guests than the host has processors make
the tests that measure time fail. ``systemctl --user stop
machines.target`` stops them all.

The base
========

A series' tests are set against the same tests on its base, so the base
needs them too: a second guest that boots the base's kernel, built with
the same profiles. Make it as the first was made, with a state
directory, a disk set up for blktests and a vsock number of its own,
and name the base's tree in its machine's file. Give
it the QEMU and the devices of the first, so that the kernel is all
that differs. Then run the same groups and file them with the base's
tree:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/blktests/start --directory ~/linux-base --machine guest-base \
       --group loop
   $ tasks/blktests/record --directory ~/linux-base --machine guest-base \
       --shape HEX

For a series posted on a list, the ``series`` workflow does all of
this from its Message-ID, with ``machines`` (:doc:`/engines/dagu`).

The series' page then says of each test how it went on both:
``passes on both``, or what the series changed.

A test that differs
===================

One run of a test is one sample. A test that failed on the series and
passed on its base may fail on either the next time: run it again, on
both kernels, before the difference is believed. The machines are up,
so each run takes the test's own seconds, and its record joins the
earlier ones:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start blktests -- \
       machine=blktests-nvme-tcp-series directory=~/linux shape=HEX \
       'group=["nvme/033","nvme/034"]'
   $ dagu --config engines/dagu/config.yaml start blktests -- \
       machine=blktests-nvme-tcp-base directory=~/linux-base shape=HEX \
       'group=["nvme/033","nvme/034"]'

``group`` takes tests as it takes groups, in one list. A test
given twice runs twice, and each run is filed. One that fails does not
stop the next, and the status is 0 where every run was filed. The page shows
the last run of each side, and every run under it: a test that passes
and fails on the same kernel is unstable there, whatever the last run of
the two says.

:src:`turned <tasks/blktests/turned>` asks the records which tests
those are, for the group of a machine and the tree of a series:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/blktests/turned --directory ~/linux \
       --machine blktests-nvme-tcp-series
   test=nvme/033
   test=nvme/045
   tests=2

A test is listed where a run of it on the series' commit, under the
tree's ``.config``, failed and the base's passed, or passed and the
base's failed. One that turned on a transport the machine does not run
is left out. The ``series`` workflow runs each of them again on both
kernels, ten times unless ``confirm`` says otherwise.

.. _requirements-blktests:

Requirements
============

The host builds blktests' helpers: it needs :cmd:`make`, a C and a C++
compiler and liburing's headers. The guest's disk needs what the
:doc:`libguestfs` tasks list.

.. tab-set::
   :sync-group: distro

   .. tab-item:: Debian
      :sync: debian

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install make gcc g++ liburing-dev

   .. tab-item:: Fedora
      :sync: fedora

      .. code-block:: console
         :class: cmd-host

         $ sudo dnf install make gcc gcc-c++ liburing-devel

   .. tab-item:: Ubuntu
      :sync: ubuntu

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install make gcc g++ liburing-dev

.. _blktests: https://github.com/linux-blktests/blktests
.. _blktests' own page: https://github.com/linux-blktests/blktests/blob/master/Documentation/running-tests.md
