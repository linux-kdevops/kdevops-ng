.. SPDX-License-Identifier: copyleft-next-0.3.1

==========
libguestfs
==========

These :term:`tasks <Task>` make a guest that runs a distribution's
cloud image, set up with `libguestfs`_. They work in the guest's state
directory, which you make first: one downloads the image there, one
makes the guest's disk from it, one sets the disk up for its first
boot, and one installs packages in it:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/libguestfs/download_image \
       --directory ~/.local/state/machines --distribution debian-13
   $ mkdir --parents --verbose ~/.local/state/qemu-system/guest
   $ tasks/libguestfs/overlay --directory ~/.local/state/qemu-system/guest \
       --backing-file ~/.local/state/machines/debian-13-genericcloud-amd64.qcow2
   $ tasks/libguestfs/customize --directory ~/.local/state/qemu-system/guest \
       --hostname guest --ssh-inject ~/.ssh/guests.pub
   $ tasks/libguestfs/install --directory ~/.local/state/qemu-system/guest \
       --distribution debian-13 --profile block-layer+nvm-express-driver
   $ tasks/libguestfs/install --directory ~/.local/state/qemu-system/guest \
       --distribution debian-13 --profile blktests
   $ tasks/libguestfs/blktests --directory ~/.local/state/qemu-system/guest

:src:`download_image <tasks/libguestfs/download_image>` takes the image and
its checksums with :cmd:`curl`, checks the one against the other, and
moves the image into the directory only when it passes: until then the
download lies in ``download/`` there. A run leaves a whole image or
none, and a link to it named for the distribution,
``debian-13.qcow2``, so the task that makes a disk of it need not know
the file's name. The link is made last and replaced whole, and a run cut
after the image is in place only makes the link.

A distribution is a file under :src:`tasks/libguestfs/files/images` that
names the image for this host's machine, ``x86_64`` or ``aarch64``, its
checksums, and how they are checked:

``debian-13``, ``debian-14``
   Debian's generic cloud image; 14 is built daily while it is in
   testing. Debian signs neither the image nor the checksums, so they
   are as good as the TLS they come over.

``ubuntu-26.04``
   Ubuntu's server cloud image, of the release with long-term support.
   :cmd:`gpg` verifies the checksums' signature against the key of the
   ``ubuntu-keyring`` package.

``fedora-44``, ``fedora-45``
   Fedora's generic cloud image. :cmd:`gpg` verifies the checksums'
   signature against the release's key, of the
   ``distribution-gpg-keys`` package.

The key goes into a :cmd:`gpg` home made for the run, which holds no
other key, so a good signature is that key's signature.

:src:`overlay <tasks/libguestfs/overlay>` makes ``work.qcow2`` with
:cmd:`qemu-img`, an overlay of the image: what the guest writes stays in
it and the image stays as downloaded, so one download serves every
guest of that distribution. The images lie in ``~/.local/state/machines``
here, a user's ``/var/lib/machines``: a disk does not start without its
image, so a cache that may be emptied is no place for it. Making the
disk again starts the guest over. Stop the guest first.

A disk is made in layers, each of these tasks changing ``work.qcow2`` in
place. A layer is done when its file is in ``layers/`` of the directory,
``overlay``, ``resize``, ``customize``, ``install``, ``disk`` or
``blktests``. A task removes its own file and those of the
layers after it when it starts and writes its own when it ends, so a
task that was killed leaves its layer not done, and ``overlay``, the
first, removes them all. Make the disk again from ``overlay`` where a
layer is not done.

:src:`customize <tasks/libguestfs/customize>` changes the disk with
:cmd:`virt-customize`, which takes seconds and needs the guest stopped:

- the guest's name, new host keys, and the public key that opens root
  over :cmd:`ssh`, the only one;
- cloud-init off, which would write its own name, keys and network over
  these at the first boot;
- DHCP on every Ethernet card, in a file for systemd-networkd, which
  Debian and Ubuntu run. Fedora's NetworkManager asks by itself. A card
  no server answers takes a link-local address, and multicast DNS
  names the guest ``NAME.local`` to the others on its segment;
- an ``/etc/fstab`` line that mounts the modules of the kernel the
  guest boots, a share of the host, over ``/usr/lib/modules``. It is
  marked ``x-initrd.mount``, so the initrd mounts it before the guest's
  own systemd starts;
