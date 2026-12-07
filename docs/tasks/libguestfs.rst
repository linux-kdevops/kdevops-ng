.. SPDX-License-Identifier: copyleft-next-0.3.1

==========
libguestfs
==========

These :term:`tasks <Task>` make a guest that runs a distribution's
cloud image, and set the guest up with `libguestfs`_. They work in the
guest's state directory, which you make first. In the commands below:

- ``download_image`` downloads the image;
- ``overlay`` makes the guest's disk from the image;
- ``customize`` sets the disk up for its first boot;
- ``install`` installs packages in the disk.

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/libguestfs/download_image \
       --directory ~/.local/state/machines --distribution debian-13
   $ mkdir --parents --verbose ~/.local/state/qemu-system/guest
   $ tasks/libguestfs/overlay \
       --file ~/.local/state/qemu-system/guest/work.qcow2 \
       --backing ~/.local/state/machines/debian-13-genericcloud-amd64.qcow2
   $ tasks/libguestfs/customize \
       --add ~/.local/state/qemu-system/guest/work.qcow2 \
       --hostname guest --ssh-inject root:file:$HOME/.ssh/guests.pub
   $ tasks/libguestfs/install \
       --add ~/.local/state/qemu-system/guest/work.qcow2 \
       --distribution debian-13 --profile block-layer+nvm-express-driver
   $ tasks/libguestfs/install \
       --add ~/.local/state/qemu-system/guest/work.qcow2 \
       --distribution debian-13 --profile blktests
   $ tasks/libguestfs/blktests \
       --add ~/.local/state/qemu-system/guest/work.qcow2 \
       --copy-in ~/blktests
   $ tasks/libguestfs/blktests-setup \
       --add ~/.local/state/qemu-system/guest/work.qcow2

:src:`download_image <tasks/libguestfs/download_image>` downloads the
image and its checksums with :cmd:`curl`, and checks the image against
the checksums. It moves the image into the directory only when the check
passes. Until then, the download is stored under ``download/`` in that
directory.

A run of the task leaves either a whole image or no image. It also
leaves a link to the image named for the distribution, such as
``debian-13.qcow2``. The task that makes a disk from the image then does
not need to know the image's file name. The task makes the link last and
replaces it whole. When a run is cut off after the image is in place,
the next run only makes the link.

Each distribution is a directory under
:src:`tasks/libguestfs/files/images`. Its files name the image for this
host's machine, ``x86_64`` or
``aarch64``, the image's checksums, and how the checksums are checked:

``debian-13``, ``debian-14``
   Debian's generic cloud image. Debian builds the image of 14 daily
   while 14 is in testing. Debian signs neither the image nor the
   checksums, so they are only as trustworthy as the TLS connection
   that delivers them.

``ubuntu-26.04``
   Ubuntu's server cloud image of the release with long-term support.
   :cmd:`gpg` verifies the checksums' signature against the key of the
   ``ubuntu-keyring`` package.

``fedora-44``, ``fedora-45``
   Fedora's generic cloud image. :cmd:`gpg` verifies the checksums'
   signature against the release's key, which the
   ``distribution-gpg-keys`` package provides.

The task puts the key into a :cmd:`gpg` home directory made for the
run. That directory holds no other key, so a good signature can only
come from that key.

:src:`overlay <tasks/libguestfs/overlay>` makes ``work.qcow2`` with
:cmd:`qemu-img`. ``work.qcow2`` is an overlay of the image: what the
guest writes stays in the overlay, and the image stays as it was
downloaded. One download therefore serves every guest of that
distribution.

The commands here store the images in ``~/.local/state/machines``, a
user's counterpart of ``/var/lib/machines``. A disk does not start
without its image, so the images do not belong in a cache that may be
emptied. Making the disk again starts the guest over. Stop the guest
first.

kdevops-ng makes a disk in layers. Each of these tasks changes
``work.qcow2`` in place. A layer is done when its file is in ``layers/``
of the directory. :src:`tasks/libguestfs/files/layers` holds the order
of the layers: ``overlay``, ``resize``, ``customize``, ``install``,
``disk``, and then the suites' own layers, ``blktests``, ``fio``,
``ebpf-syscall``, ``pynfs`` and ``fstests``.

When a task starts, it removes the file of its own layer and the files
of the layers after it. When the task ends, it writes the file of its
own layer. A task that was killed therefore leaves its layer not done.
``overlay``, the first layer, removes the files of all the layers. Where
a layer is not done, make the disk again, starting from ``overlay``.

:src:`customize <tasks/libguestfs/customize>` changes the disk with
:cmd:`virt-customize`. The task takes seconds, and the guest must be
stopped. It sets up:

- the guest's name, new host keys, and the public key that logs in as
  root over :cmd:`ssh`, which is the only key root accepts;
