.. SPDX-License-Identifier: copyleft-next-0.3.1

====
Dagu
====

`Dagu`_ runs the :term:`workflows <Workflow>` of kdevops-ng. A workflow
is a YAML file under :src:`engines/dagu/dags`, and each of its steps
runs one :term:`task <Task>` or another workflow: no step holds a
command of a :term:`tool <Tool>`.

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start kernel -- \
       directory=~/linux profile=guest+block-layer

Run :cmd:`dagu` at the top of the :term:`checkout <Checkout>`: the paths
of :src:`engines/dagu/config.yaml` start there. In a terminal
``dagu start`` shows the step that runs and the lines it prints, and
ends with a tree of the steps, each with its verdict, its duration and
its last lines. The full output of a step is a file under
``~/.local/state/dagu/logs``, which the tree names.

.. _engines-dagu-install:

Install Dagu
============

kdevops-ng runs its own branch of Dagu, ``kdevops-ng/main`` of a `fork`_.
The branch carries changes that upstream Dagu has not merged yet:

- ``dagu start`` shows the running step and its output.
- A run prints the tree of its steps when it ends.
- ``dagu status --browse`` walks through the steps of a run and their logs.

On Nix, the flake builds the commit of that branch that
:src:`nix/dagu/package.nix` pins, and the shell of :cmd:`nix` ``develop``
includes it. No other :term:`distribution <Distribution>` packages Dagu. On
those distributions, three tasks build the branch in its :term:`tree <Tree>`,
install it for your user without root, and remove it again:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/dagu/build --directory ~/dagu
   $ tasks/dagu/install --directory ~/dagu
   $ tasks/dagu/uninstall

:src:`build <tasks/dagu/build>` runs :cmd:`go build` on Dagu's command,
without the pages its server serves, and stamps the version
:cmd:`git describe` gives the tree. Go downloads the modules the tree
names, about 300 of them, into its own cache on the first build, which
no other build of a tool here does. The binary is ``build/dagu``,
and :src:`install <tasks/dagu/install>` puts it under
``~/.local/lib/dagu``, with ``~/.local/bin/dagu`` linked to it. The
build needs `Go`_, and the workflows :cmd:`jq`:

.. tab-set::
   :sync-group: distro

   .. tab-item:: Debian
      :sync: debian

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install golang-go jq

   .. tab-item:: Fedora
      :sync: fedora

      .. code-block:: console
         :class: cmd-host

         $ sudo dnf install golang jq

   .. tab-item:: Ubuntu
      :sync: ubuntu

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install golang-go jq

Workflows
=========

A workflow takes its inputs as ``name=value`` after ``--``, each named
for the option of the task it becomes, with ``_`` for ``-``. A list is
a JSON array. Each workflow's file declares its inputs with their
defaults, and Dagu refuses a name it does not declare:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start series -- \
       message_id=20260101-topic-v1-0-0123456789ab@example.org \
       directory=~/linux copy_in=~/blktests \
       'machines=["blktests-block","blktests-nvme"]'

