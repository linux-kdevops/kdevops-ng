.. SPDX-License-Identifier: copyleft-next-0.3.1

======================
A guest and bare metal
======================

A suite runs on the kernel under test, and that kernel runs in one of
two places. A guest boots it in QEMU (:doc:`guest`), with nothing of
the host's at stake, and a rebuild reaches it at the next start. On
bare metal the host itself boots it, and the numbers are those of the
host's hardware. The tasks and the workflows are the same for both;
what differs is what each place gives a run, and what root has to set
up beforehand.

What differs
============

.. list-table::
   :header-rows: 1
   :widths: 16 42 42

   * -
     - A guest
     - Bare metal
   * - The kernel
     - QEMU loads ``build/`` of the tree at each start.
     - Root installs each kernel and boots it, once for each.
   * - The suite
     - Built in the disk, under root's ``~/.local/lib``
       (:doc:`/tasks/libguestfs`).
     - Built by its ``install`` task under your ``~/.local/lib``. Only
       fio runs so: blktests, fstests and pynfs need root, and run in
       guests alone.
   * - Who runs it
     - Root's service manager in the guest.
     - Your service manager, as you.
   * - The device
     - Emulated by QEMU, or the host's controller given to the guest
       through VFIO.
     - The host's kernel drives it, and you own its node.
   * - udev
     - The unit turns udev's watch off for the device itself.
     - Root's rule turns it off, once.

A unit that runs as you on bare metal never asks for root. What it
needs of root's, root sets up once, beforehand, and the unit checks
for it and stops with the reason where something is missing, before it
writes anything.

.. _bare-metal-root:

Root's setup, once
==================

Nothing in kdevops-ng runs :cmd:`sudo`: each line below is yours to
type, and none needs typing again for a later run. The packages of
:doc:`requirements` and of each suite's page come first, with the
:ref:`I/O accounting <requirements-io>` of the same page.

.. _requirements-fio-device:

The device
----------

A job on a real NVMe device needs root once, for the device alone. The
device must not hold anything you keep, since a job overwrites it, and
must not be the disk the host boots from.

Find its PCI address, and the namespace's ``wwid``, which names it
whatever number the kernel gives it at boot:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ basename "$(readlink --canonicalize /sys/class/block/nvme1n1/device/device)"
   0000:41:00.0
   $ cat /sys/class/block/nvme1n1/wwid
   eui.0123456789abcdef

On bare metal fio runs as you, and opens the namespace for direct I/O.
A udev rule gives you that one namespace, by its ``wwid``, and turns
off udev's watch on it (`udev and the device`_). Put your user name in
place of ``YOU``:

.. code-block:: text
   :caption: /etc/udev/rules.d/70-kdevops-ng-fio.rules

   SUBSYSTEM=="block", ENV{DEVTYPE}=="disk", ATTR{wwid}=="eui.0123456789abcdef", OWNER="YOU", MODE="0600", OPTIONS+="nowatch"

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ sudo udevadm control --reload-rules
   $ sudo udevadm trigger --subsystem-match=block --action=change

The same open lets :cmd:`nvme` ``id-ctrl`` and ``id-ns`` read the
device for the record: Linux 6.2 and later take those two Identify
commands from whoever may open the namespace, without
``CAP_SYS_ADMIN``.

A guest takes the whole controller through VFIO instead, and the
host's kernel never drives it. The IOMMU has to be on: AMD's is on by
default, and Intel's where the kernel's command line has
``intel_iommu=on`` or the distribution builds it on. The controller has
to be alone in its IOMMU group, as it is where the group lists one
address:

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

On Fedora the install is ``sudo dnf install driverctl``. The rest,
giving the VFIO nodes to the ``kvm`` group and raising the locked
memory a user's machine may pin, is the generator's, on its page
`PCI passthrough`_.

The binding holds the controller for the guests on every boot, so the
host's kernel has no namespace of it to run a job on. Before the runs
on bare metal, root gives the controller back to the ``nvme`` driver:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ sudo driverctl unset-override 0000:41:00.0

The bootloader
--------------

Each boot on bare metal runs one of two kernels, and the next is named
for one boot alone, so that a kernel that fails to boot falls back to
the default. With GRUB that takes a saved default, once:

.. code-block:: text
   :caption: /etc/default/grub

   GRUB_DEFAULT=saved

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ sudo update-grub

On Fedora the last line is ``sudo grub2-mkconfig -o
/boot/grub2/grub.cfg``. systemd-boot needs nothing: ``systemctl reboot
--boot-loader-entry=`` names the entry for one boot.

Root's part for each kernel
---------------------------

Root installs each kernel the two trees build for the host, once for
each build, and names the kernel of each boot. These are the lines no
setup removes:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ sudo tasks/kernel/install --directory ~/.local/state/b4/CHANGE-ID/base
   $ sudo tasks/kernel/install --directory ~/.local/state/b4/CHANGE-ID/series
   $ sudo grub-reboot 'Advanced options for Debian GNU/Linux>Debian GNU/Linux, with Linux VERSION'
   $ sudo reboot

