.. SPDX-License-Identifier: copyleft-next-0.3.1

====
QEMU
====

The :term:`tasks <Task>` of this page download the subprojects of a `QEMU`_
:term:`tree <Tree>`, configure the tree, build it, name its series and check
its commits. The tree is yours. The tasks change no file that it tracks, and
write only in its ``subprojects/`` and ``build/`` directories.

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/qemu/subprojects --directory ~/qemu
   $ tasks/qemu/configure --directory ~/qemu --target-list x86_64-softmmu
   $ tasks/qemu/build --directory ~/qemu
   $ tasks/qemu/series --directory ~/qemu --range HEAD~3..
   $ tasks/qemu/checkpatch --directory ~/qemu --range HEAD~3..

:src:`subprojects <tasks/qemu/subprojects>` has `Meson`_ download the Git
subprojects that the tree's wrap files pin.
:src:`configure <tasks/qemu/configure>` runs ``configure`` in ``build/`` for
the targets that ``--target-list`` names. It passes ``--disable-download``,
so ``configure`` fetches nothing, and takes Meson from the host or from the
wheel that the tree ships. :src:`build <tasks/qemu/build>` runs :cmd:`make`
in ``build/``, with one job for each processor.
:src:`series <tasks/qemu/series>` names the commits of a range as the
series that the tree's records belong to (:ref:`records-series`).
:src:`checkpatch <tasks/qemu/checkpatch>` checks each commit of a range
with the tree's checkpatch.pl, a `Perl`_ program, as `submitting-a-patch.rst`_
asks before a submission.

.. _requirements-qemu:

Requirements
============

.. tab-set::
   :sync-group: distro

   .. tab-item:: Debian
      :sync: debian

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install build-essential git meson ninja-build pkgconf \
             python3-venv flex bison libglib2.0-dev libpixman-1-dev

   .. tab-item:: Fedora
      :sync: fedora

      .. code-block:: console
         :class: cmd-host

         $ sudo dnf install gcc make perl git meson ninja-build pkgconf \
             python3 flex bison glib2-devel pixman-devel

   .. tab-item:: Ubuntu
      :sync: ubuntu

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install build-essential git meson ninja-build pkgconf \
             python3-venv flex bison libglib2.0-dev libpixman-1-dev

``configure`` builds a device or a backend only where it finds the
library for it. The libraries installed on the host therefore decide which
features the emulator has.

Compiler
========

``configure`` reads ``CC`` and ``CXX`` from your shell:

.. code-block:: console
   :class: cmd-host

   $ CC=clang tasks/qemu/configure --directory ~/qemu --target-list x86_64-softmmu

A unit of :src:`tasks/systemd/run` receives neither variable from your shell.
Give the variable as ``--setenv=CC=clang`` before the ``--``
(:ref:`tasks-run`). The ``qemu`` workflow hands its units neither variable.

Systemd unit
============

The ``qemu`` workflow runs each task in a unit of :src:`tasks/systemd/run`,
named after the task, as ``qemu-build-12345.service`` (:ref:`tasks-run`).
Inside the tree, the unit of ``subprojects`` may write ``subprojects/`` and
``build/``, and the units of the other tasks may write ``build/`` only. Meson
lists QEMU's block tests as it configures, and those tests make a scratch
directory. ``configure`` sets their ``TEST_DIR``, which keeps the scratch
directory in ``build/``. Your home is read-only to the unit, so the workflow
sets ``PIP_NO_CACHE_DIR`` for ``configure``'s :cmd:`pip`. pip installs the
tree's own package and downloads nothing.

.. _Meson: https://mesonbuild.com
.. _Perl: https://www.perl.org
.. _QEMU: https://www.qemu.org
.. _submitting-a-patch.rst: https://www.qemu.org/docs/master/devel/submitting-a-patch.html
