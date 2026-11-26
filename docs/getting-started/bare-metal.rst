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
     - The unit turns udev's watch off for the device under test.
     - Root's udev rule turns the watch off, once.

On bare metal, a unit runs as you and never asks for root. Root sets up
what the unit needs from root once, beforehand. The unit checks for that
setup before it writes anything. Where something is missing, the unit
stops and gives the reason.

.. _bare-metal-root:

One-time root setup
===================

Nothing in kdevops-ng runs :cmd:`sudo`. You type each command below
yourself, and no command needs typing again for a later run. First install
the packages that :doc:`requirements` and each suite's page list, and set
up the :ref:`I/O accounting <requirements-io>` described on the
requirements page.

.. _requirements-fio-device:

NVMe device
-----------

A job on a real NVMe device needs root once, and only for that device. A
job overwrites the device, so the device must not hold anything you keep.
The device must also not be the disk the host boots from.

Find the device's PCI address and the namespace's ``wwid``. The ``wwid``
names the namespace whatever number the kernel gives it at boot:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ basename "$(readlink --canonicalize /sys/class/block/nvme1n1/device/device)"
   0000:41:00.0
   $ cat /sys/class/block/nvme1n1/wwid
   eui.0123456789abcdef

On bare metal, fio runs as you and opens the namespace for direct I/O.
A udev rule matches that one namespace by its ``wwid``, makes you its
owner, and turns off udev's watch on it (`udev watch`_). Put your user
name in place of ``YOU``:

.. code-block:: text
   :caption: /etc/udev/rules.d/70-kdevops-ng-fio.rules

   SUBSYSTEM=="block", ENV{DEVTYPE}=="disk", ATTR{wwid}=="eui.0123456789abcdef", OWNER="YOU", MODE="0600", OPTIONS+="nowatch"

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ sudo udevadm control --reload-rules
   $ sudo udevadm trigger --subsystem-match=block --action=change

The same permission to open the namespace lets :cmd:`nvme` ``id-ctrl``
and ``id-ns`` read the device for the record. Linux 6.2 and later accept
those two Identify commands from any process that may open the namespace,
without ``CAP_SYS_ADMIN``.

A guest instead takes the whole controller through VFIO, and the host's
kernel never drives the controller. The IOMMU has to be on. AMD's IOMMU
is on by default. Intel's IOMMU is on where the kernel's command line has
``intel_iommu=on``, or where the distribution builds the kernel with it
on. The controller also has to be alone in its IOMMU group. The
controller is alone where the group lists one address:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ ls /sys/bus/pci/devices/0000:41:00.0/iommu_group/devices
   0000:41:00.0

Root binds the controller to ``vfio-pci`` with `driverctl`_, which
keeps the binding across boots:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ sudo apt install driverctl
   $ sudo driverctl set-override 0000:41:00.0 vfio-pci

On Fedora, the install command is ``sudo dnf install driverctl``. The
rest of the setup is on qemu-system-generator's `PCI passthrough`_ page.
That setup gives the VFIO nodes to the ``kvm`` group, and raises the
locked memory that a user's machine may pin.

The binding holds the controller for the guests on every boot. The host's
kernel then has none of the controller's namespaces to run a job on.
Before the runs on bare metal, root gives the controller back to the
``nvme`` driver:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ sudo driverctl unset-override 0000:41:00.0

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
host, once for each build. Root also names the kernel of each boot. No
one-time setup removes the need for these commands:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ sudo tasks/kernel/install --directory ~/.local/state/b4/CHANGE-ID/base
   $ sudo tasks/kernel/install --directory ~/.local/state/b4/CHANGE-ID/series
   $ sudo grub-reboot 'Advanced options for Debian GNU/Linux>Debian GNU/Linux, with Linux VERSION'
   $ sudo reboot

:src:`tasks/kernel/install` installs the build as the distribution
installs its own kernels. ``grub-reboot`` takes the entry's title as
``/boot/grub/grub.cfg`` spells it, after the title of its submenu and a
``>``.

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

The unit of a job stops the watch only for the device under test. In a
guest, the unit writes a rule with ``nowatch`` for the device to
``/run/udev/rules.d``, and triggers the device. The trigger causes one
last probe, before the job's first counters are read. The guest's other
devices keep their watch. On bare metal, root's rule from `NVMe device`_
sets ``nowatch``. Where udev still watches the device, the unit stops and
gives the reason.

Up to systemd 262, udev lists the device nodes it watches in
``/run/udev/watch``, which any user may read. Later releases watch with
fanotify and keep no such list. On those releases the unit asks the udev
rules instead, and you can do the same:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ udevadm test --json=short --action=change /sys/class/block/nvme1n1 2>/dev/null |
       jq .node.inotifyWatch
   false

A rule takes effect on the device's next event. For that reason, root's
setup ends with ``udevadm trigger``.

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
   16k, and a unit refuses a job larger than the device's limits.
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
   run ``fio-series`` with ``alone=true precondition=true``, as
   :ref:`fio-passthrough` shows.
#. Read the first record before any record is committed. The record
   should name the device by its kernel name and hold no serial number.
   ``records_commit`` is off by default.
#. Root gives the controller back to the ``nvme`` driver
   (`NVMe device`_). Check with the command from `udev watch`_ that udev
   no longer watches the namespace.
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
          precondition=true 'samples=[1,2]'
      booted=base
      next=series

#. The site's page for the series compares the two kernels
   (:doc:`/records`).

.. _driverctl: https://gitlab.com/driverctl/driverctl
.. _kresults: https://github.com/linux-kdevops/kresults
.. _PCI passthrough: https://github.com/linux-kdevops/qemu-system-generator/blob/main/docs/getting-started/requirements.rst#pci-passthrough
