.. SPDX-License-Identifier: copyleft-next-0.3.1

=====================
Guests and bare metal
=====================

A suite runs on the kernel under test, and that kernel runs in one of
two places. A guest boots the kernel in QEMU (:doc:`guest`). Nothing of
the host's is at stake, and a rebuild reaches the guest at its next start.
On bare metal, the host itself boots the kernel, and the measurements
belong to the host's hardware. The tasks and the workflows are the same in
both places. The two places differ in the environment of a run and in the
setup that root does beforehand.

Differences
===========

.. list-table::
   :header-rows: 1
   :widths: 16 42 42

   * -
     - Guest
     - Bare metal
   * - Kernel
     - QEMU loads ``build/`` of the tree at each start.
     - Root installs each kernel and boots it, once for each kernel.
   * - Suite
     - Built in the disk, under root's ``~/.local/lib``
       (:doc:`/tasks/libguestfs`).
     - Built by the suite's ``install`` task under your
       ``~/.local/lib``. Only fio runs on bare metal. blktests, fstests
       and pynfs need root, and run only in guests.
   * - Service manager
     - Root's service manager in the guest.
     - Your service manager, as you.
   * - Device
     - Emulated by QEMU, or the host's controller given to the guest
       through VFIO.
     - The host's kernel drives the device, and you own its device node.
   * - udev
     - The task turns udev's watch off for the device under test.
     - Root's udev rule turns the watch off, once.

On bare metal, a task and its unit run as you. Root sets up what the
task needs from root once, beforehand. :src:`tasks/fio/start` checks for
that setup before fio writes anything. Where something is missing, the
task stops and gives the reason.

.. _bare-metal-root:

One-time root setup
===================

You type each command below once. First install the packages that
:doc:`requirements` and each suite's page list, and set up
:ref:`I/O accounting <requirements-io>`.

Then set up the NVMe device for the runs on bare metal
(:ref:`requirements-fio-device`), and PCI passthrough for the runs in
guests (:ref:`requirements-passthrough`).

Bootloader
----------

Each boot on bare metal runs one of two kernels. The kernel of the next
boot is named for that one boot alone, so that a kernel that fails to
boot falls back to the default. With GRUB, this needs a saved default,
set once:

.. code-block:: text
   :caption: /etc/default/grub

   GRUB_DEFAULT=saved

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ sudo update-grub

On Fedora, the last command is ``sudo grub2-mkconfig -o
/boot/grub2/grub.cfg``. systemd-boot needs no setup. ``systemctl reboot
--boot-loader-entry=`` names the entry for one boot.

Install and boot each kernel
----------------------------

Root installs the kernel that each of the two trees builds for the
host, once for each build. Root also names the kernel of each boot:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ sudo tasks/kernel/install \
       --directory ~/.local/state/b4/CHANGE-ID/base
   $ sudo tasks/kernel/install \
       --directory ~/.local/state/b4/CHANGE-ID/series
   $ sudo grub-reboot 'Advanced options for Debian GNU/Linux>Debian GNU/Linux, with Linux VERSION'
   $ sudo reboot

:src:`tasks/kernel/install` installs the build as the distribution
installs its own kernels. ``grub-reboot`` takes the entry's title as
``/boot/grub/grub.cfg`` spells it, after the title of its submenu and a
``>``.

.. _udev-watch:

udev watch
==========

udev watches the disks it knows. systemd's ``60-block.rules`` gives
``nvme*``, ``sd*``, ``vd*`` and similar disks ``OPTIONS+="watch"``. Each
time a program that opened a watched disk for writing closes it, udev
probes the disk again. udev reads the disk's partition table and
signatures, and then sends a ``change`` event.

fio opens the device and closes it once during its setup. With the watch
on, udev's reads therefore come at the start of every job. In a guest,
udev made 113 reads around a job of four writes, and fio's writes came
100 ms later, through io_uring's workers. The commands that the device
received stayed the same in each run: one write and three merges. The
counts of a record therefore hold with or without the watch. The
throughput and latency of a record do not.

Stopping ``systemd-udevd`` and its two sockets also ends the reads, but
for every device of the machine. No event then makes the ``/dev/disk``
links for a device that appears or changes. ``udevadm lock`` only puts
the probe off until the lock ends. ``nowatch`` ends the probe for the one
device and keeps udev running.