- cloud-init disabled. Otherwise cloud-init would write its own name,
  keys and network over these at the first boot;
- DHCP on every Ethernet card, in a file for systemd-networkd, which
  Debian and Ubuntu run. Fedora's NetworkManager asks for an address by
  itself. A card that no DHCP server answers takes a link-local address.
  Multicast DNS names the guest ``NAME.local`` to the other machines on
  its segment;
- an ``/etc/fstab`` line that mounts a share of the host, the modules of
  the kernel the guest boots, over ``/usr/lib/modules``. The line is
  marked ``x-initrd.mount``, so the initrd mounts the share before the
  guest's own systemd starts;
- ``/etc/fstab`` lines that mount your home, which the host shares, at
  the path it has on the host. A tree is then at the same path on the
  host and in the guest.

Your home is root's home in the guest. A login lands in your files, with
your shell's prompt and aliases. What the host or the guest writes there
belongs to you on the host.

Three more ``/etc/fstab`` lines cover ``~/.ssh``, ``~/.config/systemd``
and ``~/.local/share/systemd`` in the guest, read-only. Without them,
the guest's root could read your keys, add a key that your :cmd:`ssh`
trusts, or add a unit that your service manager starts. ``~/.ssh`` in
the guest holds only the one key that opens the guest. ``~/.local/lib``
in the guest is the disk's ``/root/.local/lib``, which holds the disk's
builds of the suites (`Test suites`_). The guest's root reads and writes
the rest of your home, as you do.

Run ``customize`` again after a change. It takes out its earlier
``/etc/fstab`` lines and key first.

:src:`remove <tasks/libguestfs/remove>` deletes a disk's ``work.qcow2``,
its ``layers/`` and its directory. Remove a disk only when no machine's
disk is an overlay of it any more, since such an overlay no longer
opens.

:doc:`/getting-started/guest` describes the machine that boots the disk.

:src:`install <tasks/libguestfs/install>` puts a test's requirements in
the disk before the guest boots. A package profile is a file named after
the kernel :term:`profile <Profile>` of what it tests. It holds
:cmd:`virt-customize` commands, one per line, as
``--commands-from-file`` reads them. For example, ``block-layer``
installs fio and blktrace, and ``nvm-express-driver`` installs
nvme-cli.

``install`` runs the guest's own package manager in the disk. A
package's name is the name that its distribution gives it. The profiles
are therefore kept for each family of distributions, under
:src:`tasks/libguestfs/files/profiles`: ``debian``, ``fedora`` and
``ubuntu``. ``--distribution`` takes the same name as ``download_image``
and picks the family from it. When profile names are joined by ``+``,
``install`` runs each profile in turn. The guest must be stopped.

:src:`resize <tasks/libguestfs/resize>` gives the disk a size with
:cmd:`qemu-img`. :src:`disk <tasks/libguestfs/disk>` makes the disk keep
its own kernels, for a machine of the disk family
(:doc:`/tasks/qemu-system`). It takes the share of the host's modules
out of the disk's ``fstab``.

The ``grow`` profile of ``install`` grows the root file system into the
room that ``resize`` added. An image's root file system has no room for
a second kernel, nor for the build tools of a suite. The ``disk``
profile, which runs between ``resize`` and ``disk``, installs
:cmd:`make` and ``strip``. On Fedora, it also sets SELinux to
permissive. Without that, sshd refuses the
key in root's home, because root's home is your home, on a share
without labels.

Test suites
===========

A suite's task builds your tree of the suite in the disk, with the
guest's own compiler and libraries. It installs the build as root's
``~/.local/lib/NAME``. The guest mounts root's ``~/.local/lib`` over
``~/.local/lib`` of your home. A task therefore names a suite by one
path on the host and in the guest. The host runs its own build, where
the suite has one, and the guest runs the disk's build.

Every suite takes the same two steps. First, ``install`` runs the
profile named for the suite, once. The profile holds the suite's build
dependencies and the commands that its tests call. Then the suite's
task runs, with the disk's directory and your tree:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/libguestfs/install \
       --add ~/.local/state/qemu-system/guest/work.qcow2 \
       --distribution debian-14 --profile fio
   $ tasks/libguestfs/fio --add ~/.local/state/qemu-system/guest/work.qcow2 \
       --copy-in ~/fio

The suite's task copies the tree into the disk and removes what a build
on the host left in it. It then builds the tree, replaces the earlier
install with the new build, and deletes the copy. Beside the install, it
writes two files for a record to name:

- ``version``, the commit;
- ``url``, the commit's address on the first remote of the tree that
  has the commit and an ``https`` address.

To take a newer tree, run the suite's task alone, since the packages are
in the disk already. The guest must be stopped.

