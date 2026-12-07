.. SPDX-License-Identifier: copyleft-next-0.3.1

=====
Guest
=====

A guest boots the kernel built in a :term:`tree <Tree>`, with a
distribution's own userspace. `QEMU`_ loads the kernel and its initrd from
``build/`` of the tree. The guest's disk is an overlay of the
distribution's cloud image. The host shares two directories with the
guest over `virtiofs`_: the modules of the build and your home directory.
A rebuild therefore reaches the guest at its next start, and nothing is
installed in the guest's disk.

A guest needs the following:

- `qemu-system-generator`_ running (:ref:`requirements-qemu-system-generator`).
- A host with KVM and ``/dev/vhost-vsock``.
- The requirements that the tasks below list on their pages.

Kernel
======

Join the ``guest`` :term:`profile <Profile>` with the profile of the
subsystem you test. Then build the kernel, and install the modules and the
initrd in ``build/`` (:doc:`/tasks/kernel`, :doc:`/tasks/dracut`):

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/kernel/merge_config --directory ~/linux --profile guest+block-layer
   $ tasks/kernel/build --directory ~/linux
   $ tasks/kernel/modules_install --directory ~/linux
   $ tasks/dracut/initrd --directory ~/linux

For a guest on Fedora's image, also join the ``fedora`` profile, as in
``guest+fedora+block-layer``. Without the ``fedora`` profile, two units
fail during the guest's boot.

.. _guest-ssh:

ssh
===

All guests take the same ssh key for root. Make a key for the guests
alone:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ ssh-keygen -t ed25519 -N '' -C guests -f ~/.ssh/guests

One file tells :cmd:`ssh` how to reach every guest by the name of its
machine, with that key. The file differs by the systemd version of your
service manager. :cmd:`systemctl` ``--version`` prints that version when
you run it outside the flake's shell. Ubuntu 24.04 has systemd 255:

.. tab-set::

   .. tab-item:: systemd 259.2 or later

      .. code-block:: text
         :caption: ~/.ssh/guests.conf

         Host guest guest-* blktests-* fio-* pynfs-* fstests-* disk-*
             ProxyCommand /usr/lib/systemd/systemd-ssh-proxy machine/%n %p
             ProxyUseFdpass yes
             User root
             IdentityFile ~/.ssh/guests
             IdentitiesOnly yes
             CheckHostIP no
             StrictHostKeyChecking no
             UserKnownHostsFile /dev/null
             ConnectTimeout 30
             ServerAliveInterval 30
             ServerAliveCountMax 12

      :cmd:`systemd-ssh-proxy` asks your service manager for the machine
      of that name.

   .. tab-item:: Earlier systemd, with Nix

      .. code-block:: text
         :caption: ~/.ssh/guests.conf

         Host guest guest-* blktests-* fio-* pynfs-* fstests-* disk-*
             ProxyCommand bash -c 'exec systemd-ssh-proxy vsock/$((16#$(printf %%s %n | sha256sum | cut --characters=1-7) + 3)) %p'
             ProxyUseFdpass yes
             User root
             IdentityFile ~/.ssh/guests
             IdentitiesOnly yes
             CheckHostIP no
             StrictHostKeyChecking no
             UserKnownHostsFile /dev/null
             ConnectTimeout 30
             ServerAliveInterval 30
             ServerAliveCountMax 12

      The flake's shell has :cmd:`systemd-ssh-proxy` on ``PATH``. The
      command works out the machine's vsock number from its name, as the
      tasks do.

:cmd:`systemd-ssh-proxy` connects to the machine over vsock. The host
therefore opens no port, and the file names no address.

The last three lines end the connection to a guest that hangs without a
panic, as a guest waiting on a wedged device does. Such a guest answers
nothing, and ssh gives up after twelve missed keepalives, which take 6
minutes. :cmd:`systemctl` ``--host`` and the tasks that reach a guest
take their timeout from those three lines, and have no timeout without
them.

The file keeps no host keys. A guest gets new host keys each time its
disk is made.

Name your guests ``guest`` or ``guest-...``, or add their names to the
``Host`` line. A machine of a suite is named after its family:
``blktests-...``, ``fio-...``, ``pynfs-...`` or ``fstests-...``. The
``Host`` line holds a pattern for each of these families. A name that no
pattern matches reaches :cmd:`ssh` as the name of a network host, which
ssh cannot resolve. Every task that reaches the guest then fails with
``Could not resolve hostname``. Add the pattern of a family when you
first make a machine of that family.

Include the file from your own configuration:

.. code-block:: diff
   :caption: ~/.ssh/config

   --- a/.ssh/config
   +++ b/.ssh/config
   @@ -1 +1,2 @@
   +Include ~/.ssh/guests.conf
    Host *

