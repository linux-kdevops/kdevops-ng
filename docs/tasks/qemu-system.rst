.. SPDX-License-Identifier: copyleft-next-0.3.1

===========
qemu-system
===========

`qemu-system-generator`_ makes the unit ``qemu-system@NAME.service`` of
each machine a ``.qemu`` file of yours describes
(:doc:`/getting-started/guest`). These :term:`tasks <Task>` are the
:cmd:`systemctl` and :cmd:`journalctl` command lines that run one, by
the machine's name:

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
A machine that names a key powers its guest off over :cmd:`ssh` when it
stops, and has its power button pressed otherwise. A guest takes a
rebuilt kernel with ``restart``.

:src:`is-active <tasks/qemu-system/is-active>` asks the guest's own
systemd whether it has booted, by the target it boots to, from the
host as ``systemctl --host`` does. It fails while the guest takes no
connection yet or still boots, so a
:term:`workflow <Workflow>` repeats it. A unit of the guest that
failed does not fail it: a suite's tests leave such units, as
nvme-cli's connection unit after a test of a fabric.

:src:`status <tasks/qemu-system/status>` shows the unit, its command
line and its resource usage, processor time and memory.
:src:`journal <tasks/qemu-system/journal>` shows the guest's console
since the machine last started. ``console.log`` in the machine's state
directory holds every line of it, across starts.

:src:`kill <tasks/qemu-system/kill>` ends a machine whose guest does not
stop, and clears the failed state that leaves its unit in.
:src:`reset <tasks/qemu-system/reset>` does that and starts the machine
again: it ends the QEMU with ``SIGKILL`` where one runs, waits until the
unit has ended, and starts it, so the guest boots from
its disk, with what it wrote there, as after any start. It gives the guest
no chance to stop, as a hung guest needs, and runs again after a reset
as a reset. A machine that answers no ``ssh`` after the keepalives of
:ref:`guest-ssh` is the one to reset.

:src:`family <tasks/qemu-system/family>` copies the lines the machines
of a family share to ``~/.config/qemu/systemd``, replacing the copy
there. Run it before the first machine of the family and again when the
repository's lines change: a line the repository no longer has goes
too, so a machine's own lines go in with ``drop-in``.
:src:`tasks/qemu-system/files/families` has them: the lines every
family's machines share, ``10-machine.conf``, and for each family a
directory with the lines its machines alone have: the share of its
suite.

:src:`machine <tasks/qemu-system/machine>` describes a machine of a
family, one of many that share their lines: the family is the first
word of the machine's name. It writes the machine's file from
``template.qemu`` there, with a vsock number made from its name, the
tree whose kernel it boots, and the root of its distribution's image,
named as ``download_image`` takes it, and the words its family adds to
the kernel command line, the ``cmdline`` file of the family's directory
in :src:`tasks/qemu-system/files/families`, where it has one. A second
run, as for another tree, keeps the machine's number. Both tasks then
have qemu-system-generator make the units again.

A machine of the ``disk`` family stands in for a bare-metal host: it
names no kernel, so the firmware starts the bootloader of its disk,
and the distribution's own kernel boots first.
:src:`machine-disk <tasks/qemu-system/machine-disk>` writes its file.
:src:`kernel-install <tasks/qemu-system/kernel-install>` installs a
tree's kernel in its guest, by the guest's
``kernel-install@.service``: ``make modules_install install`` on the
tree, at its path in your home, so the distribution's
:cmd:`installkernel` makes the initramfs and the bootloader's entry.
The guest needs no compiler, and boots that kernel from its next
start. The distribution's kernel stays in the bootloader's menu.
The firmware is SeaBIOS. The drop-in ``20-uefi.conf`` of
:src:`tasks/qemu-system/files/drop-ins` makes it OVMF, by the paths of
Debian's and Ubuntu's ``ovmf`` package, and a kernel for it is built
with the ``uefi`` profile (:doc:`kernel`).
:src:`tasks/kernel/install <tasks/kernel/install>` is the same command
line for a machine you are on, as root (:doc:`kernel`).

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/qemu-system/machine-disk --machine disk-debian
   $ tasks/qemu-system/kernel-install --machine disk-debian \
       --directory ~/linux
   $ tasks/qemu-system/restart --machine disk-debian

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/qemu-system/family --family blktests
   $ tasks/qemu-system/machine --machine blktests-nvme-tcp-series \
       --directory ~/linux --distribution debian-14
   $ tasks/qemu-system/remove --machine blktests-nvme-tcp-series

:src:`qemu <tasks/qemu-system/qemu>` has a machine run the QEMU a tree
of yours built, ``tasks/qemu-system/qemu --machine NAME --directory
~/qemu``: it writes a file of the machine's own that names the binary
in the tree's ``build/``. :src:`binary <tasks/qemu-system/binary>`
prints ``binary=FILE``, the QEMU program a machine that is made runs
from its next start, the tree's binary or the host's QEMU.

:src:`shape <tasks/qemu-system/shape>` prints ``shape=HEX``, the SHA-256
of the files that make a machine of a family. The family lists them, in
``shape`` beside its other files, as paths and patterns from the top of
the checkout, and ``--drop-in`` adds a file of yours, ``/dev/null`` for
none. The same files on two hosts, or on one host twice, give one
shape, whatever the home they lie in. A record of a group's whole run
holds it (:doc:`blktests`).

:src:`drop-in <tasks/qemu-system/drop-in>` gives a machine the lines
of a file beside its own, a copy in the machine's ``.qemu.d``
directory: a property of one of its devices, as ``set=`` lines.
:src:`passthrough <tasks/qemu-system/passthrough>` gives it a PCI
device of the host through VFIO, by its address, once root has bound
the device to ``vfio-pci``: it checks the binding and the device's
IOMMU group first, and writes the drop-in from
:src:`tasks/qemu-system/files/passthrough.conf` (:doc:`fio`).

:src:`remove <tasks/qemu-system/remove>` stops a machine and deletes
its file and its state directory: its disk, and what its guest left in
its shares. A family's lines stay, since its other machines read them;
:src:`remove-family <tasks/qemu-system/remove-family>` deletes those
once the machines are gone. :src:`machines <tasks/qemu-system/machines>`
lists the machines of a family that have a file, as ``machine=`` facts
with ``machines=``, their number.

:src:`tasks/qemu-system/files/machines` has machines to copy and
change: a guest that boots a tree's kernel, the same with an NVMe
namespace, and the same with a card on a segment guests share
(:doc:`/getting-started/guest`).

qemu-system-generator's `usage pages`_ have the rest: freezing a
machine, starting machines at login, and removing one.

.. _qemu-system-generator: https://github.com/linux-kdevops/qemu-system-generator
.. _usage pages: https://github.com/linux-kdevops/qemu-system-generator/tree/main/docs/usage
