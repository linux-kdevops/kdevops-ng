.. SPDX-License-Identifier: copyleft-next-0.3.1

===
fio
===

`fio`_ runs a job against a device and reports what it measured. It
runs on the kernel under test: in a guest that boots it
(:doc:`/getting-started/guest`), or on a host booted into it, with a
device of its own. The same fio, the same tasks and the same files
serve both, and nothing of fio needs root.

fio lies in ``~/.local/lib/fio``, where `UAPI.9`_ puts a user's files,
built from your tree where it runs. On your host the two tasks below
build it and install it for you alone, with a link in ``~/.local/bin``.
A guest's disk has its own build, made with the guest's compiler and
libraries by :src:`tasks/libguestfs/fio`, which the guest mounts over
your home's ``~/.local/lib`` (:doc:`libguestfs`). So the path is one,
and each machine runs the build made for it:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/fio/build --directory ~/fio
   $ tasks/fio/install --directory ~/fio

Both builds take the options of :src:`tasks/fio/files/configure`, so
they differ by their libraries alone: ``--disable-native`` keeps a
build from being tuned to the processor it is made on, and the rest
leave out every optional engine whose library happens to be there.
:src:`tasks/fio/install` writes the commit as
``~/.local/lib/fio/version`` and its address on the first remote of the
tree that has the commit and an ``https`` address as ``url`` beside it,
and the disk's task does the same in the disk. A record names the
commit of the build that ran. :src:`tasks/fio/uninstall` removes the
host's.

The jobs
========

A job is a file of :src:`tasks/fio/files/jobs`, which fio reads from
your checkout, at the same path in a guest: a machine is not made for a
job. Each file says in its first lines what it shows.

``atomic-merge``
   Four sequential atomic writes of 16k, submitted in one batch with
   ``io_uring``, which the block layer can merge into fewer requests
   for the device.

``atomic-write``
   Two minutes of sequential atomic writes of 16k, 32 submitted in
   one batch, after ten seconds that are not counted: the job to set
   a series against its base with, where ``atomic-merge`` only shows
   that writes merge.

``atomic-write-2m``
   ``atomic-write`` with 128 writes in a batch, 2 MiB, for a device
   that takes a command of that size.

``atomic-verify``
   Ten jobs write random 4k blocks of one range with atomic writes and
   check each block's crc64 as they read it back: a torn write fails
   the check. It is `fio's example`_, sized for a namespace of 1 GiB,
   with fio's check of each block's seed off, since the jobs overwrite
   each other's blocks.

