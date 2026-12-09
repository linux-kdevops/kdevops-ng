.. SPDX-License-Identifier: copyleft-next-0.3.1

===
git
===

Two :term:`tasks <Task>` prepare the :term:`tree <Tree>` that a series is
applied in, or that is checked at the series' base. The first task adds the
tree with :cmd:`git worktree`:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/git/worktree --directory ~/linux --path ~/wt/series \
       --commit-ish HEAD

:src:`worktree <tasks/git/worktree>` adds ``--path`` as a detached
worktree of the tree in ``--directory``, at ``--commit-ish``, as a full
checkout. Where ``--path`` holds a worktree already, the task leaves that
worktree as it is, at whatever commit it has. The task can therefore run
again after a failure. The task makes the checkout at ``--path`` with
``.new`` appended, and moves the checkout into place last. A run that was
cut short therefore leaves no ``--path`` that looks complete.

:src:`fetch <tasks/git/fetch>` runs before ``worktree``, and fetches every
remote of a tree with ``git fetch --all``. A series names the commit it was
made on, and a tree fetched last week may not have that commit. A base that
is on none of your remotes stays missing, and ``worktree`` then fails at it.
In that case, add the remote of the mailing list's tree with
``git remote add``.

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/git/fetch --directory ~/linux

Two more tasks serve a workflow that builds each commit of a series
(:doc:`/engines/dagu`). :src:`commits <tasks/git/commits>` prints each
commit of a range as a ``commit=`` line, the oldest first, and the number of
commits as ``commits=``. :src:`switch <tasks/git/switch>` checks out one
commit, detached, in a worktree that ``worktree`` added:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/git/commits --directory ~/wt/series --revision-range v7.3..
   $ tasks/git/switch --directory ~/wt/series --start-point HEAD~1

:src:`common-dir <tasks/git/common-dir>` prints ``directory=PATH``, the Git
directory that a tree shares with its worktrees. A commit in any of the
worktrees writes that directory. The ``series`` workflow lets the unit of
:src:`tasks/b4/shazam` write it (:doc:`b4`):

.. code-block:: console
   :class: cmd-host

   $ tasks/git/common-dir --directory ~/linux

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
