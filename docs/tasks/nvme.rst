.. SPDX-License-Identifier: copyleft-next-0.3.1

====
nvme
====

:src:`format <tasks/nvme/format>` formats an NVMe namespace with one of
its LBA formats, which sets the namespace's logical block size and its
metadata. A format erases the namespace. :cmd:`nvme` ``id-ns
--human-readable`` numbers the formats:

.. code-block:: console
   :caption: guest
   :class: cmd-guest

   $ nvme id-ns --human-readable /dev/nvme0n1 | grep 'LBA Format'
   LBA Format  0 : Metadata Size: 0   bytes - Data Size: 512 bytes - Relative Performance: 0x1 Better (in use)
   LBA Format  2 : Metadata Size: 0   bytes - Data Size: 4096 bytes - Relative Performance: 0 Best

The :term:`task <Task>` runs :cmd:`nvme` ``format`` in the machine that
boots the kernel of the :term:`tree <Tree>`, with no secure erase and no
protection information:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/nvme/format --directory ~/linux --machine fio-knix-series \
       --device /dev/disk/by-id/nvme-eui.0123456789abcdef --lbaf 2

A format needs ``CAP_SYS_ADMIN``. In a guest the unit runs as root,
which holds the controller through VFIO (:ref:`fio-passthrough`). On
bare metal your own service manager runs no unit as root, and the task
takes ``--machine .host`` from root alone. :cmd:`sudo` gives root a
``PATH`` of its own, without the tools of the flake's shell, so root
runs the host's :cmd:`nvme` there:

.. code-block:: console
   :class: cmd-host

   $ sudo nvme format --lbaf=2 --ses=0 --pi=0 --force /dev/nvme1n1

The atomic write limits of a namespace are counted in logical blocks,
so a new format can change ``atomic_write_unit_max_bytes`` and
``atomic_write_boundary_bytes``. Read the limits again after a format,
before the fio jobs run (:doc:`fio`).

What :cmd:`nvme` printed goes to ``build/logs/nvme-format/`` of the
tree. The task leaves no :term:`record <Record>`.
