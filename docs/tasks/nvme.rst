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

The :term:`task <Task>` runs :cmd:`nvme` ``format`` on the machine that
it is started on, with no secure erase and no protection information. A
format needs ``CAP_SYS_ADMIN``, so root runs the task:

.. code-block:: console
   :class: cmd-guest

   $ tasks/nvme/format \
       --device /dev/disk/by-id/nvme-eui.0123456789abcdef --lbaf 2

In a guest, root holds the controller through VFIO
(:ref:`fio-passthrough`). The ``nvme-format`` workflow starts a machine,
runs the task on the machine's node of Dagu's inventory and stops the
machine (:ref:`engines-dagu-nodes`):

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start nvme-format -- \
       machine=fio-knix-mam-series \
       device=/dev/disk/by-id/nvme-eui.0123456789abcdef lbaf=2

On bare metal, no workflow formats a device. :cmd:`sudo` gives root a
``PATH`` of its own, without the tools of the flake's shell, so root
runs the host's :cmd:`nvme` there:

.. code-block:: console
   :class: cmd-host

   $ sudo nvme format --lbaf=2 --ses=0 --pi=0 --force /dev/nvme1n1

The atomic write limits of a namespace are counted in logical blocks,
so a new format can change ``atomic_write_unit_max_bytes`` and
``atomic_write_boundary_bytes``. Read the limits again after a format,
before the fio jobs run (:doc:`fio`).

A format has no :term:`record <Record>`.