:src:`tasks/kernel/install` installs the build as the distribution
installs its own kernels. ``grub-reboot`` takes the entry's title as
``/boot/grub/grub.cfg`` has it, under its submenu.

udev and the device
===================

udev watches the disks it knows: ``60-block.rules`` of systemd gives
``nvme*``, ``sd*``, ``vd*`` and the like ``OPTIONS+="watch"``. Each time
a program that opened a watched disk for writing closes it, udev
probes the disk again, reading its partition table and its
signatures, and sends a ``change`` event. fio opens the device and
closes it once in its setup, so with the watch on, udev's reads come
at the start of every job: 113 reads in a guest around a job of four
writes, and fio's writes 100 ms later, through io_uring's workers.
The commands the device received stayed the same, a write and three
merges in each run, so the counts of a record hold either way; its
throughput and latency do not.

Stopping ``systemd-udevd`` with its two sockets ends the reads too,
for every device of the machine: no event then makes the links of
``/dev/disk`` for a device that comes or changes. ``udevadm lock``
only puts the probe off until the lock ends. ``nowatch`` ends it for
the one device and keeps udev running.

The unit of a job stops the watch for the device under test alone. In
a guest it writes a rule of ``/run/udev/rules.d`` with ``nowatch`` for
the device and triggers it, which takes one last probe before the
job's first counters, and the guest's other devices keep theirs. On
bare metal root's rule of `The device`_ gives it, and the unit stops
with the reason where udev still watches the device.

Up to systemd 262 udev lists the nodes it watches in
``/run/udev/watch``, which any user may read. Later releases watch
with fanotify and keep no such list, and the unit asks the rules
instead, as you can:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ udevadm test --json=short --action=change /sys/class/block/nvme1n1 2>/dev/null |
       jq .node.inotifyWatch
   false

A rule takes effect on the device's next event, which is why root's
setup ends with ``udevadm trigger``.

.. _bare-metal-steps:

A series on the hardware, step by step
======================================

The whole run of a series against its base, with fio, on the host that
has the drive. The guests come first, while the controller is bound to
``vfio-pci``, and bare metal after.

#. Clone kdevops-ng, `kresults`_, your Linux tree, fio and blktests,
   install the requirements of each, and name your lab
   (:doc:`requirements`, :doc:`/records`).
#. Read the drive's atomic limits while the host's ``nvme`` driver
   still has it: ``atomic_write_unit_max_bytes`` and
   ``atomic_write_boundary_bytes`` of its ``queue/`` in sysfs, and
   ``nawun``, ``nabsn`` and ``mdts`` of :cmd:`nvme` ``id-ns`` and
   ``id-ctrl``. The jobs write 16k, and a unit refuses a job larger
   than the device takes.
#. Root's setup (`Root's setup, once`_), the binding to ``vfio-pci``
   included.
#. Build fio for the host, and the disk with fio and blktests in it:

   .. code-block:: console
      :caption: host
      :class: cmd-host

      $ dagu --config engines/dagu/config.yaml start fio-install -- \
          directory=~/fio
      $ dagu --config engines/dagu/config.yaml start blktests-disk -- \
          copy_in=~/blktests fio=~/fio

#. Build the series and its base, with ``prep`` on the series' b4
   branch. Both land in worktrees under
   ``~/.local/state/b4/CHANGE-ID`` (:doc:`/engines/dagu`):

   .. code-block:: console
      :caption: host
      :class: cmd-host

      $ dagu --config engines/dagu/config.yaml start prep -- \
          directory=~/linux

#. The two machines with ``passthrough``, their shape, and
   ``fio-series`` with ``alone=true precondition=true``, as
   :ref:`fio-passthrough` shows.
#. Read the first record before any is committed: it should name the
   device by its kernel name and hold no serial number.
   ``records_commit`` is off by default.
#. Root gives the controller back to ``nvme`` (`The device`_). Check
   that udev no longer watches the namespace, with the line of
   `udev and the device`_.
#. Build both trees for the host, with ``kernel-host`` for each:

   .. code-block:: console
      :caption: host
      :class: cmd-host

      $ dagu --config engines/dagu/config.yaml start kernel-host -- \
          directory=~/.local/state/b4/CHANGE-ID/base
      $ dagu --config engines/dagu/config.yaml start kernel-host -- \
          directory=~/.local/state/b4/CHANGE-ID/series

#. Root installs both and boots one (`Root's part for each kernel`_).
#. On each boot, ``fio-host`` takes that kernel's samples and prints
   the kernel to boot next, which root boots. Five boots a side of two
   samples each give the ten (:ref:`fio-host`):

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

#. The site's page of the series sets the two kernels against each
   other (:doc:`/records`).

.. _driverctl: https://gitlab.com/driverctl/driverctl
.. _kresults: https://github.com/linux-kdevops/kresults
.. _PCI passthrough: https://github.com/linux-kdevops/qemu-system-generator/blob/main/docs/getting-started/requirements.rst#pci-passthrough
