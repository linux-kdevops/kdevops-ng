.. SPDX-License-Identifier: copyleft-next-0.3.1

======
smatch
======

Debian and Ubuntu ship no `smatch`_, and a distribution that ships smatch may
ship an old version of it. Three :term:`tasks <Task>` build smatch in its
:term:`tree <Tree>`, install it for you alone, without root, and remove
it again:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/smatch/build --directory ~/smatch-build
   $ tasks/smatch/install --directory ~/smatch-build
   $ tasks/smatch/uninstall

smatch has no build directory. It builds beside its sources, in the files
that its ``.gitignore`` names, and changes no file that the tree tracks. Give
the tasks a clone that you keep for the build, not a clone that you work in,
or give them a worktree of such a clone:

.. code-block:: console
   :class: cmd-host

   $ git clone https://github.com/error27/smatch.git ~/smatch
   $ git -C ~/smatch worktree add --detach ~/smatch-build

smatch's own repository is https://repo.or.cz/smatch.git, which does not
answer from every country. The repository on GitHub is its author's mirror.

:src:`install <tasks/smatch/install>` puts smatch under
``~/.local/lib/smatch``, a prefix of its own, as `UAPI.9`_ sorts a user's
files. The task links ``~/.local/bin/smatch`` to the smatch in that prefix.
The tree also builds programs of other names, a sparse among them, and none
of those programs reaches your ``PATH``. The build takes the prefix as well,
because smatch finds its data by the prefix.
:src:`uninstall <tasks/smatch/uninstall>` removes the link and the prefix,
and nothing else.

A :term:`record <Record>` names the smatch that ran by the version that
smatch prints. That version is the name that :cmd:`git` ``describe`` gives
smatch's commit (:doc:`/records`).

.. _requirements-smatch:

Requirements
============

.. tab-set::
   :sync-group: distro

   .. tab-item:: Debian
      :sync: debian

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install build-essential git pkgconf libsqlite3-dev \
             libssl-dev

   .. tab-item:: Fedora
      :sync: fedora

      .. code-block:: console
         :class: cmd-host

         $ sudo dnf install gcc make git pkgconf sqlite-devel openssl-devel

   .. tab-item:: Ubuntu
      :sync: ubuntu

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install build-essential git pkgconf libsqlite3-dev \
             libssl-dev

``~/.local/bin`` is on your ``PATH`` on each of the three distributions once
the directory exists. Log in again after the first install.

.. _smatch: https://github.com/error27/smatch
.. _UAPI.9: https://uapi-group.org/specifications/specs/linux_file_system_hierarchy/
