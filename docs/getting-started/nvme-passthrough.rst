.. SPDX-License-Identifier: copyleft-next-0.3.1

========================
NVMe device through VFIO
========================

This page runs a series against its base on a real NVMe drive, with fio,
in two guests that take the drive's controller in turn through VFIO. The
guests are NixOS systems from the Nix store (:doc:`/tasks/knix`), one
booting the series' kernel and one the base's. Each step is a workflow
of :doc:`/engines/dagu`, whose page names the tasks it runs.

Three workflows each leave the drive in a state, and the samples take
the drive in the state they find it:

- ``nvme-format`` formats the namespace with one of its LBA formats.
- ``fio-precondition`` brings the drive to its random write steady
  state.
- ``fio-jobs`` runs the fio jobs on both kernels in turn, and files
  each run as a sample.

A record does not say whether the drive was preconditioned: the samples
of one kernel, job and device are taken together whatever state the
drive was in.

Requirements
============

- Root's setup of the host, once: the controller bound to ``vfio-pci``
  and the rest of :ref:`requirements-passthrough`.
- The flake's shell, opened with :src:`tasks/nix/develop`.
- The guests' ssh key and file (:ref:`guest-ssh`). The shell's
  :cmd:`ssh` refuses a file that the group can write, which the
  distribution's :cmd:`ssh` may accept.
- The series' tree, built for a guest with the ``kernel`` workflow.

Machines
========

The base's tree is a worktree of the series' tree at the base's commit,
built with the same profiles, which ``build/.config.name`` of the
series' tree names:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ git -C ~/linux worktree add ~/linux-base v7.4-rc4
   $ dagu --config engines/dagu/config.yaml start kernel -- \
       directory=~/linux-base profile=guest+block-layer+nvm-express-driver

The two trees' ``build/include/config/kernel.release`` must differ: a
record names a kernel by its release.

``knix-machine`` makes each machine, on the system of the ``guest``
closure, and gives it the controller at its PCI address:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start knix-machine -- \
       machine=fio-knix-mam-series directory=~/linux \
       passthrough=0000:41:00.0
   $ dagu --config engines/dagu/config.yaml start knix-machine -- \
       machine=fio-knix-mam-base directory=~/linux-base \
       passthrough=0000:41:00.0

The two machines have one shape, which ``fio-jobs`` takes:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/qemu-system/shape --family fio --method knix \
       --drop-in tasks/qemu-system/files/passthrough.conf
   shape=HEX

Device format
=============

Read the format in use and the limits the kernel takes from it, in
either machine. The atomic write limits count logical blocks, so they
change with the format:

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
``atomic-write-256k`` batches as many writes as a command of 256 KiB
takes. A namespace with a ``multipath`` directory is a multipath head,
and fio's counters are read from its path (:doc:`/tasks/fio`).

``nvme-format`` formats the namespace in one machine, erasing it, and
stops the machine:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start nvme-format -- \
       machine=fio-knix-mam-series directory=~/linux \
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
       machine=fio-knix-mam-base directory=~/linux-base \
       device=/dev/disk/by-id/nvme-eui.0123456789abcdef

Samples
=======

``fio-jobs`` runs ``fio-series`` for each job, one after the other. For
each sample it starts the base's machine, runs the job, files the run
and stops the machine, then does the same on the series' machine, so the
two kernels take turns at the controller. ``records_commit=true``
commits each job's samples once the job ends:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fio-jobs -- \
       machine=fio-knix-mam series=~/linux base=~/linux-base shape=HEX \
       device=/dev/disk/by-id/nvme-eui.0123456789abcdef \
       records_commit=true

``jobs`` defaults to ``atomic-merge``, ``atomic-write``,
``atomic-write-libaio``, ``atomic-write-pvsync2``,
``atomic-write-256k``, ``atomic-write-2m``, ``atomic-verify`` and
``atomic-verify-merge``, and ``samples`` to ten a kernel.
``'jobs=["atomic-write"]'`` runs one job, and ``'samples=[1]'`` one
sample of each, as a look at the drive before it is preconditioned.

A format changes what the drive reports of itself, so the records keep
the samples of each format apart. For a second format, run
``nvme-format``, ``fio-precondition`` and ``fio-jobs`` again in that
order.

The site of kresults shows each job's samples of the base and of the
series side by side, on the series' page (:doc:`/records`).

Run times
=========

A sample of a two-minute job takes about 2.5 minutes: the machine's
boot, about 9 s, fio's 10 s of ramp and 120 s of run, the record, and
the machine's stop. Ten samples a kernel make 20 samples, about 50
minutes a job. ``atomic-merge``, ``atomic-verify`` and
``atomic-verify-merge`` run for seconds, so the 20 samples of each take
about 10 minutes, mostly boots. The eight jobs take about 5 hours.
These times are worked out from the parts named here, and none is
measured on a drive.

``fio-precondition`` writes the drive's capacity once. The pass takes
at least the capacity divided by the drive's rate of sequential writes,
56 minutes for 15.36 TB at 4.6 GB/s; random writes are slower.
