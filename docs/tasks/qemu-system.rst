.. SPDX-License-Identifier: copyleft-next-0.3.1

===========
qemu-system
===========

`qemu-system-generator`_ makes the unit ``qemu-system@NAME.service`` for
each machine that one of your ``.qemu`` files describes
(:doc:`/getting-started/guest`). These :term:`tasks <Task>` are the
:cmd:`systemctl` and :cmd:`journalctl` command lines that run a machine,
by the machine's name:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/qemu-system/start --machine guest
   $ tasks/qemu-system/status --machine guest
   $ tasks/qemu-system/journal --machine guest
   $ tasks/qemu-system/restart --machine guest
   $ tasks/qemu-system/stop --machine guest
   $ tasks/qemu-system/kill --machine guest

:src:`start <tasks/qemu-system/start>`, :src:`stop <tasks/qemu-system/stop>`
and :src:`restart <tasks/qemu-system/restart>` do what their names say.
When a machine names a key, stopping the machine powers its guest off over
:cmd:`ssh`. Otherwise, stopping it presses the guest's power button. Run
``restart`` to have a guest boot a rebuilt kernel.

:src:`is-active <tasks/qemu-system/is-active>` asks a machine's own systemd
whether the machine has booted, that is, whether systemd has reached the
target the machine boots to. ``--host`` names the machine, and the task asks
from the host, as ``systemctl --host`` does. On the machine itself, ``--host
.host`` asks the local systemd. The task fails while the guest does not yet
accept a connection or is still booting, so a :term:`workflow <Workflow>`
repeats it. A failed unit in the guest does not make the task fail. A
suite's tests leave such units, for example nvme-cli's connection unit after
a test of a fabric.

.. code-block:: console
   :class: cmd-host

   $ tasks/qemu-system/is-active --host guest

:src:`status <tasks/qemu-system/status>` shows the unit, its command
line and its resource usage: processor time and memory.
:src:`journal <tasks/qemu-system/journal>` shows the guest's console
since the machine last started. ``console.log`` in the machine's state
directory holds every line of the console, across starts.

:src:`kill <tasks/qemu-system/kill>` ends a machine whose guest does not
stop, and clears the failed state that killing leaves its unit in.
:src:`reset <tasks/qemu-system/reset>` does the same and then starts the
machine again. It ends the QEMU process with ``SIGKILL`` if one is
running, waits until the unit has ended, and starts the unit. The guest
then boots from its disk, with what it wrote there, as after any start.
The guest gets no chance to stop, which is what a hung guest needs.
Running ``reset`` again after a reset resets the machine again. Reset a
machine that does not answer ``ssh`` after the keepalives of
:ref:`guest-ssh`.

:src:`family <tasks/qemu-system/family>` copies the lines that the
machines of a family share to ``~/.config/qemu/systemd``, and replaces the
copy already there. Run it before you make the first machine of the
family, and again when the repository's lines change. The task also
removes a line that the repository no longer has, so put a machine's own
lines in with ``drop-in``. :src:`tasks/qemu-system/files/families` holds
the lines:

- ``10-machine.conf``, the lines that the machines of every family
  share, whether they boot on a disk or on a system of the Nix store
  (:doc:`knix`).
- for each family, a directory with the lines that only its machines
  have: the share of its suite

A ``10-machine.conf`` in a family's own directory replaces the shared
file for the machines of that family, as ``guest-nix`` has one
(:doc:`nix`).

:src:`machine <tasks/qemu-system/machine>` describes a machine of a
family. Many machines can share the lines of one family, and the first
word of a machine's name is its family. A machine named ``guest-...``
is of no suite's family and has only the lines every family shares.
The task writes the machine's file from ``template.qemu`` in the same
directory. The file holds:

- a vsock number made from the machine's name
- its disk, ``work.qcow2`` in its state directory (:doc:`libguestfs`)
- the tree whose kernel the machine boots
- the root of its distribution's image, named as ``download_image`` takes
  it
- the words that the family adds to the kernel command line, from the
  ``cmdline`` file of the family's directory in
  :src:`tasks/qemu-system/files/families`, where the family has one

A second run, for example for another tree, keeps the machine's vsock
number. Both ``family`` and ``machine`` then have qemu-system-generator
make the units again.

A machine of the ``disk`` family stands in for a bare-metal host. It
names no kernel, so the firmware starts the bootloader on its disk, and
the distribution's own kernel boots first.
:src:`machine-disk <tasks/qemu-system/machine-disk>` writes the machine's
file. :src:`tasks/kernel/install` installs a tree's kernel in the
machine's guest. Root runs the task in the guest, where the
``kernel-install`` workflow starts it on the guest's node
(:ref:`engines-dagu-nodes`). The task runs
``make modules_install install`` on the tree, at the tree's path in your
home, so the distribution's :cmd:`installkernel` makes the initramfs and
the bootloader entry. The guest needs no compiler, and boots that kernel
from its next start. The distribution's kernel stays in the bootloader's
menu.
The firmware is SeaBIOS. The drop-in ``20-uefi.conf`` of
:src:`tasks/qemu-system/files/drop-ins` changes the firmware to OVMF,
using the paths of Debian's and Ubuntu's ``ovmf`` package. A kernel for
OVMF is built with the ``uefi`` profile (:doc:`kernel`).
Root runs the same task by hand on a machine that a test owns
(:doc:`kernel`).

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/qemu-system/machine-disk --machine disk-debian
   $ tasks/qemu-system/start --machine disk-debian

