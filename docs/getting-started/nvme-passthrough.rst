.. SPDX-License-Identifier: copyleft-next-0.3.1

========================
NVMe device through VFIO
========================

This page runs a series against its base on a real NVMe drive, with fio,
in two guests that take the drive's controller in turn through VFIO. The
guests are NixOS systems from the Nix store (:doc:`/tasks/knix`), one
booting the series' kernel and one the base's. Each step is a workflow
of :doc:`/engines/dagu`, whose page names the tasks it runs.

``prep-fio`` runs the whole of it: it builds the series of a b4 prep
branch and its base, makes the two machines, and runs ``fio-jobs`` on
them. Three workflows of their own each leave the drive in a state, and
the samples take the drive in the state they find it:

- ``nvme-format`` formats the namespace with one of its LBA formats.
- ``fio-precondition`` brings the drive to its random write steady
  state.
- ``fio-jobs`` runs the fio jobs on both kernels in turn, and writes
  each run to the records as a sample.

A record does not say whether the drive was preconditioned: the samples
of one kernel, job and device are taken together whatever state the
drive was in.

Requirements
============

- Root's setup of the host, once: the controller bound to ``vfio-pci``
  and the rest of :ref:`requirements-passthrough`.
- The host's governor at ``performance``, which root sets after each
  boot (:ref:`requirements-frequency`).
- The namespace's ``wwid``, read before the binding
  (:ref:`requirements-fio-device`). The guests name the namespace
  ``/dev/disk/by-id/nvme-`` and the ``wwid``.
- The flake's shell, opened with :src:`tasks/nix/develop`.
- The guests' ssh key and file (:ref:`guest-ssh`). The shell's
  :cmd:`ssh` refuses a file that the group can write, which the
  distribution's :cmd:`ssh` may accept.
- A Linux tree with the series on a b4 prep branch, checked out and
  committed (:doc:`/tasks/b4`).
- A node in Dagu's inventory for each of the two machines,
  ``NAME-series`` and ``NAME-base``. The jobs and the format run on
  these nodes (:ref:`engines-dagu-nodes`).

Run
===

``prep-fio`` takes the tree, a name for the machines, the controller's
PCI address and the namespace. It builds the series and its base in
worktrees under ``~/.local/state/b4``, in a directory named for the
branch's change-id, ``ID`` in the commands below. It makes the machines
``fio-knix-mam-series`` and ``fio-knix-mam-base``, which boot the two
kernels and take the controller, and runs ``fio-jobs`` on them with the
drive as it finds it. ``records_commit=true`` commits the records:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start prep-fio -- \
       directory=~/linux machine=fio-knix-mam passthrough=0000:41:00.0 \
       device=/dev/disk/by-id/nvme-eui.0123456789abcdef \
       records_commit=true

For each sample, ``fio-jobs`` starts the base's machine, runs the job,
writes the record of the run and stops the machine, then does the same
on the series' machine. The two kernels take turns at every sample, so
that what drifts on the drive over the hours of a run lands on both
kernels alike.

The runs after the first need no build. They run ``fio-jobs`` on the two
trees ``prep-fio`` built, and give it the machines' shape, which
:src:`tasks/qemu-system/shape` prints:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/qemu-system/shape --family fio --method knix \
       --drop-in tasks/qemu-system/files/passthrough.conf
   shape=HEX

Device format
=============

Read the format in use and the limits the kernel takes from it, in
either machine, once ``prep-fio`` has made them. The atomic write
limits count logical blocks, so they change with the format:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/qemu-system/start --machine fio-knix-mam-series
   $ ssh fio-knix-mam-series 'nvme id-ns --human-readable /dev/nvme1n1 | grep "LBA Format"'
   $ ssh fio-knix-mam-series 'grep . /sys/block/nvme1n1/queue/{logical_block_size,atomic_write_*,max_hw_sectors_kb}'
   $ ssh fio-knix-mam-series 'ls /sys/block/nvme1n1/multipath'
   $ tasks/qemu-system/stop --machine fio-knix-mam-series

The jobs write 16 KiB atomically, so ``atomic_write_unit_max_bytes``
must be 16384 or more. ``max_hw_sectors_kb`` is the largest command:
``atomic-write-max`` batches as many writes as a command takes. A
namespace with a ``multipath`` directory is a multipath head,
and fio's counters are read from its path (:doc:`/tasks/fio`).

``nvme-format`` formats the namespace in one machine, erasing it, and
stops the machine:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start nvme-format -- \
       machine=fio-knix-mam-series \
       device=/dev/disk/by-id/nvme-eui.0123456789abcdef lbaf=2

Read the format and the limits again after it.

Preconditioning
===============