``precondition``
   One pass of random writes over the whole device with fio's
   SPRandom, which leaves it as hours of random writes would: the state
   a drive's numbers are taken in (`A drive's starting state`_).

The device is not in a job file. Each names ``filename=${DEVICE}``, which
fio expands from its environment, so the device is chosen when the job
runs. A job writes to it and overwrites what it holds.

Running a job
=============

:src:`tasks/fio/start` runs a job once on the kernel a Linux tree built,
in the machine that boots it or, with ``--machine .host``, on this host
booted into it:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/fio/start --directory ~/linux --machine fio-atomic-series \
       --job atomic-merge --device /dev/disk/by-id/nvme-QEMU_NVMe_Ctrl_nvme0_1
   $ tasks/fio/start --directory ~/linux --machine .host \
       --job atomic-write --device /dev/disk/by-id/nvme-eui.0123456789abcdef

The device is a link of ``/dev/disk/by-id``, which names the same
namespace whatever number the kernel gives it at boot. The first is the
first namespace of QEMU's NVMe controller, the device of the fio
family's machines. fio gets the kernel's name for it, as
``/dev/nvme0n1``: the link of a real drive holds its serial number or
its EUI, which then stays out of what fio prints and of the record.

The task runs fio as one unit that systemd starts and removes: a guest's
system manager runs it as root, reached as :cmd:`systemctl` reaches it
with ``--host``, and on this host your own service manager runs it as
you. It returns when the job is done, and succeeds where fio ran, as it
did where a verify found a torn block: the error is the job's result, in
the record. A job file fio could not read, which leaves no JSON, fails
it. So does what the unit checks before fio starts:

- that the kernel running is the tree's, so a host that did not boot
  the kernel under test runs nothing;
- that fio runs there, which in a guest of another distribution than
  your host's it does not;
- that an atomic job's block fits the largest atomic write the device
  takes, ``atomic_write_unit_max_bytes`` of its ``queue/``, where fio
  would only fail with ``EINVAL``.

Each says why in ``stderr``.

A start is one sample, and its files go to ``build/logs/fio-start/JOB/``
of the tree, in place of the start before, beside the logs of every
other task (:doc:`/tasks/index`):

.. code-block:: text

   ~/linux/build/logs/fio-start/atomic-merge/
   ├── stdout       what fio printed, its JSON document
   ├── stderr       its warnings and errors
   ├── exit         fio's exit status
   ├── unit         the line the service manager ran
   ├── environment  DEVICE and IU as the job reads them
   ├── before.log   what before did, and after.log what after did
   ├── machine/     the processors and memory of the machine
   ├── device/      the device the job ran on
   ├── stat.before  the device's counters before the job
   ├── stat.after   and after it
   └── cgroup/      what the kernel counted of the unit

Before fio starts, :src:`tasks/fio/files/before` keeps what the device
is in ``device/``: its model, firmware, transport and size and every
attribute of its ``queue/`` from sysfs, and for NVMe what :cmd:`nvme`
``id-ctrl`` and ``id-ns`` print. It writes ``environment``: ``DEVICE``,
and ``IU``, the device's indirection unit, its optimal I/O size or else
its physical block size, which ``precondition`` writes in. After fio
ends, :src:`tasks/fio/files/after` keeps the rest. Both run in the unit, read
from your checkout. fio's output goes to the files as it comes, so a
run is followed with :cmd:`tail` on either side.

The record
==========

:src:`tasks/fio/record` files the sample that the job left, as a
:term:`record <Record>` of the build that ran it, with kresults'
:cmd:`krecord` ``sample``. A machine has to be running, since the
record names its QEMU. The machine's shape, which
:src:`tasks/qemu-system/shape` prints, keeps the samples of two
machines made of different files apart, as with and without a drop-in.
A sample of this host names neither, and takes ``--machine .host
--shape ''``:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/qemu-system/shape --family fio --drop-in /dev/null
   shape=HEX
   $ tasks/fio/record --directory ~/linux --machine fio-atomic-series \
       --job atomic-merge --shape HEX
   $ tasks/fio/record --directory ~/linux --machine .host \
       --job atomic-write --shape ''

The record is named for the device's model,
``fio/qemu-nvme-ctrl/atomic-merge.json`` for QEMU's NVMe controller,
and each sample holds the device as
:src:`tasks/fio/files/device.jq` writes it from ``device/``: the model,
firmware, transport and size, the ``queue`` attributes as the kernel
under test shows them, and the Identify fields that sysfs does not
show, such as ``nsfeat``, whose bit 6 is the Multiple Atomicity Mode.
No serial number, NQN or GUID is among them.

A job that fails is filed too, as failed, with fio's exit status, what
fio wrote to its standard error and no metric. fio prints such a job's
error before its document, so the task keeps the document alone, as
``fio.json`` in ``build/logs/fio-record/`` of the tree.

The task reads that ``fio.json`` with :cmd:`jq`, and writes a ``metrics``
file beside it: a line for each of these,
tab-separated, with the unit and which way is better:

.. code-block:: text

   iops            34133.333333    1/s     higher
   bw              559240533       B/s     higher
   clat_mean       27320.806641    ns      lower
   clat_p99        38144           ns      lower
   write_ios       257             count   lower
   write_merges    0               count   higher

``iops``, ``bw`` and the two latencies are fio's, of the job's write
direction: the completion latency's mean and its 99th percentile.
The last field of a line is the way the number improves, ``higher``
or ``lower``: it says how to read a difference between two builds, and
nothing of the one sample.
``write_ios`` and ``write_merges`` are of the device's ``stat`` in
sysfs, which the unit reads before and after the job: the
writes the device completed and the ones the block layer merged, so
``atomic-merge`` shows a change in merging as a change
in these two. A job file that starts several jobs sets
``group_reporting``, so fio gives them one entry and the task reads the
first.

The record's exit status is fio's own, which the unit writes beside the
JSON. Its start is the job's own, and its length runs to the
time fio wrote the document. A pass means the job ran to the end, and says
nothing of the numbers: they are what a record sets against the same
job on another build.

Several samples
===============

One sample is one run of a job, and a number that varies needs several.
Four workflows that Dagu runs do the work, and none needs a file
changed by hand (:doc:`/engines/dagu`). The first builds and installs
fio from your tree on your host, for a run there. The second makes the
disk of a distribution for the blktests and fio families, which no
machine starts, with fio from the same tree built in it, and the third
the machine, from its name and its family:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fio-install -- \
       directory=~/fio
   $ dagu --config engines/dagu/config.yaml start blktests-disk -- \
       copy_in=~/blktests fio=~/fio
   $ dagu --config engines/dagu/config.yaml start blktests-machine -- \
       machine=fio-atomic-series family=fio directory=~/linux

The machines of the family are
:src:`fio-* <tasks/qemu-system/files/families/fio>`: the lines every
suite's machines share (:doc:`/tasks/qemu-system`), on four processors
of the host. The fourth starts the machine, waits for the guest to boot,
and runs the job and records it, once for each number of ``samples``,
three without it. ``device`` is the first namespace of QEMU's NVMe
controller without it:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fio -- \
       machine=fio-atomic-series directory=~/linux job=atomic-merge \
       shape=HEX 'samples=[1,2,3,4,5]'

On a host booted into the kernel under test, ``machine=.host`` runs the
same loop there, with no machine to start and no shape:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fio -- \
       machine=.host directory=~/linux job=atomic-write \
       device=/dev/disk/by-id/nvme-eui.0123456789abcdef \
       'samples=[1,2,3,4,5,6,7,8,9,10]'

It returns after the last sample, with status 0 where every run of the
job ran, whatever it found, and records each run.

.. _fio-series:

A series against its base
=========================

Whether a series changes a number is a question for two kernels on the
same machine: the series' and its base's. Make a machine for each, of
one name, from the two trees a ``prep`` or a ``series`` run built, with
the same QEMU and the same drop-in, so that only the kernel differs:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start blktests-machine -- \
       machine=fio-mam-base family=fio directory=~/base \
       qemu=~/qemu drop_in=tasks/qemu-system/files/drop-ins/20-nvme-mam.conf
   $ dagu --config engines/dagu/config.yaml start blktests-machine -- \
       machine=fio-mam-series family=fio directory=~/series \
       qemu=~/qemu drop_in=tasks/qemu-system/files/drop-ins/20-nvme-mam.conf
   $ tasks/qemu-system/shape --family fio \
       --drop-in tasks/qemu-system/files/drop-ins/20-nvme-mam.conf
   shape=HEX

``fio-series`` starts both, runs the job on the base, then on the
series, and so on in turn, ten times each without ``samples``, files
every run and stops both:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fio-series -- \
       machine=fio-mam series=~/series base=~/base job=atomic-write \
       shape=HEX

The series' page of the site then has a table for the job: each metric
with the base's samples, the series', and the change between them.

What makes the numbers comparable
---------------------------------

Two runs of one kernel never measure the same number, so a difference
means something only beside how much the runs of each side differ among
themselves. Four things keep that small, or keep it from passing for a
change:

- The runs take turns. A host warms up, another program wakes, a cache
  fills: where all the base's runs come first, whatever changed in those
  minutes counts for the series. In turn, it falls on both.
- QEMU stays on four processors of the host, by the family's
  :src:`tasks/qemu-system/files/families/fio/fio-.qemu.d/20-cpus.conf`,
  so the scheduler does not move a guest's processors in
  the middle of a sample. Change the numbers there for a host laid out
  otherwise, and run nothing else heavy while samples are taken.
- Ten samples a side. With five the site can tell a clear change from
  none, and with fewer it gives no verdict.
- The record keeps what the samples depend on. Samples are set against
  each other only where the machine is the same: its shape, its
  processors and memory, and the device's model, firmware, size and
  Identify fields. The device's ``queue`` attributes are shown and not
  compared, since they are the kernel's own view of the device and a
  series may change them.

A number from QEMU says how the kernel's path behaves, and little of a
device: the namespace is a file, written with ``cache=unsafe``. The
counts are the part to trust there. ``write_ios`` and ``write_merges``
come out the same in every run, and show what the series does to the
commands a device receives. Throughput and latency are for a run on
the hardware the series is for.

A device passed through
-----------------------

On the hardware the series is for, both machines take the host's NVMe
controller through VFIO, once root has bound it to ``vfio-pci``
(:ref:`requirements-fio-device`). The host keeps its own kernel, and
the guests boot the two under test. ``passthrough`` names the
controller by its PCI address, in place of the MAM drop-in: the device
reports its own atomic limits.
:src:`tasks/qemu-system/passthrough` checks first what root set up,
and says which part is missing. The emulated controller stays beside
it, so the job names the real namespace by its link. The shape takes
the drop-in the task writes:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start blktests-machine -- \
       machine=fio-mam-base family=fio directory=~/base \
       passthrough=0000:41:00.0
   $ dagu --config engines/dagu/config.yaml start blktests-machine -- \
       machine=fio-mam-series family=fio directory=~/series \
       passthrough=0000:41:00.0
   $ tasks/qemu-system/shape --family fio \
       --drop-in tasks/qemu-system/files/passthrough.conf
   shape=HEX

A controller goes to one running machine at a time, so ``alone=true``
starts each machine for its sample and stops it after, which costs a
boot a sample, about 9 s, and the runs still take turns:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fio-series -- \
       machine=fio-mam series=~/series base=~/base job=atomic-write \
       shape=HEX device=/dev/disk/by-id/nvme-eui.0123456789abcdef \
       alone=true precondition=true

A drive's starting state
------------------------

A drive's throughput depends on what was written to it before: a new or
discarded drive writes into free blocks, and one written over many
times collects garbage as it writes. ``precondition=true`` brings the
drive to the second state once, before the first sample, with the
``precondition`` job: fio's SPRandom writes the drive's physical
capacity once, at offsets that leave its regions as random writes do at
steady state, in the time of one pass where filling the drive twice and
writing at random until fio's steady state check holds takes hours. The
samples then take turns on that drive, so what each changes falls on
both kernels alike.

The job takes the share of flash the vendor keeps spare as ``spr_op``,
0.15 where the vendor gives none, and a drive of several terabytes more
regions. A drive whose datasheet says otherwise gets a job of its own,
from a copy of :src:`tasks/fio/files/jobs/precondition.fio`. The job
writes for about as long as the drive takes to write its capacity once,
and a run of it that ends in an error stops the workflow.

The kernel on the host
----------------------

On the host itself the kernel under test is installed, and each kernel
needs a reboot, which is root's. Samples taken all of one kernel first
count what drifts between the two for one side, so the boots take
turns: a few samples on the base, a reboot, a few on the series, and so
on.

A guest's kernel does not boot a host, which needs the drivers of its
own hardware. ``kernel-host`` builds a tree with ``make
localmodconfig``: the configuration of the kernel the host runs,
reduced to the modules it has loaded. It writes ``build/`` of the tree,
where the machines' kernel was, so it comes after the runs in the
machines. Root installs the build, as :src:`tasks/kernel/install` does,
and boots it (:ref:`requirements-fio-device`):

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start kernel-host -- \
       directory=~/base

Build both trees so, and have root install both. On each boot,
``fio-host`` finds which of the two kernels the host runs, with
:src:`tasks/kernel/booted`, takes that tree's samples with ``fio`` and
``machine=.host``, files them as the host's, with no shape, and prints
the one to boot next:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fio-host -- \
       base=~/base series=~/series job=atomic-write \
       device=/dev/disk/by-id/nvme-eui.0123456789abcdef \
       precondition=true 'samples=[1,2]'
   booted=base
   next=series

Root then boots the one ``next`` names, and the same line runs again,
until each side has its samples: five boots a side of two samples each
give the ten. ``precondition=true`` brings the drive to the same state
on each boot, which costs a pass over it each time. A host that runs
neither tree's kernel fails the run before a sample.

On the machine with the device
------------------------------

The whole run on the host that has the drive, in order, each step on
this page or the one it links:

#. Clone kdevops-ng, `kresults`_, your Linux tree and fio, install
   the requirements of each (:doc:`/getting-started/requirements`),
   and name your lab (:doc:`/records`).
#. Root's setup, once: the drive bound to ``vfio-pci`` for the
   machines, and the udev rule for bare metal
   (:ref:`requirements-fio-device`).
#. Read the drive's atomic limits, ``atomic_write_unit_max_bytes`` and
   ``atomic_write_boundary_bytes`` of its ``queue/`` in sysfs, and its
   ``nawun``, ``nabsn`` and ``mdts``, and check the jobs' 16k fits
   them. The task refuses a job that does not.
#. ``fio-install`` with your fio tree, for bare metal, and
   ``blktests-disk`` with ``fio`` naming the same tree, for the machines.
#. ``prep`` on the series' branch: it builds the series and its base
   in worktrees of their own (:doc:`/engines/dagu`).
#. The two machines with ``passthrough``, their shape, and
   ``fio-series`` with ``alone=true precondition=true``
   (`A device passed through`_).
#. Check the first record holds no serial number before any is
   committed: ``records_commit`` is off by default.
#. Bare metal: ``kernel-host`` for both trees, root installs both, and
   ``fio-host`` on each boot, root booting the kernel it names next
   (`The kernel on the host`_).
#. The site's page of the series sets the two kernels against each
   other (:doc:`/records`).

A machine and the family's lines go as blktests' do:
:src:`remove <tasks/qemu-system/remove>` takes the machine away, and
:src:`remove-family <tasks/qemu-system/remove-family>` with
``--family fio`` the lines the family shares, once no machine of it is
left (:doc:`qemu-system`).

udev and the device
-------------------

udev watches a disk it knows, and probes it each time a program that
opened it for writing closes it: it reads its partition table and its
signatures. fio opens the device and closes it once in its setup, so
with the watch on, udev's reads come at the start of every job: 113
reads in a guest around a job of four writes, and fio's writes 100 ms
later, through io_uring's workers. Stopping ``systemd-udevd`` and its
two sockets ends them too, for every device of the machine.

The unit stops the watch for the device under test alone. In a guest
it gives the device ``nowatch`` in a rule of ``/run/udev/rules.d``,
which takes one last probe before the job, and the guest's other
devices keep theirs. On bare metal root's udev rule gives it, and the
unit stops with the reason where udev still watches the device.
``/run/udev/watch`` lists what udev watches.

.. _requirements-fio:

Requirements
============

The host needs :cmd:`jq` for the record, :cmd:`make`, a compiler and
the headers of libaio and zlib to build fio, and :cmd:`nvme` to read a
device of its own. Debian and Ubuntu install :cmd:`nvme` in
``/usr/sbin``, which has to be on your ``PATH``. The disk needs what the
:doc:`libguestfs` tasks list.

.. tab-set::
   :sync-group: distro

   .. tab-item:: Debian
      :sync: debian

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install jq make gcc libaio-dev zlib1g-dev nvme-cli

   .. tab-item:: Fedora
      :sync: fedora

      .. code-block:: console
         :class: cmd-host

         $ sudo dnf install jq make gcc libaio-devel zlib-ng-compat-devel nvme-cli

   .. tab-item:: Ubuntu
      :sync: ubuntu

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install jq make gcc libaio-dev zlib1g-dev nvme-cli

.. _requirements-fio-device:

A device of your own
--------------------

A job on a real NVMe device needs root once, for the device alone, and
never again for a run. Nothing in kdevops-ng runs these lines: each is
yours to type. The device must not hold anything you keep, since a job
overwrites it, and must not be the disk the host boots from.

Find its PCI address, and the namespace's ``wwid``, which names it
whatever number the kernel gives it at boot:

.. code-block:: console
   :class: cmd-host

   $ basename "$(readlink --canonicalize /sys/class/block/nvme1n1/device/device)"
   0000:41:00.0
   $ cat /sys/class/block/nvme1n1/wwid
   eui.0123456789abcdef

In a guest
~~~~~~~~~~

The guest takes the whole controller through VFIO, and the host's own
kernel never drives it. The IOMMU has to be on: AMD's is on by default,
and Intel's where the kernel's command line has ``intel_iommu=on`` or
the distribution builds it on. The controller has to be alone in its
IOMMU group, as the second line shows where the group lists one
address:

.. code-block:: console
   :class: cmd-host

   $ ls /sys/bus/pci/devices/0000:41:00.0/iommu_group/devices
   0000:41:00.0

Root binds the controller to ``vfio-pci``, which `driverctl`_ keeps
across boots, and installs that tool first:

.. code-block:: console
   :class: cmd-host

   $ sudo apt install driverctl
   $ sudo driverctl set-override 0000:41:00.0 vfio-pci

On Fedora the install is ``sudo dnf install driverctl``.

The rest, giving the VFIO nodes to the ``kvm`` group and raising the
locked memory a user's machine may pin, is the generator's, on its page
`PCI passthrough`_.

On bare metal
~~~~~~~~~~~~~

fio runs as you, and opens the namespace for direct I/O. A udev rule
gives you that one namespace, by its ``wwid``, and stops udev watching
it (`udev and the device`_). Put your user name in place of ``YOU``:

.. code-block:: text
   :caption: /etc/udev/rules.d/70-kdevops-ng-fio.rules

   SUBSYSTEM=="block", ENV{DEVTYPE}=="disk", ATTR{wwid}=="eui.0123456789abcdef", OWNER="YOU", MODE="0600", OPTIONS+="nowatch"

.. code-block:: console
   :class: cmd-host

   $ sudo udevadm control --reload-rules
   $ sudo udevadm trigger --subsystem-match=block --action=change

The same open lets :cmd:`nvme` ``id-ctrl`` and ``id-ns`` read the
device for the record: Linux 6.2 and later take those two Identify
commands from whoever may open the namespace, without
``CAP_SYS_ADMIN``.

The kernel under test is root's to install too, once for each kernel:
root runs :src:`tasks/kernel/install` on the host and reboots into it.
The newest kernel installed is the one the bootloader starts; to boot
the other of the two, root names it for the next boot, as
``grub-reboot`` does.

.. _driverctl: https://gitlab.com/driverctl/driverctl
.. _PCI passthrough: https://github.com/linux-kdevops/qemu-system-generator/blob/main/docs/getting-started/requirements.rst#pci-passthrough
.. _fio: https://github.com/axboe/fio
.. _kresults: https://github.com/linux-kdevops/kresults
.. _UAPI.9: https://uapi-group.org/specifications/specs/linux_file_system_hierarchy/
.. _fio's example: https://github.com/axboe/fio/blob/master/examples/atomic-verify.fio