.. list-table::
   :header-rows: 1
   :widths: 14 18 24 44

   * - Suite
     - Profiles
     - Install
     - Also in the disk
   * - :src:`blktests <tasks/libguestfs/blktests>`
     - ``blktests``
     - ``~/.local/lib/blktests``
     - The user ``blktests``, from
       :src:`blktests.conf <tasks/libguestfs/files/sysusers/blktests.conf>`,
       for the tests that run a command without privileges
       (:doc:`/tasks/blktests`).
   * - :src:`fio <tasks/libguestfs/fio>`
     - ``fio``
     - ``~/.local/lib/fio``
     - Nothing. The build takes the configure options of the host's
       build, :src:`tasks/fio/files/configure` (:doc:`/tasks/fio`).
   * - :src:`ebpf-syscall <tasks/libguestfs/ebpf-syscall>`
     - ``ebpf-syscall``
     - ``~/.local/lib/ebpf-syscall``
     - Nothing. The build has the monitors ``syscall_monitor``,
       ``iouring_monitor``, ``nvme_tp_monitor``,
       ``nvme_uring_cmd_monitor`` and ``mmap_readamp``, with a link each
       in ``/usr/local/bin``. kvio needs :cmd:`cargo`, and is left out.
       The monitors' types come from the BTF of the kernel that the
       appliance runs, which CO-RE relocates to the guest's kernel.
   * - :src:`fstests <tasks/libguestfs/fstests>`
     - ``fstests``, ``nfs``
     - ``~/.local/lib/xfstests``
     - The users that the tests run as, ``fsgqa`` among them, from
       :src:`fstests.conf <tasks/libguestfs/files/sysusers/fstests.conf>`
       (:doc:`/tasks/fstests`).
   * - :src:`pynfs <tasks/libguestfs/pynfs>`
     - ``pynfs``
     - ``~/.local/lib/pynfs``
     - Nothing (:doc:`/tasks/pynfs`).

.. note::

   fstests installs as ``xfstests``, the name that fstests' own install
   gives it. pynfs runs from the tree it was built in, so its install is
   that tree, built with ``setup.py``. blktests calls fio by name, so
   the ``block-layer`` profile installs the distribution's fio. Where
   the disk also has a build of your fio tree, that build is first on
   the guest's ``PATH``, as ``/usr/local/bin/fio``, and blktests runs it.

blktests, fstests and pynfs each have a setup task as well:
:src:`blktests-setup <tasks/libguestfs/blktests-setup>`,
:src:`fstests-setup <tasks/libguestfs/fstests-setup>` and
:src:`pynfs-setup <tasks/libguestfs/pynfs-setup>`. A setup task installs
in a disk what a run of the suite needs besides the suite. The guest
must be stopped. The task writes no layer file. It installs:

- the units that run the suite, and the units that make the devices or
  the file systems of its tests, from the suite's directory under
  :src:`tasks/libguestfs/files`;
- ``/etc/SUITE``, with the list of tools that a record names. For
  blktests, ``/etc/blktests`` also holds the config and the config of
  the run on the fallback devices, from :src:`tasks/blktests/files`. For
  fstests, ``/etc/fstests`` also holds the config of each section, from
  :src:`tasks/fstests/files/sections`;
- ``/usr/lib/SUITE``, with the scripts of :src:`tasks/krecords/files`
  (:doc:`krecords`);
- for fstests and pynfs, the exports and the settings of the NFS server;
- the ``tmpfiles.d`` lines that make ``/var/lib/SUITE`` a link to
  ``SUITE/`` of the machine's state directory in your home, and make the
  results directory of the kernel that runs.

:src:`write <tasks/libguestfs/write>` writes one file in the disk of a
stopped guest, as :cmd:`virt-customize` does with ``--write``. The
``suite-machine`` workflow writes a machine's
``/etc/blktests/environment`` and ``/etc/fstests/environment`` with it.

Of these, only fio also has a build on your host, made by
:src:`tasks/fio/build` and :src:`tasks/fio/install`. blktests, fstests
and pynfs need root, and run only in guests
(:doc:`/getting-started/bare-metal`). A new suite follows the same
pattern, as :src:`designs/suites.md` sets out.

.. _requirements-libguestfs:

Requirements
============

.. tab-set::
   :sync-group: distro

   .. tab-item:: Debian
      :sync: debian

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install curl gnupg ubuntu-keyring distribution-gpg-keys \
             qemu-utils guestfs-tools openssh-client

   .. tab-item:: Fedora
      :sync: fedora

      .. code-block:: console
         :class: cmd-host

         $ sudo dnf install curl gnupg2 ubu-keyring distribution-gpg-keys \
             qemu-img guestfs-tools openssh-clients

   .. tab-item:: Ubuntu
      :sync: ubuntu

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install curl gnupg ubuntu-keyring distribution-gpg-keys \
             qemu-utils guestfs-tools openssh-client

.. _libguestfs: https://libguestfs.org
.. _blktests: https://github.com/linux-blktests/blktests
