.. SPDX-License-Identifier: copyleft-next-0.3.1

===========
Terminology
===========

Each term has one meaning across the code, the commits and these pages.
The words listed under *Avoid* are not used for that meaning.

Actors
======

.. glossary::

   Developer
      A person who runs :term:`tasks <Task>` by hand or starts a
      :term:`workflow <Workflow>`.

      Avoid: *operator*, *user*.

   Host
      The machine a :term:`developer <Developer>` runs tasks on.

      In an option, ``--host`` keeps the meaning that :cmd:`systemctl` and
      :cmd:`ssh` give it: the machine a command connects to, which here is
      the :term:`machine <Machine>` under test.

      Avoid: *node*, *server*.

   Distribution
      The source of a :term:`host <Host>`'s :term:`tools <Tool>`. It is one
      of `Debian`_, `Fedora`_, `Ubuntu`_ or `Nix`_
      (:doc:`/getting-started/requirements`).

      Avoid: *distro*, *platform*.

Machines
========

.. glossary::

   Machine
      What boots the kernel under test. It is a :term:`guest <Guest>` or
      a bare-metal machine. A task whose unit runs in it names it with
      ``--host``, as :cmd:`systemd-run` does, and ``.host`` names the one
      the task runs on. A task of :src:`tasks/qemu-system` names a guest
      with ``--machine``, the instance of its unit.

      Avoid: *node*, *target*, *box*.

   Guest
      A virtual machine that a :term:`run <Run>` makes on a
      :term:`host <Host>` and removes again.

      Avoid: *VM*, *domain*.

   Family
      The machines that share one directory of QEMU settings, named by the
      first word of their names, as ``blktests`` or ``disk``
      (:doc:`/tasks/qemu-system`).

   Method
      Where a guest's system comes from: ``disk``, an image that
      :doc:`/tasks/libguestfs` prepares, or ``knix`` or ``nix``, a
      closure.

   Closure
      A system of the `Nix`_ store that a guest of the ``knix`` or the
      ``nix`` method boots (:doc:`/tasks/knix`, :doc:`/tasks/nix`).

Execution
=========

.. glossary::

   Tool
      A program that does the work, such as :cmd:`make`, :cmd:`git` or one
      of the kernel's scripts. A task runs a tool by the tool's own command
      line.

      Avoid: *module*, *utility*.

   Task
      A `Bash`_ executable under :src:`tasks`. It holds the commands a
      developer would type to reach one goal (:doc:`/tasks/index`).

      Avoid: *script*, *action*, *recipe*.

   Step
      What a workflow runs between two points that a rerun can start from.
      A step is one task or several. make calls it a goal.

      Avoid: *stage*, *phase*, *job*.

   Option
      What a task is told to work on, given as ``--option VALUE``. An option
      has the name that the task's tool gives that argument. For example,
      ``--directory`` is an option of make.

      Avoid: *parameter*, and *flag*, the word for a tool's own option.

   Monitor
      A tool that watches a run from a unit of its own, which starts
      before the run and stops after it, and writes what it counted when
      it stops. A record of a run names its monitors among the run's
      tools.

      Avoid: *tracer*, *probe*, *collector*.

   Workflow
      A file that orders tasks. It says which tasks run, in what order, for
      which items of a list, and how many times a task runs again. It is
      written in the language of one :term:`engine <Engine>`. Dagu's
      workflows are stored under ``engines/dagu/dags``.

      Avoid: *pipeline*, *playbook*, *flow*, and an engine's own word for
      it, as *DAG*.

   Engine
      A program that runs workflows, such as `Dagu`_ or `Ansible`_. No task
      is tied to an engine.

      Avoid: *orchestrator*, *scheduler*.

   Run
      One execution of a workflow. A :term:`record <Record>` names the run
      it was made in. A task started by hand belongs to the run ``manual``.

      Avoid: *job*, *build*.

   Transcript
      A task's log. It shows each command after a ``$`` prompt, as the
      command ran, followed by what the command printed.

      Avoid: *trace*, *debug log*.

Places
======

.. glossary::

   Checkout
      The directory that kdevops-ng is cloned in. You run tasks from it.

      Avoid: *install*, *workspace*.

   Project
      An upstream whose sources tasks work on. A project is named after its
      source directory, as ``linux``.

      Avoid: *source name*, *repository*.

   Tree
      A directory of a project's sources, which is a `Git`_ work tree. A
      developer gives the tree to a task with ``--directory``, or with the
      option that the task's tool names for it. The tree belongs to the
      developer, and a task changes no file that the tree tracks.

      Avoid: *checkout*, *repo*, *source directory*.

   Build
      What `kbuild`_ makes of a tree from one
      :term:`configuration <Configuration>`, for one architecture, with one
      compiler. A build is stored in ``build/`` of the tree
      (:doc:`/tasks/kernel`).

      Avoid: *build dir*, *output*, *objects*.

   Profile
      A file under :src:`tasks/kernel/files/profiles` that lists `kfragments`_
      fragments, named after the MAINTAINERS entry whose files it configures
      (:ref:`kernel-configuration`). A file of the same name under
      :src:`tasks/libguestfs/files/profiles` holds the commands that install
      what its tests need in a disk (:doc:`/tasks/libguestfs`).

      Avoid: *config* and *defconfig* for one.

   Check
      A task of :src:`tasks/kernel` that runs one of the kernel's own
      checkers, as ``sparse`` or ``checkpatch`` (:doc:`/tasks/kernel`).

   Configuration
      A :term:`build <Build>`'s ``.config``, named after what made it. That
      is either the make target, as ``tinyconfig``, or the
      :term:`profiles <Profile>` that the merge_config task merged.

      Avoid: *config* and *defconfig* for a target of another name.

Records
=======

.. glossary::

   Record
      The JSON file that holds what one command reported on one commit and
      one build, in the :term:`kresults` format (:doc:`/records`).

      Avoid: *report*, *result*, *artifact*.

   kresults
      The format of records, and the `repository <kresults_>`_ that
      defines it. A record's own words, as *entry*, *invocation* and
      *verdict*, are defined there.

      Avoid: *results*, *database*.

   Producer
      A program that writes records. kdevops-ng is a producer.

      Avoid: *engine*, *reporter*.

   Lab
      The name a developer gives the place where their records are made. It
      is set once in Git's configuration. A record carries the lab, and
      names no host. The format calls it ``origin``.

      Avoid: *site*, *hostname*.

.. _Ansible: https://docs.ansible.com/
.. _Bash: https://www.gnu.org/software/bash/
.. _Dagu: https://github.com/dagucloud/dagu
.. _Debian: https://www.debian.org/releases/testing/
.. _Fedora: https://docs.fedoraproject.org/en-US/releases/rawhide/
.. _Git: https://git-scm.com
.. _kbuild: https://docs.kernel.org/kbuild/index.html
.. _kfragments: https://github.com/linux-kdevops/kfragments
.. _kresults: https://github.com/linux-kdevops/kresults
.. _Nix: https://nixos.org
.. _Ubuntu: https://wiki.ubuntu.com/Releases
