.. SPDX-License-Identifier: copyleft-next-0.3.1

===
git
===

Two :term:`tasks <Task>` get the :term:`tree <Tree>` a series is applied
in, or checked at its base. One adds it with :cmd:`git worktree`:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/git/worktree --directory ~/linux --path ~/wt/series \
       --commit-ish HEAD

:src:`worktree <tasks/git/worktree>` adds ``--path`` as a detached
worktree of the tree in ``--directory``, at ``--commit-ish``, a full
checkout. Where ``--path`` has a worktree already, it leaves it as it is,
at whatever commit it has, so the task runs again after a failure. The
checkout is made at ``--path`` with ``.new`` after it and moved into
place last, so a run that was cut leaves no ``--path`` that looks done.
It starts no unit and leaves no :term:`record <Record>`.

:src:`fetch <tasks/git/fetch>` fetches every remote of a tree first,
with ``git fetch --all``: a series names the commit it was made on,
and a tree fetched last week may not have it. A base that is on no
remote of yours stays missing, and ``worktree`` then fails at it; add
the remote of the list's tree, as ``git remote add`` does.

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/git/fetch --directory ~/linux

Two more serve a workflow that builds each commit of a series
(:doc:`/engines/dagu`). :src:`commits <tasks/git/commits>` prints each
commit of a range as ``commit=``, the oldest first, with ``commits=``,
how many they are, and :src:`switch <tasks/git/switch>` checks one out,
detached, in a worktree that ``worktree`` added:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/git/commits --directory ~/wt/series --range v7.3..
   $ tasks/git/switch --directory ~/wt/series --commit-ish HEAD~1

.. _requirements-git:

Requirements
============

.. tab-set::
   :sync-group: distro

   .. tab-item:: Debian
      :sync: debian

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install git

   .. tab-item:: Fedora
      :sync: fedora

      .. code-block:: console
         :class: cmd-host

         $ sudo dnf install git

   .. tab-item:: Ubuntu
      :sync: ubuntu

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install git