.. list-table::
   :header-rows: 1
   :widths: 28 72

   * - Workflow
     - Description
   * - :src:`kernel <engines/dagu/dags/kernel.yaml>`
     - Configures a tree for its profiles, builds the kernel and its
       modules, makes the initrd that boots them, and writes the
       build's ``compile_commands.json``.
   * - :src:`qemu <engines/dagu/dags/qemu.yaml>`
     - Downloads a QEMU tree's subprojects, configures it for its
       targets and builds it, for a machine to run (:doc:`/tasks/qemu`).
   * - :src:`prep-qemu <engines/dagu/dags/prep-qemu.yaml>`
     - Builds the QEMU of the b4 prep branch a QEMU tree has checked
       out, and has machines run it.
   * - :src:`kernel-check <engines/dagu/dags/kernel-check.yaml>`
     - Runs each check of :doc:`/tasks/kernel` that has something to
       look at in a series.
   * - :src:`blktests-disk <engines/dagu/dags/blktests-disk.yaml>`
     - Makes the disk the machines are overlays of, from a
       distribution's image and your blktests tree, and your fio tree
       where ``fio`` names one.
   * - :src:`blktests-machine <engines/dagu/dags/blktests-machine.yaml>`
     - Makes one machine of the blktests or the fio family for a tree.
   * - :src:`blktests <engines/dagu/dags/blktests.yaml>`
     - Starts a machine, files and resumes what an interrupted run left,
       runs groups or tests in it and files their records.
   * - :src:`blktests-requirements
       <engines/dagu/dags/blktests-requirements.yaml>`
     - Prints the requirements a machine does not meet for each group,
       without running a test.
   * - :src:`family-remove <engines/dagu/dags/family-remove.yaml>`
     - Removes the machines of a family, the lines they share, and a
       distribution's disk.
   * - :src:`disk-machine <engines/dagu/dags/disk-machine.yaml>`
     - Makes a machine of the disk family, which boots its
       distribution's kernel from its disk as a bare-metal host does.
   * - :src:`kernel-install <engines/dagu/dags/kernel-install.yaml>`
     - Installs a tree's kernel in such a machine and starts it again
       on that kernel.
   * - :src:`fstests-disk <engines/dagu/dags/fstests-disk.yaml>`,
       :src:`fstests-machine <engines/dagu/dags/fstests-machine.yaml>`,
       :src:`fstests <engines/dagu/dags/fstests.yaml>`
     - The same three for fstests: its disk, a machine of a section,
       and a run of groups or tests that is filed (:doc:`/tasks/fstests`).
   * - :src:`fstests-requirements
       <engines/dagu/dags/fstests-requirements.yaml>`
     - Prints the requirements a machine does not meet for each test of
       a group of fstests, without running a test.
   * - :src:`pynfs-disk <engines/dagu/dags/pynfs-disk.yaml>`
     - Makes the disk the pynfs machines are overlays of, from a
       distribution's image and your pynfs tree (:doc:`/tasks/pynfs`).
   * - :src:`pynfs-machine <engines/dagu/dags/pynfs-machine.yaml>`
     - Makes one machine of the pynfs family for a tree.
   * - :src:`pynfs <engines/dagu/dags/pynfs.yaml>`
     - Starts a machine, runs pynfs against its guest's own NFS server
       and files its records.
   * - :src:`kernel-host <engines/dagu/dags/kernel-host.yaml>`
     - Builds a tree's kernel for this host, from the configuration of
       the kernel it runs (:doc:`/tasks/fio`).
   * - :src:`fio-host <engines/dagu/dags/fio-host.yaml>`
     - On a host booted into the kernel of a series or of its base,
       files that tree's samples of a fio job and names the kernel to
       boot next.
   * - :src:`fio-precondition <engines/dagu/dags/fio-precondition.yaml>`
     - Brings a device to its random write steady state with fio's
       SPRandom, before the samples of a job.
   * - :src:`fio-install <engines/dagu/dags/fio-install.yaml>`
     - Builds fio from your tree and installs it for you, where a machine
       finds it too (:doc:`/tasks/fio`).
   * - :src:`fio <engines/dagu/dags/fio.yaml>`
     - Runs a fio job a number of times in a machine, or on this host,
       and files each run.
   * - :src:`fio-series <engines/dagu/dags/fio-series.yaml>`
     - Runs a fio job on the machine of a series and the machine of its
       base in turn and files each run (:ref:`fio-series`).
   * - :src:`fio-sample-alone <engines/dagu/dags/fio-sample-alone.yaml>`
     - Starts a machine, runs a fio job once, files it and stops the
       machine, for machines that take turns at one device.
   * - :src:`series <engines/dagu/dags/series.yaml>`
     - Applies a series posted to a list, builds it and its base, checks
       both, runs each machine's group on both kernels at once, and
       each test that turned again.
   * - :src:`prep <engines/dagu/dags/prep.yaml>`
     - Does the same for the series of the b4 prep branch a tree of
       yours has checked out, which no list has yet.
   * - :src:`prep-kernel <engines/dagu/dags/prep-kernel.yaml>`
     - Builds the kernel of that branch and nothing else, and has
       machines boot it.
   * - :src:`lore <engines/dagu/dags/lore.yaml>`
     - Fetches from lore the series that change the files of a kernel
       profile's ``MAINTAINERS`` entry, and files each as a record
       (:doc:`/tasks/lorefetch`).
   * - :src:`records-commit <engines/dagu/dags/records-commit.yaml>`
     - Commits each record directory with changes.

``kernel-check`` runs ``kernel-check-range``, ``kernel-check-file`` and
``kernel-check-tree`` for a check of commits, of one object or file,
and of the whole tree. Each asks the records first, with the ``found``
task of its kind, and runs the check only where they do not hold its
run. ``series`` and ``prep`` each say what the series is and hand it
to ``series-trees``, which runs ``series-kernel`` once for each
compiler, to build and check the series and its base, and
``series-machine`` for each machine. That one makes the two machines of
the name and runs both at once, then ``series-pass`` for each time the
tests that turned run again. ``fio`` and ``fio-series`` run
``fio-sample`` for each run, and ``fio-series`` with ``alone=true``
runs ``fio-sample-alone``.

