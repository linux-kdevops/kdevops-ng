.. SPDX-License-Identifier: copyleft-next-0.3.1

====
knix
====

The :term:`tasks <Task>` of :src:`tasks/knix` make a machine whose
userspace is a `NixOS`_ system that `Nix`_ builds into its store from the
flake in :src:`tasks/knix/files`, on `knix`_. The machine has no
disk. Only a :term:`host <Host>` with Nix runs these tasks
(:doc:`/getting-started/requirements`). The tasks of :doc:`libguestfs`
make a machine on a :term:`distribution <Distribution>`'s image.

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/knix/host --authorized-keys ~/.ssh/guests.pub
   $ tasks/knix/closure --closure guest
   $ tasks/qemu-system/family --family fio
   $ tasks/knix/machine --machine fio-mam-series --directory ~/linux \
       --closure guest

NixOS system
============

:src:`closure <tasks/knix/closure>` runs :cmd:`nix` ``build`` on the
system that ``--closure`` names in :src:`tasks/knix/files/flake.nix`.
The :src:`flake.lock <tasks/knix/files/flake.lock>` beside that file
pins the commit of nixpkgs that Nix builds the system from. The system
is a closure: one directory of the store, with every package it needs
beside it in the store. The task links the system from
``~/.local/state/knix/NAME/closure``, and that link keeps the store's
garbage collection from removing it.

The system holds ``init`` and ``initrd``, and no kernel and no disk.
It mounts your home at its own path, as root's home, and lets root in
with your public key. :src:`host <tasks/knix/host>` writes the two once
in ``~/.local/state/knix/host/``, as the files ``home`` and
``authorized_keys``, from its ``--authorized-keys``. The flake's ``host``
input reads them. One build therefore serves every :term:`tree <Tree>`
and every machine of yours.

In the guest, ``~/.ssh``, ``~/.config/systemd`` and
``~/.local/share/systemd`` are empty and read-only, and
``~/.local/lib`` holds the suites read-only (:ref:`knix-packages`), as
in a guest of :doc:`libguestfs`. Root writes the rest of
your home as you: a file it makes there is yours on the host.

Boot
====

:src:`machine <tasks/knix/machine>` writes the machine's file from
:src:`tasks/knix/files/template.qemu`, and links the system from
``~/.local/state/knix/NAME/machines/MACHINE``, so each machine keeps the
system it was made for. The machine boots in these steps:

#. `QEMU`_ loads the kernel of your tree, ``build/arch/x86_64/boot/bzImage``
   or on an aarch64 host ``build/arch/arm64/boot/Image``, and the system's
   ``initrd``. The kernel has virtiofs, virtio-pci and
   tmpfs built in, which the ``guest`` :term:`profile <Profile>` gives it
   (:doc:`kernel`).
#. The kernel's command line names the root and the first program:
   ``root=tmpfs`` and ``init=PATH/init``, with the system's path.
#. The initrd makes the root an empty tmpfs. It mounts the host's
   ``/nix/store`` over virtiofs, read-only, and the kernel's modules,
   ``build/mod-install/lib/modules`` of the tree, on ``/lib/modules``.
#. ``init`` fills the root with links into the store and starts systemd.
#. systemd mounts your home at its own path, where the tasks' files
   are, and the empty directories over it.

Nothing a guest writes outlasts the machine's stop, except under your
home.

.. _knix-packages:

Packages from your trees
========================

The system has blktests, fio, fstests and pynfs as knix ships them.
knix builds blktests and fstests from the forks of `linux-kdevops`_,
which carry the changes kdevops-ng makes to them, and pynfs from
linux-nfs. Each suite comes with the users, services and programs its
tests ask for.

The units of the suites in the system are knix's own. The system has
none of the files that the setup tasks of :doc:`libguestfs` install in a
disk, as ``/etc/blktests`` and ``/usr/lib/blktests``. The tasks of
:doc:`blktests`, :doc:`fstests` and :doc:`pynfs` that read those files
need a machine of the ``disk`` method.

:src:`closure-tree <tasks/knix/closure-tree>` builds the system with
one package from a tree of yours in place of knix's: ``--package`` names
the package, and ``--directory`` the tree. Nix builds the tree as it
stands, with the changes to its tracked files that are not committed.
The tree's commit goes in the package's version:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/knix/closure-tree --closure guest --package fio --directory ~/fio
   $ readlink --canonicalize ~/.local/state/knix/guest/closure/sw/bin/fio
   /nix/store/...-fio-3.43+git4b513f9/bin/fio

``closure`` builds knix's fio again. A machine keeps the system it was
made with until :src:`machine <tasks/knix/machine>` makes it again. A
:term:`record <Record>` names the fio that ran by its path in the store
(:doc:`fio`).

Each package that a tree may replace, and that ``--package`` names, has
an input ``NAME-src`` in :src:`tasks/knix/files/flake.nix`:
``blktests-src``, ``fio-src``, ``pynfs-src`` and ``xfstests-src``. In the
guest, ``~/.local/lib/blktests``, ``~/.local/lib/pynfs`` and
``~/.local/lib/xfstests`` hold the installs in the store, where the
tasks of a suite look for them, with the files ``version`` and ``url``
that a record names the suite by. ``url`` is empty for a tree of yours.

Machine family
==============

A machine takes the family of the suite it runs, as a machine on a disk
does: ``fio-...``, ``blktests-...``, ``fstests-...`` or ``pynfs-...``.
It reads the lines of its family (:doc:`qemu-system`), and the system
has every suite. A machine named ``guest-...`` runs no suite, for work
of your own. Only the machine's own file names a disk, so a machine of
the Nix store has none. The other tasks of a machine are the same:
``qemu``, ``drop-in``, ``passthrough``, ``start`` and ``stop``.

``--method knix`` gives the machine's shape, which differs from that of
a machine of the same family on a disk (:ref:`fio-series`):

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/qemu-system/shape --family fio --method knix --drop-in /dev/null
   shape=HEX

.. _requirements-knix:

Requirements
============

The tasks need Nix, with the :cmd:`nix` command and flakes enabled,
:cmd:`jq` for ``closure-tree``, and qemu-system-generator
(:doc:`/getting-started/requirements`).

.. _knix: https://github.com/linux-kdevops/knix
.. _linux-kdevops: https://github.com/linux-kdevops
.. _Nix: https://nixos.org
.. _NixOS: https://nixos.org/manual/nixos/stable/
.. _QEMU: https://www.qemu.org
