.. SPDX-License-Identifier: copyleft-next-0.3.1

============
Requirements
============

kdevops-ng needs `Linux`_ with `systemd`_ 258 or later, and `Git`_ to clone it.
A :term:`task <Task>` calls every other :term:`tool <Tool>` by its name. The
:term:`host <Host>`'s :term:`distribution <Distribution>` provides those tools.

Distributions
=============

kdevops-ng runs on any distribution that has systemd 258: `Debian`_ from
release 14, which is now testing, `Fedora`_ from release 43 and `Ubuntu`_
from release 26.04 LTS. It provides the list of packages to install on
each of the three, and a flake for `Nix`_. Nix is recommended because it
pins the version of every tool. Two hosts then use identical builds of
each tool, and every :doc:`record </records>` identifies those builds.

No task installs a package or runs :cmd:`sudo`, so no task runs
``sudo apt install``. You install the tools once, and tasks and
:term:`workflows <Workflow>` are then the same on every distribution.

Nix
---

Nix is a package manager and installs beside the packages of another
distribution. The host's distribution then provides only the kernel and
systemd.

Installation
~~~~~~~~~~~~

Install Nix as its manual describes, as a `multi-user`_ or a
`single-user`_ installation:

.. tab-set::

   .. tab-item:: Multi-user

      .. code-block:: console
         :caption: host
         :class: cmd-host

         $ curl --proto '=https' --tlsv1.2 --location \
             https://nixos.org/nix/install | sh -s -- --daemon

   .. tab-item:: Single-user

      .. code-block:: console
         :caption: host
         :class: cmd-host

         $ curl --proto '=https' --tlsv1.2 --location \
             https://nixos.org/nix/install | sh -s -- --no-daemon

Configuration
~~~~~~~~~~~~~

The flake of kdevops-ng needs the :cmd:`nix` command and flakes, and Nix
enables neither by default. Enable both once for your user:

.. code-block:: console
   :class: cmd-host

   $ mkdir --parents --verbose ~/.config/nix

.. code-block:: ini
   :caption: ~/.config/nix/nix.conf

   experimental-features = nix-command flakes

Nix reads ``/etc/nix/nix.conf`` first, for every user, and then this file.
`nix.conf`_ in the manual lists each setting.

Tools
~~~~~

With Nix, the flake of kdevops-ng replaces every package list on these
pages. The flake follows the ``nixos-unstable`` branch of `nixpkgs`_, and
:src:`flake.lock` pins the commit of nixpkgs that Nix builds every
tool from. In the
:term:`checkout <Checkout>`, one command opens a shell that has all the
tools:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ nix develop

Debian, Fedora and Ubuntu
-------------------------

Root installs the packages once. Nothing in kdevops-ng runs :cmd:`sudo`,
and each package list below is a command for you to run. Every task
reaches your service manager over the D-Bus of your session. On a host
without a desktop, Debian and Ubuntu provide that session bus only with
the ``dbus-user-session`` package.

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

A :doc:`record </records>` says how much a run read and wrote when your
service manager accounts for I/O. systemd gives a user's service manager
only the ``cpu``, ``memory`` and ``pids`` controllers. Root adds the ``io``
controller once. The change takes effect at your next login:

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

Check that your service manager has the ``io`` controller:

.. code-block:: console
   :class: cmd-host

   $ cat "/sys/fs/cgroup/user.slice/user-$UID.slice/user@$UID.service/cgroup.controllers"
   cpu io memory pids

Without the ``io`` controller, a record leaves out the I/O figures.
systemd accounts for network traffic only in system services. No record
therefore includes network traffic.

Requirements of each part
=========================

Each part of kdevops-ng lists the tools it needs on its own page:

- :ref:`The b4 tasks <requirements-b4>`: `b4`_, Git and `GnuPG`_.
- :ref:`The git task <requirements-git>`: Git.
- :ref:`The libguestfs tasks <requirements-libguestfs>`: `curl`_, GnuPG
  and two packages that hold distributions' GPG keys.
- :ref:`The dracut task <requirements-dracut>`: `dracut`_.
- :ref:`The fio tasks <requirements-fio>`: :cmd:`jq`, and for a real
  device :ref:`root's one-time setup of it <requirements-fio-device>`.
- :ref:`The kernel tasks <requirements-kernel>`: :cmd:`make`, a compiler
  and `Perl`_, and for each check the tool that the check runs.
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
.. _multi-user: https://nix.dev/manual/nix/2.34/installation/multi-user
.. _Nix: https://nixos.org
.. _nix.conf: https://nix.dev/manual/nix/2.34/command-ref/conf-file
.. _nixpkgs: https://github.com/NixOS/nixpkgs
.. _Perl: https://www.perl.org
.. _single-user: https://nix.dev/manual/nix/2.34/installation/single-user
.. _service manager: https://www.freedesktop.org/software/systemd/man/latest/systemd.html
.. _Sphinx: https://www.sphinx-doc.org
.. _systemd: https://systemd.io
.. _Ubuntu: https://wiki.ubuntu.com/Releases
.. _unit: https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html