``fio-precondition`` writes the drive once with fio's SPRandom, in one
machine, and stops it (:ref:`fio-preconditioning`). Either kernel serves,
since both take the drive as the run leaves it:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fio-precondition -- \
       machine=fio-knix-mam-base directory=~/.local/state/b4/ID/base \
       device=/dev/disk/by-id/nvme-eui.0123456789abcdef

Samples
=======

``fio-jobs`` runs the jobs again on the drive as the workflows before it
left it:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fio-jobs -- \
       machine=fio-knix-mam series=~/.local/state/b4/ID/series \
       base=~/.local/state/b4/ID/base shape=HEX \
       device=/dev/disk/by-id/nvme-eui.0123456789abcdef \
       records_commit=true

``jobs`` defaults to ``atomic-merge``, ``atomic-write``,
``atomic-write-libaio``, ``atomic-write-pvsync2``,
``atomic-write-max``, ``atomic-verify`` and ``atomic-verify-merge``, and
``samples`` to ten a kernel. ``'jobs=["atomic-write"]'`` runs one job,
and ``'samples=[1]'`` one sample of each.

One run answers what the default jobs leave open: what merging is
worth beside a drive of the single atomicity mode, and what merging
atomic writes costs beside merging plain ones. Its three jobs submit the
same batches. ``atomic-write-max-nomerge`` merges none, as on such a
drive, ``atomic-write-max`` merges on the series, and ``write-max``
merges on both kernels:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start prep-fio -- \
       directory=~/linux machine=fio-knix-mam passthrough=0000:41:00.0 \
       device=/dev/disk/by-id/nvme-eui.0123456789abcdef \
       'jobs=["atomic-write-max-nomerge","atomic-write-max","write-max"]' \
       records_commit=true

``prep-fio`` takes ``jobs`` and ``samples`` as ``fio-jobs`` does, and
needs neither the two trees nor the shape.

After a job's samples, each machine runs the job once more under
:cmd:`perf` ``record``. The profile of each kernel is ``report`` in
``build/logs/fio-perf/JOB/`` of its tree (:doc:`/tasks/fio`), and
``perf=false`` leaves it out.

A format changes what the drive reports of itself, so the records keep
the samples of each format apart. For a second format, run
``nvme-format``, ``fio-precondition`` and ``fio-jobs`` again in that
order.

The site of kresults shows each job's samples of the base and of the
series side by side, on the series' page (:doc:`/records`).

Drive limits
============

The machines of ``prep-fio`` have two processors, so the guests open two
of the drive's hardware queues, and no job of theirs loads the drive.
``fio-limits`` makes two machines of another name with the processors
of the drive's NUMA node, and so with a queue for each that crosses to
no other node.
It runs two sets of jobs on them, from one fio job to each queue:

- ``write-depth`` and ``atomic-write-depth`` keep 1, 2, 4, 8 and 16
  commands of the drive's largest size in flight from each job. The most
  the drive writes in bytes is where their throughput stops rising.
  ``atomic-write-nomerge-depth`` submits the same writes and merges
  none: what a drive of the single atomicity mode reaches.
- ``randwrite-depth`` writes the drive's indirection unit at random, at
  a depth of 1, 4, 16 and 64. The most the drive writes in a second is
  where their count stops rising.

It takes the tree as ``prep-fio`` does, and builds nothing that
``prep-fio`` built already:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fio-limits -- \
       directory=~/linux machine=fio-knix-limits passthrough=0000:41:00.0 \
       device=/dev/disk/by-id/nvme-eui.0123456789abcdef \
       records_commit=true

Six samples a kernel of the nineteen jobs, and their profiles, take
about 11.5 hours.
``'jobs=["randwrite-depth-1","randwrite-depth-4"]'`` runs some of them.
Where the series' ``atomic-write-depth`` jobs follow the ``write-depth``
jobs, merged atomic writes reach what the drive writes. Run nothing else
on the host meanwhile: the guest's processors are all of that node's.

Run times
=========

A sample of a two-minute job takes about 2.5 minutes: the machine's
boot, fio's 10 s of ramp and 120 s of run, the record, and the machine's
stop. Ten samples a kernel make 20 samples, about 50 minutes a job.
``atomic-merge``, ``atomic-verify`` and ``atomic-verify-merge`` run for
seconds, so the 20 samples of each take about 10 minutes, mostly boots.
The seven jobs ``fio-jobs`` runs by default take about 4 hours. These
are the times of a run on a 15.36 TB drive through VFIO, and the two
profiles of a job add two samples' time to them.

``fio-precondition`` writes the drive's capacity once. The pass takes
at least the capacity divided by the drive's rate of sequential writes,
56 minutes for 15.36 TB at 4.6 GB/s; random writes are slower.
