.. SPDX-License-Identifier: copyleft-next-0.3.1

===
fio
===

`fio`_ runs a job against a device and reports what it measured. It runs
in a guest that boots the kernel under test
(:doc:`/getting-started/guest`), with fio in its disk. The disk is the
one blktests runs from, with fio beside it, so a guest runs either:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/libguestfs/install --directory ~/.local/state/qemu-system/guest \
       --distribution debian-14 --profile fio
   $ tasks/libguestfs/fio --directory ~/.local/state/qemu-system/guest \
       --copy-in ~/fio

:src:`tasks/libguestfs/fio` builds fio from your tree in the disk, so
the guest runs the commit you have checked out. It configures with
``--prefix=/usr/lib/fio``: fio gets one directory under ``/usr/lib``,
where `UAPI.9`_ keeps what is a package's alone, with ``bin/fio`` in it,
as blktests has ``/usr/lib/blktests``. ``--disable-native`` keeps
configure from tuning the build to the processor of
:cmd:`virt-customize`'s appliance, which is not the guest's. The task
writes the commit as ``/usr/lib/fio/version`` and the address of it on
the first remote of the tree that has the commit and an ``https``
address as ``/usr/lib/fio/url``, for a record to name. The ``fio``
profile holds what fio builds with: a compiler, :cmd:`make`, libaio,
liburing and zlib (:doc:`libguestfs`).

The jobs
========

A job is a file of :src:`tasks/fio/files/jobs`, and every guest gets all
of them, in ``/usr/lib/fio/jobs``: a guest is not made for a job. Each
file says in its first lines what it shows.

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
   the check. It is `fio's example`_, sized for a namespace of 1 GiB.

The device is not in a job file. Each names ``filename=${DEVICE}``, which
fio expands from its environment, and the unit gives it ``DEVICE`` from
the machine's config below.

The config and the results
==========================

The guest reads its config from ``/var/lib/fio`` and keeps what fio
prints there. The directory is a share of the host, ``fio/`` of the
machine's state directory, under the tag ``fio``, and the results lie
under the build of the kernel the guest ran, named as blktests'
(:doc:`blktests`): its release, and the first twelve digits of the
sha256 of its ``.config``:

.. code-block:: text

   ~/.local/state/qemu-system/fio-atomic-series/fio/
   ├── config                  the device the jobs run on
   └── 7.3.0-c159a85d968d/     the kernel's release and .config
       ├── machine/            the guest's processors and memory, and fio's commit
       └── atomic-merge/       the job
           ├── fio.json        what fio printed
           ├── exit            fio's exit status
           ├── unit            the line the unit ran, as the guest shows it
           ├── stderr
           ├── device/         the device the job ran on
           └── cgroup/         what the kernel counted of the unit

:src:`tasks/fio/files/config` is in the form systemd's
``EnvironmentFile=`` reads. It names the first NVMe namespace of the
machine, which a job writes to and overwrites. Change it on the host,
with the guest running or not: the next start reads it. A diff of the
file to run on the second namespace, which has metadata:

.. code-block:: diff
   :caption: ~/.local/state/qemu-system/fio-atomic-series/fio/config

   --- a/config
   +++ b/config
   @@ -4,4 +4,4 @@
    # reads. fio@.service gives it to fio, whose job files name it
    # ${DEVICE}. tasks/fio/config puts this file in the machine's share.
    # A job writes to the device and overwrites what it holds.
   -DEVICE=/dev/disk/by-id/nvme-QEMU_NVMe_Ctrl_nvme0_1
   +DEVICE=/dev/disk/by-id/nvme-QEMU_NVMe_Ctrl_nvme0_2

:src:`tasks/fio/config` puts the file in the machine's share before the
machine starts, and leaves one that is there as it is:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/fio/config --machine fio-atomic-series

Nothing mounts the share as the guest boots. The unit below asks for
it, and on a machine without the share it fails before fio starts.

The guest's unit
================

:src:`tasks/libguestfs/fio` installs the unit
:src:`fio@.service <tasks/libguestfs/files/units/fio@.service>` with
fio. Its instance is the job, and a start runs it once:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ systemctl --host guest start fio@atomic-merge.service
   $ systemctl --host guest status fio@atomic-merge.service

``start`` returns when the job is done, and succeeds where fio ran, as
it did where a verify found a torn block: the error is the job's result,
in the record. A job file fio could not read, which leaves no JSON,
fails it. In the guest the lines
are the same without ``--host guest``. fio prints one JSON document,
``--output-format=json``, which goes to ``fio.json`` under the build, and
its warnings and errors to ``stderr`` there, on the host as they come
and not in the guest's journal, which drops lines of a unit that prints
fast.