- ``/etc/fstab`` lines that mount your home, which the host shares, at
  the path it has on the host, so a tree is at the same path on both
  sides. That home is root's home in the guest: a login lands in your
  files, with your shell's prompt and aliases, and what either side
  writes there is yours on the host. Three more lines cover ``~/.ssh``,
  ``~/.config/systemd`` and ``~/.local/share/systemd`` in the guest,
  read-only: its root could otherwise read your keys, add one your
  :cmd:`ssh` trusts, or a unit your service manager starts. Over
  ``~/.ssh`` lies the one key that opens the guest. Over
  ``~/.local/lib`` lies the disk's ``/root/.local/lib``, where the tasks
  below build the suites for the guest's own libraries, at the path your
  host's builds have in your home. The guest's root reads and writes the
  rest of your home, as you do.

:src:`remove <tasks/libguestfs/remove>` deletes a disk with its
directory with its ``layers/``, as one no machine is an overlay of any
more.

The machine that boots the disk is in :doc:`/getting-started/guest`.
Run the task again after a change: it takes its earlier lines and key out
first.

:src:`install <tasks/libguestfs/install>` puts a test's requirements in
the disk before the guest boots. A profile is a file named as the kernel
:term:`profile <Profile>` of what it tests, and holds
:cmd:`virt-customize` commands, one a line, as ``--commands-from-file``
reads them: ``block-layer`` installs fio and blktrace, and
``nvm-express-driver`` nvme-cli. ``install`` runs the guest's own
package manager in the disk, and a package's name is the name its
distribution gives it, so the profiles are kept for each family of
distributions, under :src:`tasks/libguestfs/files/profiles`:
``debian``, ``fedora`` and ``ubuntu``. ``--distribution`` takes the name
``download_image`` took and picks the family. Names joined by ``+`` run
each profile in turn. The guest must be stopped.

:src:`resize <tasks/libguestfs/resize>` gives the disk a size with
:cmd:`qemu-img`, and :src:`disk <tasks/libguestfs/disk>` has it keep
its kernels itself, for a machine of the disk family
(:doc:`/tasks/qemu-system`): it takes the share of the host's modules
out of the disk's ``fstab`` and installs ``kernel-install@.service``.
The ``disk`` profile of ``install`` comes between the two. It installs
:cmd:`make` and ``strip``, and grows the root into the room ``resize``
added, since an image's root holds no second kernel. On Fedora it sets
SELinux to permissive too: root's home is yours, on a share without
labels, and sshd refuses the key there.

:src:`blktests <tasks/libguestfs/blktests>` installs `blktests`_ from a
tree of yours, so the guest runs the tests you have checked out. The
``blktests`` profile of ``install`` comes first, once: it holds the
suite's build dependencies and the commands its test groups call. The
task then copies the tree into the disk, builds it there with the
guest's own compiler, installs it as root's ``~/.local/lib/blktests``,
and deletes the copy.
It writes the commit there, and the address of it on the first remote
of the tree that has the commit and an ``https`` address, for a record
to name. Run it alone to take a newer blktests: the packages are in the
disk already. It also makes the user ``blktests``, with
systemd-sysusers, from
:src:`blktests.conf <tasks/libguestfs/files/sysusers/blktests.conf>`:
a few tests run a command as a user without privileges, and are not run
where the config names none. And it installs the units of
:src:`tasks/libguestfs/files/blktests/units`, which make the devices a
few tests ask for (:doc:`/tasks/blktests`).

:src:`fio <tasks/libguestfs/fio>` installs fio from a tree of yours as
``blktests`` does blktests, after the ``fio`` profile of ``install``
has put fio's build dependencies in the disk, as root's
``~/.local/lib/fio``, with the configure options of your host's own
build (:doc:`/tasks/fio`). :src:`fstests <tasks/libguestfs/fstests>`
and :src:`pynfs <tasks/libguestfs/pynfs>` do the same for their suites
(:doc:`/tasks/fstests`, :doc:`/tasks/pynfs`).

A suite built in the disk lies under ``/root/.local/lib``, which the
guest mounts over ``~/.local/lib`` of your home, as ``customize`` above
says: a task names the suite by its path in your home, and the guest
runs its own build there, whatever your host's distribution.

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