.. code-block:: console
   :caption: guest
   :class: cmd-guest

   $ tasks/kernel/install --directory /home/user/linux

.. code-block:: console
   :class: cmd-host

   $ tasks/qemu-system/restart --machine disk-debian

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/qemu-system/family --family blktests
   $ tasks/qemu-system/machine --machine blktests-nvme-tcp-series \
       --directory ~/linux --distribution debian-14
   $ tasks/qemu-system/remove --machine blktests-nvme-tcp-series

:src:`qemu <tasks/qemu-system/qemu>` makes a machine run the QEMU that a
tree of yours built: ``tasks/qemu-system/qemu --machine NAME --directory
~/qemu``. The task writes a file of the machine's own that names the
binary in the tree's ``build/``. :src:`binary <tasks/qemu-system/binary>`
prints ``binary=FILE``, the QEMU program that a machine runs from its next
start: the tree's binary or the host's QEMU. The machine must already be
made.

:src:`shape <tasks/qemu-system/shape>` prints ``shape=HEX``, the SHA-256
of the files that make a machine of a family. ``--method`` names how
the machine was made. For ``disk``, on a disk of :doc:`libguestfs`, the
family lists those files in ``shape``, beside its other files, as paths
and patterns from the top of the checkout. For ``knix``, on a system of
the Nix store (:doc:`knix`), the task hashes the files that
:src:`tasks/knix/files/shape` lists, with the family's lines and
``cmdline``. ``--drop-in`` adds a file of yours, or ``/dev/null`` for
none. The same files give the same shape on two hosts,
or twice on one host, whatever home directory they are stored in. A
record of a group's whole run holds the shape (:doc:`blktests`).

:src:`drop-in <tasks/qemu-system/drop-in>` gives a machine the lines of a
file in addition to its own, as a copy in the machine's ``.qemu.d``
directory. Such a file can set a property of one of the machine's
devices, with ``set=`` lines.
:src:`passthrough <tasks/qemu-system/passthrough>` gives a machine a PCI
device of the host through VFIO, by the device's address, once root has
bound the device to ``vfio-pci``. The task first checks the binding and
the device's IOMMU group. It then writes the drop-in from
:src:`tasks/qemu-system/files/passthrough.conf` (:doc:`fio`).
:src:`processors <tasks/qemu-system/processors>` gives a machine the
processors of the host next to a PCI device, those of the device's NUMA
node: as many virtual processors, with QEMU's threads on those of the
host alone. It writes the drop-in from
:src:`tasks/qemu-system/files/processors.conf`.

:src:`remove <tasks/qemu-system/remove>` stops a machine and deletes its
file and its state directory. The state directory holds the machine's
disk and what its guest left in its shares. The lines of the machine's
family stay, since the family's other machines read them.
:src:`remove-family <tasks/qemu-system/remove-family>` deletes those lines
once the machines are gone. :src:`machines <tasks/qemu-system/machines>`
lists the machines of a family that have a file, as ``machine=`` facts,
and the number of machines as ``machines=``.
:src:`state-directory <tasks/qemu-system/state-directory>` prints
``directory=DIR``, a machine's state directory: ``qemu-system/NAME``
under ``XDG_STATE_HOME``, or under ``~/.local/state``. The workflows
that make a machine with a disk put the disk there.

:src:`tasks/qemu-system/files/machines` holds machine files to copy and
change: a guest that boots a tree's kernel, the same guest with an NVMe
namespace, and the same guest with a card on a segment that guests share
(:doc:`/getting-started/guest`).

:src:`nvme-geometry <tasks/qemu-system/nvme-geometry>` writes a drop-in
for a machine's first NVMe controller and namespaces. Every option and
Dagu parameter keeps the upstream QEMU property name 1:1 so anyone who
knows QEMU's ``nvme``, ``nvme-ns``, ``drive``, and ``iothread`` options
can read the target directly:

