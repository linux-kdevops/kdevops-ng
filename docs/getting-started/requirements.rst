.. SPDX-License-Identifier: copyleft-next-0.3.1

============
Requirements
============

kdevops-ng needs `Linux`_ with `systemd`_ 258 or later, and `Git`_ to clone it.
A :term:`task <Task>` calls every other :term:`tool <Tool>` by its name, and the
:term:`host <Host>`'s :term:`distribution <Distribution>` provides it.

Distributions
=============

Four are supported: `Debian`_ testing, `Fedora`_ Rawhide, the development
release of `Ubuntu`_, and `Nix`_ with `nixpkgs`_' unstable branch. Nix is the
preferred one, for reproducibility: it pins every tool, so two hosts run the
same build of each, and a :doc:`record </records>` names that build.

Nix
---

The flake stands for every package list of these pages. In the
:term:`checkout <Checkout>`, one command opens a shell with all the tools:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ nix develop

It needs the :cmd:`nix` command and flakes enabled, once:

.. code-block:: console
   :class: cmd-host

   $ mkdir --parents --verbose ~/.config/nix

.. code-block:: ini
   :caption: ~/.config/nix/nix.conf

   experimental-features = nix-command flakes

Debian, Fedora and Ubuntu
-------------------------

Root installs the packages, once. Nothing in kdevops-ng runs :cmd:`sudo`:
each list is a command for you to run. Every task reaches your service
manager over the D-Bus of your session, which Debian and Ubuntu give a
host without a desktop only with ``dbus-user-session``.

.. tab-set::
   :sync-group: distro

   .. tab-item:: Debian
      :sync: debian

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install git dbus-user-session

   .. tab-item:: Fedora
      :sync: fedora

      .. code-block:: console
         :class: cmd-host

         $ sudo dnf install git

   .. tab-item:: Ubuntu
      :sync: ubuntu

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install git dbus-user-session

.. _requirements-io:

I/O accounting
==============

A :doc:`record </records>` says how much a run read and wrote where your
service manager accounts for I/O. systemd gives a user's service manager
the ``cpu``, ``memory`` and ``pids`` controllers only. Root adds ``io``,
once, and it holds from your next login:

.. code-block:: console
   :class: cmd-host

   $ sudo mkdir --parents --verbose /etc/systemd/system/user@.service.d

.. code-block:: ini
   :caption: /etc/systemd/system/user@.service.d/delegate.conf

   [Service]
   Delegate=pids memory cpu io

.. code-block:: console
   :class: cmd-host

   $ sudo systemctl daemon-reload

Check that your service manager has it:

.. code-block:: console
   :class: cmd-host

   $ cat "/sys/fs/cgroup/user.slice/user-$UID.slice/user@$UID.service/cgroup.controllers"
   cpu io memory pids

Without it a record leaves those figures out. systemd accounts for
network traffic in system services only, so no record has it.

What each part needs
====================

Each part of kdevops-ng lists its own tools, on its page:

- :ref:`The b4 tasks <requirements-b4>`: `b4`_, Git and `GnuPG`_.
- :ref:`The git task <requirements-git>`: Git.
- :ref:`The libguestfs tasks <requirements-libguestfs>`: `curl`_, GnuPG
  and two packages of distributions' keys.
- :ref:`The blktests tasks <requirements-blktests>`: :cmd:`make`, a
  compiler and liburing.
- :ref:`The fstests tasks <requirements-fstests>`: :cmd:`make`, a
  compiler, the autotools and the headers of XFS and a few libraries.
- :ref:`The dracut task <requirements-dracut>`: `dracut`_.
- :ref:`The fio tasks <requirements-fio>`: :cmd:`jq`, and for a real
  device :ref:`root's setup of it, once <requirements-fio-device>`.
- :ref:`The kernel tasks <requirements-kernel>`: :cmd:`make`, a compiler
  and `Perl`_, and for the checks the tool of each.
- :ref:`The QEMU tasks <requirements-qemu>`: `Meson`_, :cmd:`make`, a
  compiler and `Perl`_.
- :ref:`The lorefetch tasks <requirements-lorefetch>`: `Go`_.
- :ref:`The Dagu tasks <engines-dagu-install>`: `Go`_, and :cmd:`jq` for
  the workflows.
- :ref:`The smatch tasks <requirements-smatch>`: :cmd:`make`, a compiler
  and two libraries.
- :ref:`The sparse tasks <requirements-sparse>`: :cmd:`make` and a
  compiler.
- :ref:`Records <requirements-records>`: `kresults`_' :cmd:`krecord`, and a name
  for your :term:`lab <Lab>`.
- :ref:`A change to kdevops-ng <requirements-contributing>`: the checks, and
  `Sphinx`_ for these pages.
- :ref:`Vendored projects <requirements-vendor>`: `git-subrepo`_.

.. _b4: https://b4.docs.kernel.org
.. _Cargo: https://doc.rust-lang.org/cargo/
.. _curl: https://curl.se
.. _Debian: https://www.debian.org/releases/testing/
.. _dracut: https://dracut-ng.github.io/dracut-ng/
.. _Go: https://go.dev
.. _Fedora: https://docs.fedoraproject.org/en-US/releases/rawhide/
.. _Git: https://git-scm.com
.. _GnuPG: https://gnupg.org
.. _git-subrepo: https://github.com/ingydotnet/git-subrepo
.. _kresults: https://github.com/linux-kdevops/kresults
.. _Linux: https://kernel.org
.. _Meson: https://mesonbuild.com
.. _Nix: https://nixos.org
.. _nixpkgs: https://github.com/NixOS/nixpkgs
.. _Perl: https://www.perl.org
.. _service manager: https://www.freedesktop.org/software/systemd/man/latest/systemd.html
.. _Sphinx: https://www.sphinx-doc.org
.. _systemd: https://systemd.io
.. _Ubuntu: https://wiki.ubuntu.com/Releases
.. _unit: https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html