A start is one sample. It empties the job's directory first, so each
start replaces the files of the one before: the host records a sample
after the run, and one is as good as the last. Two more units do what
the first cannot, since systemd opens a unit's output files before it
runs a command of that unit: ``fio-job@.service`` makes the job's
directory, and ``suite-machine@fio.service``, from the template
blktests uses as ``suite-machine@blktests.service``, makes the
directory of the build and keeps ``machine/`` in it. ``fio-job@.service``
also keeps what the device is, in ``device/``: its model, firmware,
transport and size and every attribute of its ``queue/`` from sysfs,
and for NVMe what :cmd:`nvme` ``id-ctrl`` and ``id-ns`` print. The mount of the
share is
:src:`var-lib-fio.mount <tasks/libguestfs/files/units/var-lib-fio.mount>`.

The tasks
=========

:src:`tasks/fio/start` starts the unit from the host, with
``systemctl --host``, and returns whether the job ran:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/fio/start --machine fio-atomic-series --job atomic-merge

There is no task that runs the job inside the guest, as
:src:`tasks/blktests/check` runs a group: the unit holds the one
command, and ``systemctl start`` in the guest is how a developer runs it
there.

The record
==========

:src:`tasks/fio/record` files the sample that the job left, as a
:term:`record <Record>` of the build the guest ran, with kresults'
:cmd:`krecord` ``sample``. The machine has to be running, since the
record names its QEMU. The machine's shape, which
:src:`tasks/qemu-system/shape` prints, keeps the samples of two
machines made of different files apart, as with and without a drop-in:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/qemu-system/shape --family fio --drop-in /dev/null
   shape=HEX
   $ tasks/fio/record --directory ~/linux --machine fio-atomic-series \
       --job atomic-merge --shape HEX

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
sysfs, which the guest's units read before and after the job: the
writes the device completed and the ones the block layer merged, so
``atomic-merge`` shows a change in merging as a change
in these two. A job file that starts several jobs sets
``group_reporting``, so fio gives them one entry and the task reads the
first.

The record's exit status is fio's own, which the guest's unit writes
beside the JSON. Its start is the job's own, and its length runs to the
time fio wrote the document. A pass means the job ran to the end, and says
nothing of the numbers: they are what a record sets against the same
job on another build.

Several samples
===============

One sample is one run of a job, and a number that varies needs several.
Three workflows that Dagu runs do the work, and none needs a file
changed by hand (:doc:`/engines/dagu`). The first
makes the disk of a distribution with fio from your tree in it beside
blktests, which no machine starts. The second makes the machine, from
its name and its family:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start blktests-disk -- \
       copy_in=~/blktests fio=~/fio
   $ dagu --config engines/dagu/config.yaml start blktests-machine -- \
       machine=fio-atomic-series family=fio directory=~/linux

The machines of the family are
:src:`fio-* <tasks/qemu-system/files/families/fio>`: the lines every
suite's machines share
(:doc:`/tasks/qemu-system`), and the share of fio's results. The third
starts the machine, waits for the guest to boot, and runs the job and
records it, once for each number of ``samples``, three without it:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fio -- \
       machine=fio-atomic-series directory=~/linux job=atomic-merge \
       shape=HEX 'samples=[1,2,3,4,5]'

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

A machine and the family's lines go as blktests' do:
:src:`remove <tasks/qemu-system/remove>` takes the machine away, and
:src:`remove-family <tasks/qemu-system/remove-family>` with
``--family fio`` the lines the family shares, once no machine of it is
left (:doc:`qemu-system`).

.. _requirements-fio:

Requirements
============

The host needs :cmd:`jq` for the record, and what the
:doc:`libguestfs` tasks list for the disk.

.. tab-set::
   :sync-group: distro

   .. tab-item:: Debian
      :sync: debian

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install jq

   .. tab-item:: Fedora
      :sync: fedora

      .. code-block:: console
         :class: cmd-host

         $ sudo dnf install jq

   .. tab-item:: Ubuntu
      :sync: ubuntu

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install jq

.. _fio: https://github.com/axboe/fio
.. _UAPI.9: https://uapi-group.org/specifications/specs/linux_file_system_hierarchy/
.. _fio's example: https://github.com/axboe/fio/blob/master/examples/atomic-verify.fio