.. list-table::
   :header-rows: 1

   * - Option / Dagu param
     - QEMU drop-in property
   * - ``--mdts`` / ``mdts``
     - ``device.nvme0.mdts``
   * - ``--acct`` / ``acct``
     - ``device.nvme0.acct`` (``on`` or ``off``)
   * - ``--logical-block-size`` / ``logical_block_size``
     - ``device.ns0.logical_block_size``
   * - ``--physical-block-size`` / ``physical_block_size``
     - ``device.ns0.physical_block_size``
   * - ``--file`` / ``file``
     - ``drive.nvme0-ns0.file`` (created 1 GiB sparse if missing)
   * - ``--aio`` / ``aio``
     - ``drive.nvme0-ns0.aio`` (``threads`` or ``io_uring``)
   * - ``--cache`` / ``cache``
     - ``drive.nvme0-ns0.cache.direct`` and ``cache.no-flush``
   * - ``--iothreads`` / ``iothreads``
     - ``device.nvme0.iothread`` (1) or ``iothreads`` (> 1)
   * - ``--poll-max-ns`` / ``poll_max_ns``
     - ``object=iothread,...,poll-max-ns=``
   * - ``--null-co`` / ``null_co``
     - ``blockdev=driver=null-co`` + ``nvme-ns`` at ``nsid=3``
       (``/dev/disk/by-id/nvme-QEMU_NVMe_Ctrl_nvme0_3``)
   * - ``--ram`` / ``ram``
     - ``blockdev=driver=ram`` + ``device.ns0.drive=nvme0-ram``
       (``/dev/disk/by-id/nvme-QEMU_NVMe_Ctrl_nvme0_1``)
   * - ``--prealloc`` / ``prealloc``
     - ``blockdev=driver=ram,...,prealloc=`` (``on`` or ``off``)
   * - ``--hugetlb`` / ``hugetlb``
     - ``blockdev=driver=ram,...,hugetlb=`` (``on`` or ``off``, 2 MiB HugeTLB)

To eliminate host SSD, ``dm-crypt``, and ``tmpfs`` write-lock bottlenecks on
real-filesystem (``ext4`` + guest ``O_DIRECT``) replays where ``null-co``
cannot hold filesystem state, pass ``ram=2G`` (with ``prealloc=on`` and
optional ``hugetlb=on`` when host 2 MiB HugeTLB pages are reserved) on a QEMU
build with ``driver=ram``. On stock QEMU, set ``file=/dev/shm/NAME-ns0.raw``
with ``cache=unsafe`` (or a host ``brd`` block device ``file=/dev/ram0`` with
``cache=none``) alongside ``aio=io_uring``; on a QEMU build with NVMe
IOThread support, add ``iothreads`` and ``poll_max_ns=32768``, and keep
``acct=on`` when ``nvme_smart_log`` deltas are needed.

Measuring vCPU, main-loop, and IOThread saturation
--------------------------------------------------

A machine's systemd unit (``qemu-system@NAME.service``) reports combined
CPU time across all threads in the QEMU cgroup, which hides whether the
guest vCPUs (``CPU N/KVM``), QEMU's main loop thread (``qemu-system-*``,
where upstream QEMU's NVMe controller runs), or QEMU IOThreads
(``IO <id>``, or ``IO nvme-ioN`` when using NVMe ``--iothreads``)
saturated first. Because the caller owns the QEMU process, separate them
without root by sampling per-thread CPU usage from ``top -H`` or
``/proc/<pid>/task/<tid>/stat`` on the host while the workload runs:

.. code-block:: sh

   pid=$(systemctl --user show --property=MainPID --value qemu-system@NAME.service)
   top -H -b -n 2 -d 1 -p "$pid" | awk '/^top -/{c++} c==2{
     if ($12 == "IO") { io_sum += $9; if ($9 > io_max) io_max = $9 }
     else if ($12 == "CPU") { cpu_sum += $9; if ($9 > cpu_max) cpu_max = $9 }
     else if ($12 ~ /^qemu-system-/) { main_cpu += $9 }
   } END {
     printf "vCPU_max=%.0f%% vCPU_sum=%.0f%% | main=%.0f%% | IO_max=%.0f%% IO_sum=%.0f%%\n",
       cpu_max, cpu_sum, main_cpu, io_max, io_sum
   }'

Read the split together with guest CPU usage (``/proc/stat`` or
``mpstat -P ALL 1`` inside the guest):

- ``main`` near 100% while ``vCPU_max`` is below 80%: QEMU's main loop
  thread (which handles NVMe I/O when no ``--iothreads`` are attached) is
  saturated.
- ``IO_max`` near 100% while ``vCPU_max`` is below 80%: a QEMU IOThread
  (``IO <id>``, or ``IO nvme-ioN`` when using NVMe ``--iothreads``) is
  saturated; add per-queue ``--iothreads`` or ``--acct off``.
- ``vCPU_max`` near 100% while ``main`` and ``IO_max`` stay below 100%:
  the guest vCPU is the limiter and QEMU's I/O threads still have headroom.
- All below 80%: host backing storage, queue depth, or host-kernel
  contention is the limiter.

The ``fio`` family pins machines to four host CPUs (``CPUAffinity=2-5``).
When raising ``smp`` and ``--iothreads`` above two each, widen
``CPUAffinity`` in a drop-in so vCPUs, the main loop, and IOThreads each
get dedicated physical cores without SMT contention.

qemu-system-generator's `usage pages`_ cover the rest: freezing a
machine, starting machines at login, and removing a machine.

.. _qemu-system-generator: https://github.com/linux-kdevops/qemu-system-generator
.. _usage pages: https://github.com/linux-kdevops/qemu-system-generator/tree/main/docs/usage