The :cmd:`ssh` of the flake's shell stops with ``Bad owner or
permissions`` on a file that your group can write. Debian and Ubuntu
create such files, and their own :cmd:`ssh` reads them. Take the write
permission from your group:

.. code-block:: console
   :class: cmd-host

   $ chmod go-w ~/.ssh/config ~/.ssh/guests.conf

Disk
====

Download the distribution's image once, to a directory that every guest
of the host makes its disk from. Then make the guest's disk in the guest's
state directory, with the public half of the ssh key
(:doc:`/tasks/libguestfs`):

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

Machine
=======

The machine is a ``.qemu`` file of your own, named after the guest.
qemu-system-generator documents the keys of a ``.qemu`` file.
:src:`tasks/qemu-system/files/machines` has machine files that are ready
except for the values of your host. Copy one machine file and change the
lines that it marks ``CHANGE``: the path of your Linux tree, and a vsock
number that no other machine of the host has:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ cp --verbose tasks/qemu-system/files/machines/guest.qemu \
       ~/.config/qemu/systemd/guest.qemu

.. literalinclude:: ../../tasks/qemu-system/files/machines/guest.qemu
   :language: ini
   :caption: ~/.config/qemu/systemd/guest.qemu
   :lines: 6-

The unit runs in the guest's state directory. The ``drive`` line
therefore names the disk by its file name alone. ``TERM=dumb`` makes the
guest write its console as plain text. The ``user`` network gives the
guest an address and a way out through the host, with no setup on the
host. The two shares carry the tags that the guest's ``/etc/fstab``
mounts.

``guest.qemu``
   The guest alone.

``guest-nvme.qemu``
   The guest with an NVMe controller and one namespace, for a test of the
   NVMe driver or of the block layer on NVMe. The machine file says how to
   make the file that backs the namespace.

``guest-blktests.qemu``
   The guest with two NVMe namespaces that are empty at each start, for
   blktests (:doc:`/tasks/blktests`).

``guest-lan.qemu``
   The guest with a second network card on a segment that the guests
   share, for a test that two guests take part in (`Connect two guests`_).

Boot
====

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ systemctl --user start qemu-system-generator.service
   $ tasks/qemu-system/start --machine guest
   $ ssh guest uname --kernel-release
   7.4.0-rc2-00003-g0123456789ab
   $ systemctl --host guest is-system-running
   running

A guest answers about 12 seconds after it starts. :cmd:`systemctl`
``--host`` takes the same machine name as :cmd:`ssh`, and runs the command
in the guest. The guest's console is the unit's log:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/qemu-system/journal --machine guest

:doc:`/tasks/qemu-system` has the tasks that stop, restart and kill a
machine.

Restart after a rebuild
=======================

Build the kernel, install the modules and make the initrd again. Then
restart the guest:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/kernel/build --directory ~/linux
   $ tasks/kernel/modules_install --directory ~/linux
   $ tasks/dracut/initrd --directory ~/linux
   $ tasks/qemu-system/restart --machine guest

To start the guest over from a new disk, stop the guest and make its
disk again with the ``overlay`` and ``customize`` tasks.

Connect two guests
==================

Each machine has a ``user`` network of its own. Two guests therefore do
not see each other on that network. A second network card on a segment
that the machines share connects them, as an NFS server and its client
need.
:src:`guest-lan.qemu <tasks/qemu-system/files/machines/guest-lan.qemu>`
has that second card. Copy ``guest-lan.qemu`` once for each guest. Give
each copy its own name, state directory, vsock number and MAC address:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ cp --verbose tasks/qemu-system/files/machines/guest-lan.qemu \
       ~/.config/qemu/systemd/guest-server.qemu
   $ cp --verbose tasks/qemu-system/files/machines/guest-lan.qemu \
       ~/.config/qemu/systemd/guest-client.qemu

Every QEMU process that names the same multicast group and port is on
the segment. The segment stays on the host's loopback interface and needs
no root, as qemu-system-generator's `network page`_ explains. Nothing on
the segment hands out addresses. Each card takes a link-local address,
and a guest answers to its name followed by ``.local``:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ ssh guest-client ping -c 2 guest-server.local
   2 packets transmitted, 2 received, 0% packet loss, time 1001ms

.. _network page: https://github.com/linux-kdevops/qemu-system-generator/blob/main/docs/bootstrap/network.rst
.. _QEMU: https://www.qemu.org
.. _qemu-system-generator: https://github.com/linux-kdevops/qemu-system-generator
.. _virtiofs: https://virtio-fs.gitlab.io
