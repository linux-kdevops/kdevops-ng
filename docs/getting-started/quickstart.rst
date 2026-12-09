.. SPDX-License-Identifier: copyleft-next-0.3.1

===========
Quick start
===========

Install `Git`_ (:doc:`requirements`) and the requirements of the kernel
:term:`tasks <Task>` (:ref:`requirements-kernel`), then clone kdevops-ng:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ git clone https://github.com/linux-kdevops/kdevops-ng.git
   $ cd kdevops-ng

Configure and build a `Linux`_ :term:`tree <Tree>` of your own. The kconfig
and build tasks write only in ``build/`` of the tree:

.. code-block:: console
   :class: cmd-host

   $ tasks/kernel/kconfig --directory ~/linux --target tinyconfig
   $ tasks/kernel/build --directory ~/linux

The kernel is in ``build/`` of the tree. :doc:`/tasks/kernel` documents
the other kernel tasks. Neither task writes a record. :ref:`krecords-run`
explains how what :cmd:`make` reported is written to a
:doc:`record </records>`.

.. _Git: https://git-scm.com
.. _Linux: https://kernel.org