Check a series
==============

``kernel-check`` takes the tree to check and the tree whose series says
what to check, which is the same tree, or the series' tree for a check
of its base:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start kernel-check -- \
       directory=~/linux series=~/linux range=v7.3.. past_ref=v7.3

It lists what the series changes with ``sources`` and ``objects``, then
runs ``w1``, ``sparse``, ``smatch`` and ``coccicheck`` on each object,
``kernel-doc`` on each source file, ``headerdep`` and ``headercheck``
on each header, and ``htmldocs`` on each directory of ``Documentation``.
A check of the whole tree runs where the series changes what it reads:
``checkkconfigsymbols`` and ``kconfig-sym-check`` for a ``Kconfig``
file, ``refcheckdocs`` for ``Documentation``, ``testdocs`` for the
documentation's tools, the self-test of ``MAINTAINERS`` for that file,
and the Rust checks for Rust code. ``clang-tidy`` and ``clang-analyzer``
run under ``LLVM=1`` alone. With ``range`` it also runs ``checkpatch``
and ``get_maintainer``, and ``check-uapi`` where a UAPI header changed.

``LLVM`` is an input of ``kernel`` and ``kernel-check``, which their
tasks get as kbuild's variable: ``LLVM=1`` after the ``--`` builds and
checks with LLVM. Dagu gives a step the input, empty unless you set it,
whatever the shell that started it has exported.

A check that fails leaves the others to run, and the findings of a
check are in its :term:`record <Record>`: the workflow succeeded where
its checks ran.

Posted series
=============

``series`` fetches every remote of your tree (:doc:`/tasks/git`), and
adds two worktrees of it under ``~/.local/state/b4``,
in a directory named for the Message-ID: ``series``, where b4 applies
the series (:doc:`/tasks/b4`), and ``base``, at the commit the series
names as its base. It builds both with ``kernel``, checks both with
``kernel-check``, the base for what the series was checked for, makes
the disk, and for each name of ``machines`` makes ``NAME-series`` and
``NAME-base`` and runs the name's group of blktests in both at once.

Before the series' last commit it builds each earlier one, in the same
worktree: :cmd:`git` ``bisect`` may stop at any of them, and a commit
that does not build leaves its :term:`record <Record>` under its own
name. It then builds and checks everything once more with LLVM, in two
more worktrees, ``series-llvm`` and ``base-llvm``, since a build
directory holds one compiler's objects. ``clang-tidy`` and
``clang-analyzer`` run there alone. The machines boot the kernels GCC
built, and what fails under LLVM stops none of them.
``pynfs_machines`` names machines of the pynfs family the same way, as
``pynfs-v41``, whose disk is made from ``pynfs_copy_in``
(:doc:`/tasks/pynfs`).
``fstests_machines`` and ``fstests_copy_in`` do the same for fstests,
as ``fstests-nfs-v42`` (:doc:`/tasks/fstests`).
The base's group does not run where the records hold its run already,
on the same commit and ``.config``, with the same blktests, QEMU and
machine (:doc:`/tasks/blktests`): many series have one base. As
it ends, however it ends, it commits the records filed since it started.

A test may take its guest down. The group then stops, what it left is
filed, and the workflow runs the group again from the next test, up to
``retries`` times, 2 unless you say otherwise. A group that still has
not run to its end fails the run.

Each test runs once on the base kernel and once on the series kernel,
which gives one sample per kernel. When both groups have finished,
``series-machine`` asks the records which tests changed verdict between
the base and the series (:doc:`/tasks/blktests`). A test changes verdict
when it fails on the base and passes on the series, or the reverse.
``series-machine`` runs those tests again on both kernels, ``confirm``
times, which defaults to 10. After each pass it writes the records and
commits them. With ``confirm=0``, no test runs again.

Then it removes the two machines, with their disks and what the guests
left in their shares, which the records hold by then. A run that
failed keeps them: the same line again resumes the group in them, and
they are there to look at.

Series of a b4 prep branch
==========================

``prep`` takes a series no list has yet: the `b4`_ prep branch your
tree has checked out. Its one input is that tree, and it takes the
other inputs of ``series``:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start prep -- directory=~/linux