``tasks/fio/start`` stops the watch only for the device under test. In
a guest, the task writes a rule with ``nowatch`` for the device to
``/run/udev/rules.d``, and triggers the device. The trigger causes one
last probe, before the job's first counters are read. The guest's other
devices keep their watch. On bare metal, root's rule for the NVMe device
(:ref:`requirements-fio-device`) sets ``nowatch``. Where udev still
watches the device, the task stops and gives the reason.

Up to systemd 262, udev lists the device nodes it watches in
``/run/udev/watch``, which any user may read. Later releases watch with
fanotify and keep no such list. On those releases the task asks the udev
rules instead, and you can do the same:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ udevadm test --json=short --action=change /sys/class/block/nvme1n1 2>/dev/null |
       jq .node.inotifyWatch
   false

.. _bare-metal-steps:

Run a series on the hardware
============================

These steps run a series against its base with fio, from start to end,
on the host that has the drive. The runs in guests come first, while the
controller is bound to ``vfio-pci``. The runs on bare metal come after.

#. Clone kdevops-ng, `kresults`_, your Linux tree, fio and blktests.
   Install the requirements of each project, and name your lab
   (:doc:`requirements`, :doc:`/records`).
#. Read the drive's atomic write limits while the host's ``nvme``
   driver still has the drive. The limits are
   ``atomic_write_unit_max_bytes`` and ``atomic_write_boundary_bytes``
   in the drive's ``queue/`` in sysfs, and ``nawun``, ``nabsn`` and
   ``mdts`` from :cmd:`nvme` ``id-ns`` and ``id-ctrl``. The jobs write
   16k, and ``tasks/fio/start`` refuses a job larger than the device's
   limits.
#. Root does the one-time setup (`One-time root setup`_), including the
   binding to ``vfio-pci``.
#. Build fio for the host, and build the disk with fio and blktests in
   it:

   .. code-block:: console
      :caption: host
      :class: cmd-host

      $ dagu --config engines/dagu/config.yaml start fio-install -- \
          directory=~/fio
      $ dagu --config engines/dagu/config.yaml start blktests-disk -- \
          copy_in=~/blktests fio=~/fio

#. Build the series and its base with ``prep``, on a Linux tree that
   has the series' b4 prep branch checked out. ``prep`` builds the series
   and the base in worktrees of their own under
   ``~/.local/state/b4/CHANGE-ID`` (:doc:`/engines/dagu`):

   .. code-block:: console
      :caption: host
      :class: cmd-host

      $ dagu --config engines/dagu/config.yaml start prep -- \
          directory=~/linux

#. Make the two machines with ``passthrough``, print their shape, and
   run ``fio-series`` with ``alone=true``, after ``fio-precondition``,
   as :ref:`fio-passthrough` and :doc:`nvme-passthrough` show. The jobs
   run on the node of each machine in Dagu's inventory
   (:ref:`engines-dagu-nodes`).
#. Read the first record before any record is committed. The record
   should name the device by its kernel name and hold no serial number.
   ``records_commit`` is off by default.
#. Root gives the controller back to the ``nvme`` driver
   (:ref:`requirements-passthrough`). Check with the command from
   `udev watch`_ that udev no longer watches the namespace.
#. Build the base tree and the series tree for the host, with one run of
   ``kernel-host`` for each tree:

   .. code-block:: console
      :caption: host
      :class: cmd-host

      $ dagu --config engines/dagu/config.yaml start kernel-host -- \
          directory=~/.local/state/b4/CHANGE-ID/base
      $ dagu --config engines/dagu/config.yaml start kernel-host -- \
          directory=~/.local/state/b4/CHANGE-ID/series

#. Root installs both kernels and boots one of them
   (`Install and boot each kernel`_).
#. On each boot, ``fio-host`` takes the samples of the kernel that runs
   and prints the kernel to boot next. Root then boots that kernel. Five
   boots of each kernel, with two samples on each boot, give each kernel
   ten samples (:ref:`fio-host`):

   .. code-block:: console
      :caption: host
      :class: cmd-host

      $ dagu --config engines/dagu/config.yaml start fio-host -- \
          base=~/.local/state/b4/CHANGE-ID/base \
          series=~/.local/state/b4/CHANGE-ID/series \
          job=atomic-write \
          device=/dev/disk/by-id/nvme-eui.0123456789abcdef \
          'samples=[1,2]'
      booted=base
      next=series

#. The site's page for the series compares the two kernels
   (:doc:`/records`).

.. _kresults: https://github.com/linux-kdevops/kresults
