.. SPDX-License-Identifier: copyleft-next-0.3.1

===
nix
===

The :term:`tasks <Task>` of :src:`tasks/nix` make a machine that boots a
`NixOS`_ system of `nixpkgs`_ alone, built by `Nix`_ into its store from
the flake in :src:`tasks/nix/files`. The machine boots the
system's own kernel and has no disk. The host's ``/nix/store`` is the one
directory the machine shares with the :term:`host <Host>`. Only a host
with Nix runs these tasks (:doc:`/getting-started/requirements`). The
tasks of :doc:`knix` make a machine that boots the kernel of a
:term:`tree <Tree>` of yours.

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/nix/closure --closure minimal
   $ tasks/qemu-system/family --family guest-nix
   $ tasks/nix/machine --machine guest-nix-minimal --closure minimal \
       --authorized-keys ~/.ssh/guests.pub
   $ tasks/qemu-system/start --machine guest-nix-minimal
   $ ssh guest-nix-minimal uname --kernel-release
   6.18.65

NixOS system
============

:src:`closure <tasks/nix/closure>` runs :cmd:`nix` ``build`` on the
system that ``--closure`` names in :src:`tasks/nix/files/flake.nix`.
The :src:`flake.lock <tasks/nix/files/flake.lock>` beside that file pins
the commit of nixpkgs that Nix builds the system from. The task links the
system from ``~/.local/state/nix/NAME/closure``, and that link keeps the
store's garbage collection from removing the system.

``minimal`` is :src:`tasks/nix/files/minimal.nix`. Its root is a tmpfs, so
nothing that the guest writes outlasts the machine's stop. The system
holds no key and no path of yours, so one build serves every developer.

Machine
=======

:src:`machine <tasks/nix/machine>` writes the machine's file from
:src:`tasks/nix/files/template.qemu`. The file holds:

- a vsock number made from the machine's name
- the system's ``kernel``, ``initrd`` and ``init``, by the system's path
  in the store
- the public keys of ``--authorized-keys``, as the `credential`_
  ``ssh.authorized_keys.root``, which systemd writes to root's
  ``authorized_keys`` in the guest
- the share of ``/nix/store``, read-only

The task links the system from
``~/.local/state/nix/NAME/machines/MACHINE``. The machine therefore keeps
the system it was made for until ``machine`` runs again.

A machine named ``guest-nix-...`` reads the lines of
``guest-nix-.qemu.d``, which :src:`family <tasks/qemu-system/family>`
copies (:doc:`qemu-system`). Those lines share no home and name no
device beyond a network card. No task of a suite runs in such a machine:
a suite's task reads the :term:`checkout <Checkout>` through the home
share. The tasks ``start``, ``stop``, ``is-active``, ``journal`` and
``remove`` of :doc:`qemu-system` work as on any machine.

.. _credential: https://www.freedesktop.org/software/systemd/man/latest/systemd.system-credentials.html
.. _Nix: https://nixos.org
.. _NixOS: https://nixos.org/manual/nixos/stable/
.. _nixpkgs: https://github.com/NixOS/nixpkgs