b4 says what the series is (:doc:`/tasks/b4`): its base, its first and
last commits, and the change-id, which names the directory of the
worktrees under ``~/.local/state/b4``. The run then goes as a run of
``series`` does, on what the branch has committed, and your tree is free
while the run lasts. b4 reads no branch of a tree with uncommitted
changes, so commit or stash them before the run starts. The series is
filed with the branch as its ref. Run again after an amend or a rebase,
the worktrees move to the new commits, :cmd:`make` builds what changed,
and a check of a commit the records hold already is skipped.

An unposted branch is yours alone, so ``prep``, ``prep-kernel`` and
``fio`` file their records and commit none of them in the tree of
records. ``records_commit=true`` has a run commit what it filed, as
``series`` does for a series from a list.

Between two runs, ``prep-kernel`` builds the branch's last commit in
the series' worktree and runs no check and no test. Each machine of
``machines`` boots that build from its next start
(:doc:`/tasks/qemu-system`). It files the branch as the series of the
build's records, and of the records of a suite run after it:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start prep-kernel -- \
       directory=~/linux 'machines=["blktests-nvme-series"]'
   $ tasks/qemu-system/restart --machine blktests-nvme-series

It takes ``profile`` as ``prep`` does, with the same default: give
both the same profiles, or the build is configured anew. It writes the
machine's file again, so it takes the ``distribution`` of the machine's
disk too. Both workflows leave ``build/compile_commands.json`` in your
tree, for your editor, from the build of the worktree
(:doc:`/tasks/kernel`): ``prep`` from the LLVM build, ``prep-kernel``
from the build it made. ``prep`` leaves ``build/rust-project.json``
there too, where LLVM's build has Rust.

``prep-qemu`` does the same for a b4 prep branch of a QEMU tree: it
builds the branch's last commit in a worktree of its own, under the
branch's change-id, with ``qemu``. Each machine of ``machines`` runs
that build from its next start:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start prep-qemu -- \
       directory=~/qemu 'machines=["blktests-nvme-series"]'
   $ tasks/qemu-system/restart --machine blktests-nvme-series

Install a kernel in a machine
=============================

``disk-machine`` makes a machine whose disk boots itself, and
``kernel-install`` installs a built tree's kernel there as its
distribution does, then starts the machine again
(:doc:`/tasks/qemu-system`). The tree is one in your home, as the
worktree ``kernel`` built:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start disk-machine -- \
       machine=disk-fedora distribution=fedora-45
   $ dagu --config engines/dagu/config.yaml start kernel-install -- \
       machine=disk-fedora directory=~/linux
   $ ssh disk-fedora uname --kernel-release

Build the tree with the distribution's profile beside ``guest`` where
it has one: Fedora's auditd fails on a kernel without ``fedora``. For
UEFI in place of SeaBIOS, give ``disk-machine`` the drop-in and build
with the ``uefi`` profile:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start disk-machine -- \
       machine=disk-fedora distribution=fedora-45 \
       drop_in=tasks/qemu-system/files/drop-ins/20-uefi.conf
   $ dagu --config engines/dagu/config.yaml start kernel -- \
       directory=~/linux profile=guest+uefi+fedora

``prep-kernel`` installs the branch's build in each machine of the disk
family among its ``machines``, with ``kernel-install``.
``family-remove`` takes the machines of a family away again:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start family-remove -- \
       family=disk

Retries and reruns
==================

A step that fails stops what needs it, and the workflow ends as failed.
``dagu retry`` runs it again from the step that failed, with the
outputs of the earlier steps:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml retry --run-id ID series

``dagu start`` again runs every step. A task then does only what is
left to do: :cmd:`make` builds what changed, a worktree that is there
stays, and a check whose run the records hold is skipped.

Facts
=====

A task prints a fact as a ``name=value`` line among the lines of its
log, and Dagu reads a step's outputs from a file of its own.
:src:`engines/dagu/facts` stands between the two: it runs the task,
prints the task's output, and hands Dagu the facts the step names.
A list is every line of a name, with the line that counts them:

.. code-block:: yaml
   :caption: engines/dagu/dags/kernel-check.yaml

   - id: kernel_objects
     run: >-
       engines/dagu/facts 'object[objects]' -- tasks/kernel/objects
       --directory ${series}
     outputs:
       - {name: objects, type: json}

A list whose count is missing, or is not its length, fails the step: an
empty list and one that was not read whole look the same without it.

Dagu gives a step each input of its workflow as a variable of the
environment too. A task clears every such variable as it starts: its
inputs are its options, and nothing else.

.. _b4: https://b4.docs.kernel.org
.. _Dagu: https://github.com/dagucloud/dagu
.. _fork: https://github.com/dagomez137/dagu
.. _Go: https://go.dev
