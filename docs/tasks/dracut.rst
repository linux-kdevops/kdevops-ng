.. SPDX-License-Identifier: copyleft-next-0.3.1

======
dracut
======

A guest that boots a :term:`tree <Tree>`'s kernel needs an initrd made
for that kernel. The initrd loads the kernel module of the root file system
and mounts the guest's root. It then mounts what the root's ``/etc/fstab``
marks for the initrd, which is the build's modules over ``/usr/lib/modules``.
One :term:`task <Task>` makes the initrd with `dracut`_, after
:src:`modules_install <tasks/kernel/modules_install>` has run:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/kernel/modules_install --directory ~/linux
   $ tasks/dracut/initrd --directory ~/linux

:src:`initrd <tasks/dracut/initrd>` writes ``build/initrd``. The initrd is
built for any machine rather than for this host, with no keyboard or font
setup. The task makes ``build/initrd.new`` and renames it, so
``build/initrd`` is either complete or the previous initrd. Make the initrd
again after the modules change. The ``kernel`` workflow runs the task as a
unit, and the run has no record (:ref:`tasks-unit`).

.. _requirements-dracut:

Requirements
============

.. tab-set::
   :sync-group: distro

   .. tab-item:: Debian
      :sync: debian

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install dracut-core

      .. warning::

         Install ``dracut-core``, which holds the program. The
         ``dracut`` package replaces ``initramfs-tools`` and makes the
         host's own initrd again.

   .. tab-item:: Fedora
      :sync: fedora

      .. code-block:: console
         :class: cmd-host

         $ sudo dnf install dracut

   .. tab-item:: Ubuntu
      :sync: ubuntu

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install dracut-core

      .. warning::

         Install ``dracut-core``, which holds the program. The
         ``dracut`` package replaces ``initramfs-tools`` and makes the
         host's own initrd again.

.. _dracut: https://dracut-ng.github.io/dracut-ng/
