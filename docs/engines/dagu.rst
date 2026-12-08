.. SPDX-License-Identifier: copyleft-next-0.3.1

====
Dagu
====

`Dagu`_ runs the :term:`workflows <Workflow>` of kdevops-ng. A workflow
is a YAML file under :src:`engines/dagu/dags`. Each step of a workflow
runs one :term:`task <Task>` or another workflow. No step holds a
command of a :term:`tool <Tool>`.

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start kernel -- \
       directory=~/linux profile=guest+block-layer

Run :cmd:`dagu` at the top of the :term:`checkout <Checkout>`, because
the paths in :src:`engines/dagu/config.yaml` start there. In a
terminal, ``dagu start`` shows the running step and the lines it
prints. When the run ends, ``dagu start`` prints a tree of the steps,
each with its verdict, its duration and its last lines. The full output
of each step is stored in a file under ``~/.local/state/dagu/logs``, and
the tree names that file.

.. _engines-dagu-install:

Install Dagu
============

kdevops-ng runs its own branch of Dagu, ``kdevops-ng/main`` of a `fork`_.
The branch carries changes that upstream Dagu has not merged yet:

- ``dagu start`` shows the running step and its output.
- A run prints the tree of its steps when it ends.
- ``dagu status --browse`` walks through the steps of a run and their logs.
- A node of an inventory is reached over vsock when its host is
  ``vsock/CID``.
- A step that runs on a node starts in the working directory of its
  workflow.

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
without the pages that Dagu's server serves. It stamps the binary with
the version that :cmd:`git describe` gives for the tree. On the first
build, Go downloads the modules that the tree names, about 300 of them,
into its own cache. No other build of a tool in kdevops-ng does this.
The binary is ``build/dagu``. :src:`install <tasks/dagu/install>` puts
the binary under ``~/.local/lib/dagu`` and links ``~/.local/bin/dagu``
to it. The build needs `Go`_, and the workflows need :cmd:`jq`:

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

A workflow takes its inputs as ``name=value`` pairs after ``--``. Each
input is named for the option of the task that receives it, with ``_``
in place of ``-``. A list is given as a JSON array, and a machine of
``series`` as a JSON object in that array. The file of each
workflow declares its inputs with their defaults, and Dagu refuses an
input that the file does not declare:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start series -- \
       msgid=20260101-topic-v1-0-0123456789ab@example.org \
       directory=~/linux copy_in=~/blktests \
       'machines=[{"machine":"blktests-block","find":"block","NVMET_TRTYPES":""}]'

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
     - Downloads the subprojects of a QEMU tree, configures the tree for
       its targets and builds it for a machine to run
       (:doc:`/tasks/qemu`).
   * - :src:`prep-qemu <engines/dagu/dags/prep-qemu.yaml>`
     - Builds the QEMU of the b4 prep branch that a QEMU tree has checked
       out, and has machines run that build.
   * - :src:`kernel-check <engines/dagu/dags/kernel-check.yaml>`
     - Runs each check of :doc:`/tasks/kernel` that has something to
       look at in a series.
   * - :src:`blktests-disk <engines/dagu/dags/blktests-disk.yaml>`
     - Makes the disk that the machines of the blktests and fio families
       are overlays of, from a distribution's image and your blktests
       tree, with the unit that runs a group (:doc:`/tasks/blktests`).
       The disk is 10G unless ``size`` says otherwise. When the ``fio``
       input names your fio tree, the disk gets that tree too, and when
       ``ebpf_syscall`` names your ebpf-syscall tree, the disk gets its
       monitors.
   * - :src:`suite-machine <engines/dagu/dags/suite-machine.yaml>`
     - Makes one machine of the blktests, fio, fstests or pynfs family
       for a tree, on an overlay of a suite's disk.
   * - :src:`knix-machine <engines/dagu/dags/knix-machine.yaml>`
     - Builds a NixOS system into the Nix store and makes one machine of
       a family for a tree. Only a host with Nix runs it
       (:doc:`/tasks/knix`).
   * - :src:`blktests <engines/dagu/dags/blktests.yaml>`
     - Starts a machine. When an earlier run was cut short, writes the
       records of what that run left and resumes it. Then runs groups or
       tests in the machine and writes their records.
   * - :src:`blktests-start <engines/dagu/dags/blktests-start.yaml>`
     - Runs one group or test of blktests in a machine, as the machine's
       unit. ``blktests`` runs it for each entry of ``group``
       (:ref:`engines-dagu-nodes`).
   * - :src:`blktests-requirements
       <engines/dagu/dags/blktests-requirements.yaml>`
     - Prints, for each group, the requirements that a machine does not
       meet, without running a test.
   * - :src:`blktests-requirements-group
       <engines/dagu/dags/blktests-requirements-group.yaml>`
     - Prints the tests of one group that a machine cannot run.
       ``blktests-requirements`` runs it for each entry of ``groups``
       (:ref:`engines-dagu-nodes`).
   * - :src:`family-remove <engines/dagu/dags/family-remove.yaml>`
     - Removes the machines of a family, the configuration that those
       machines share under ``~/.config/qemu/systemd``, and the disk of a
       distribution.
   * - :src:`disk-machine <engines/dagu/dags/disk-machine.yaml>`
     - Makes a machine of the disk family. The machine boots its
       distribution's kernel from its disk, as a bare-metal host does.
   * - :src:`kernel-install <engines/dagu/dags/kernel-install.yaml>`
     - Installs a tree's kernel in a machine of the disk family and
       starts the machine again on that kernel.
   * - :src:`fstests-disk <engines/dagu/dags/fstests-disk.yaml>`,
       :src:`fstests <engines/dagu/dags/fstests.yaml>`,
       :src:`fstests-start <engines/dagu/dags/fstests-start.yaml>`
     - The same three workflows for fstests: the fstests disk, a run of
       groups or tests that writes their records, and one group or test
       as a unit of the machine's service manager
       (:doc:`/tasks/fstests`).
   * - :src:`fstests-requirements
       <engines/dagu/dags/fstests-requirements.yaml>`
     - Prints, for each test of a group of fstests, the requirements that
       a machine does not meet, without running a test
       (:ref:`engines-dagu-nodes`).
   * - :src:`pynfs-disk <engines/dagu/dags/pynfs-disk.yaml>`
     - Makes the disk that the pynfs machines are overlays of, from a
       distribution's image and your pynfs tree (:doc:`/tasks/pynfs`).
   * - :src:`pynfs <engines/dagu/dags/pynfs.yaml>`
     - Starts a machine, runs pynfs against the NFS server of the
       machine's own guest, and writes the records.
   * - :src:`pynfs-start <engines/dagu/dags/pynfs-start.yaml>`
     - Runs every test of a version of pynfs, or one test, as a unit of
       the machine's service manager. ``pynfs`` runs it for each entry of
       ``group`` (:ref:`engines-dagu-nodes`).
   * - :src:`kernel-host <engines/dagu/dags/kernel-host.yaml>`
     - Builds a tree's kernel for this host, from the configuration of
       the kernel that the host runs (:doc:`/tasks/fio`).
   * - :src:`fio-host <engines/dagu/dags/fio-host.yaml>`
     - On a host booted into the kernel of a series or of its base, runs
       a fio job and writes each run to the records as a sample of the
       booted kernel's tree. Then names the kernel to boot next.
   * - :src:`fio-precondition <engines/dagu/dags/fio-precondition.yaml>`
     - Brings a device to its random write steady state with fio's
       SPRandom, as a run of its own before the samples of a fio job.
   * - :src:`nvme-format <engines/dagu/dags/nvme-format.yaml>`
     - Formats an NVMe namespace in a machine with one of its LBA
       formats, and stops the machine (:doc:`/tasks/nvme`).
   * - :src:`fio-jobs <engines/dagu/dags/fio-jobs.yaml>`
     - Runs ``fio-series`` for each of several fio jobs in turn, on the
       device in the state the runs before it left it
       (:doc:`/getting-started/nvme-passthrough`).
   * - :src:`kvcache-install <engines/dagu/dags/kvcache-install.yaml>`
     - Builds kvcache-bench and vLLM with Nix for the GPU of this host,
       and installs them for you with vLLM's units and configurations
       (:doc:`/tasks/kvcache`).
   * - :src:`kvcache <engines/dagu/dags/kvcache.yaml>`
     - Replays a preset of recorded agent sessions against vLLM under
       each of its configurations, a number of times, and writes the
       records of each replay.
   * - :src:`kvcache-pass <engines/dagu/dags/kvcache-pass.yaml>`
     - Replays a preset once under each configuration, as one pass of
       ``kvcache``.
   * - :src:`kvcache-sample <engines/dagu/dags/kvcache-sample.yaml>`
     - Replays a preset once against a server that starts with an empty
       cache, writes the record, and stops the server.
   * - :src:`fio-install <engines/dagu/dags/fio-install.yaml>`
     - Builds fio from your tree and installs it for you alone
       (:doc:`/tasks/fio`).
   * - :src:`fio <engines/dagu/dags/fio.yaml>`
     - Runs a fio job a number of times in a machine, or on this host,
       and writes the records of each run.
   * - :src:`fio-series <engines/dagu/dags/fio-series.yaml>`
     - Runs a fio job in turn on the machine of a series and on the
       machine of its base, and writes the records of each run
       (:ref:`fio-series`).
   * - :src:`fio-monitors <engines/dagu/dags/fio-monitors.yaml>`
     - Runs a fio job in a running machine with no monitor and with each
       monitor in turn, and writes the records of each run
       (:ref:`fio-monitors`). It runs ``fio-monitors-pass`` for each
       pass over the monitors.
   * - :src:`fio-sample-alone <engines/dagu/dags/fio-sample-alone.yaml>`
     - Starts a machine, runs a fio job once, writes the records of the
       run and stops the machine. Machines that take turns at one device
       use this workflow.
   * - :src:`fio-perf <engines/dagu/dags/fio-perf.yaml>`
     - Starts a machine, runs a fio job once under ``perf record`` and
       stops the machine. ``fio-jobs`` runs it on both machines after a
       job's samples (:doc:`/tasks/fio`).
   * - :src:`series <engines/dagu/dags/series.yaml>`
     - Applies a series posted to a list, builds the series and its
       base, and checks both. Then runs each machine's group on both
       kernels at once, and runs again each test that changed verdict.
   * - :src:`prep <engines/dagu/dags/prep.yaml>`
     - Does the same as ``series`` for the series of the b4 prep branch
       that a tree of yours has checked out, which no list has yet.
   * - :src:`prep-kernel <engines/dagu/dags/prep-kernel.yaml>`
     - Builds only the kernel of the b4 prep branch, and has machines
       boot that kernel.
   * - :src:`prep-fio <engines/dagu/dags/prep-fio.yaml>`
     - Builds the b4 prep branch's series and its base, makes the two fio
       machines that take an NVMe controller through VFIO in turn, and
       runs ``fio-jobs`` on them (:doc:`/getting-started/nvme-passthrough`).
   * - :src:`fio-limits <engines/dagu/dags/fio-limits.yaml>`
     - Builds the b4 prep branch's series and its base, makes two fio
       machines with the processors next to a device, and runs on them
       the jobs that find the most a device writes, in bytes and in
       writes a second (:doc:`/getting-started/nvme-passthrough`).
   * - :src:`fio-tree-machine <engines/dagu/dags/fio-tree-machine.yaml>`
     - Adds a worktree at a commit, builds its kernel and makes the fio
       machine that boots it. ``prep-fio`` and ``fio-limits`` run it
       for the series and for the base.
   * - :src:`lore <engines/dagu/dags/lore.yaml>`
     - Fetches from lore the series that change the files of a kernel
       profile's ``MAINTAINERS`` entry, and writes each series as a
       record (:doc:`/tasks/lorefetch`).
   * - :src:`records-commit <engines/dagu/dags/records-commit.yaml>`
     - Commits each record directory with changes.

``kernel-check`` runs three workflows, one for each kind of check:

- ``kernel-check-range`` for a check of commits.
- ``kernel-check-file`` for a check of one object or file.
- ``kernel-check-tree`` for a check of the whole tree.

Each of the three workflows runs three steps:

- :src:`tasks/kernel/found` asks whether the records hold the run of the
  check (:ref:`kernel-found`).
- :src:`tasks/systemd/run` runs the check as a unit
  (:doc:`/tasks/kernel`).
- :src:`tasks/kernel/record` writes the record of that run
  (:ref:`kernel-record`). The step runs for a check that failed too.

The last two steps run only where the records do not hold the run of
that check.

``series`` and ``prep`` each say what the series is and hand it to
``series-trees``. ``series-trees`` runs ``series-kernel`` once for each
compiler, to build and check the series and its base. It also runs
``series-machine`` once for each machine. ``series-machine`` makes the
two machines of the name and runs both at once. It then runs
``series-pass`` once for each time that the tests that changed verdict
run again.

``fio`` and ``fio-series`` run ``fio-sample`` for each run. With
``alone=true``, ``fio-series`` runs ``fio-sample-alone`` instead.
``fio-jobs`` runs ``fio-series`` and then ``fio-perf`` for each job.

.. _engines-dagu-nodes:

Steps in a machine
==================

Most steps run on the host. Dagu runs a step whose task runs in the
machine under test on a node of its inventory. These workflows have such
a step:

- ``blktests``, ``fstests`` and ``pynfs``, which run ``blktests-start``,
  ``fstests-start`` and ``pynfs-start`` on the node
- ``blktests-requirements``, which runs ``blktests-requirements-group``
  on the node
- ``fstests-requirements``, for :src:`tasks/fstests/requirements`
- ``kernel-install``, for :src:`tasks/kernel/install`
- ``nvme-format``, for :src:`tasks/nvme/format`
- ``fio-sample``, ``fio-perf`` and ``fio-precondition``, for the unit of
  :src:`tasks/fio/start` or :src:`tasks/fio/perf`. With
  ``machine=.host``, ``fio-sample`` and ``fio-precondition`` run that
  step on the host.

A workflow that runs one of these workflows needs the node too, as
``series`` does for each machine it makes.

Dagu sends the command line of such a step over :cmd:`ssh` to the node
and copies no file there. Each workflow selects the node by the label
``machine=NAME``, where NAME is the name of the machine.
For ``blktests-requirements``, the label is
``machine=blktests-requirements``. The step runs a task of the checkout.
A guest shares your home, so the guest has the checkout at the host's
path. Every workflow names the checkout in its ``working_dir``, and Dagu
runs the step on the node in that directory.

No workflow adds a machine to the inventory. Dagu keeps an inventory as
a JSON object. :cmd:`dagu` ``nodes import`` creates the inventory from a
file, and reads the file once. The inventory below gives each of its
nodes the user and the key of :ref:`guest-ssh`. With this inventory, Dagu
checks no host key, as :cmd:`ssh` checks none with
``~/.ssh/guests.conf``:

.. code-block:: json
   :caption: ~/guests.json

   [
     {
       "name": "guests",
       "defaults": {
         "user": "root",
         "key": "~/.ssh/guests",
         "strict_host_key": false
       },
       "nodes": []
     }
   ]

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml nodes import ~/guests.json

``dagu nodes add`` adds one machine. ``--host`` takes the machine's vsock
number after ``vsock/``. :src:`tasks/qemu-system/machine` makes that
number from the machine's name. The number is the first seven
hexadecimal digits of the SHA-256 of the name, plus 3, so you can
compute the number before the machine is made:

.. code-block:: console
   :class: cmd-host

   $ printf %s blktests-nvme-tcp-series | sha256sum | cut --characters=1-7
   ed4798b
   $ dagu --config engines/dagu/config.yaml nodes add \
       blktests-nvme-tcp-series --host vsock/248805774 \
       --labels machine=blktests-nvme-tcp-series --no-test

248805774 is ``0xed4798b`` plus 3. Without ``--no-test``, ``dagu nodes
add`` first connects to the node, so the machine has to be running. To
list the node of a machine, and to test the connection to it once the
machine runs:

.. code-block:: console
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml nodes list \
       --labels machine=blktests-nvme-tcp-series
   $ dagu --config engines/dagu/config.yaml nodes test \
       blktests-nvme-tcp-series

Check a series
==============

``kernel-check`` takes two trees: the tree to check, and the tree whose
series says what to check. These are the same tree, except for a check
of a series' base, where the second tree is the series' tree:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start kernel-check -- \
       directory=~/linux series=~/linux range=v7.3.. past_ref=v7.3

``kernel-check`` lists what the series changes with ``sources`` and
``objects``. It then runs these checks:

- ``w1``, ``sparse``, ``smatch`` and ``coccicheck`` on each object.
- ``kernel-doc`` on each source file.
- ``headerdep`` and ``headercheck`` on each header.
- ``htmldocs`` on each directory of ``Documentation``.

A check of the whole tree runs where the series changes what that check
reads:

- ``checkkconfigsymbols`` and ``kconfig-sym-check`` for a ``Kconfig``
  file.
- ``refcheckdocs`` for ``Documentation``.
- ``testdocs`` for the documentation's tools.
- The self-test of ``MAINTAINERS`` for that file.
- The Rust checks for Rust code.

``clang-tidy`` and ``clang-analyzer`` run only under ``LLVM=1``. With
``range``, ``kernel-check`` also runs ``checkpatch`` and
``get_maintainer``, and runs ``check-uapi`` where a UAPI header changed.

``LLVM`` is an input of ``kernel`` and of ``kernel-check``. Their tasks
receive it as the kbuild variable of the same name. With ``LLVM=1``
after the ``--``, the workflows build and check with LLVM. Dagu gives
each step the value of the input, which is empty unless you set it. A
value of ``LLVM`` that the shell exported before it started Dagu does
not reach the step.

A check that fails does not stop the other checks. The findings of a
check are in its :term:`record <Record>`. The workflow succeeds when its
checks have run.

Posted series
=============

``series`` fetches every remote of your tree (:doc:`/tasks/git`). It
then adds two worktrees of the tree under ``~/.local/state/b4``, in a
directory named for the Message-ID:

- ``series``, where b4 applies the series (:doc:`/tasks/b4`).
- ``base``, at the commit that the series names as its base.

The workflow builds both worktrees with ``kernel`` and checks both with
``kernel-check``. The base is checked for what the series was checked
for. The workflow then makes the disk. Each entry of ``machines`` is an
object with three keys, all required:

- ``machine``, a name. The workflow makes the machines ``NAME-series``
  and ``NAME-base``, and runs the suite on the node of each
  (:ref:`engines-dagu-nodes`). No task reads a group or a transport from
  the name.
- ``find``, the group of blktests that both machines run at once.
- ``NVMET_TRTYPES``, the transports of the nvme tests as blktests reads
  them (:doc:`/tasks/blktests`). The workflow writes them to
  ``/etc/blktests/environment`` of both machines. An empty string runs
  all four.

For the nvme group on tcp alone, the entry is
``{"machine":"blktests-nvme-tcp","find":"nvme","NVMET_TRTYPES":"tcp"}``.

Before it builds the series' last commit, the workflow builds each
earlier commit in the same worktree. :cmd:`git` ``bisect`` may stop at
any of these commits, and the :term:`record <Record>` of each build is
stored under its own commit. The workflow then builds
and checks everything once more with LLVM, in two more worktrees,
``series-llvm`` and ``base-llvm``, because a build directory holds the
objects of one compiler only. ``clang-tidy`` and ``clang-analyzer`` run
only in these two worktrees. The machines boot the kernels that GCC
built, and a failure under LLVM does not stop any of the machines.

``pynfs_machines`` lists machines of the pynfs family. Each entry has
``machine`` and ``find``, where ``find`` is the version of NFS:
``{"machine":"pynfs-v41","find":"nfs4.1"}``. Both machines run ``all``.
The disk of these machines is made from ``pynfs_copy_in``
(:doc:`/tasks/pynfs`). ``fstests_machines`` and ``fstests_copy_in`` do
the same for fstests, where ``find`` is the section and both machines
run the group ``auto``: ``{"machine":"fstests-nfs-v42","find":"nfs_v42"}``.
Both machines get ``/etc/fstests/nfs_v42.config`` as their config
(:doc:`/tasks/fstests`).

The base's group does not run where the records already hold its run
on the same commit and ``.config``, with the same blktests, QEMU and
machine (:doc:`/tasks/blktests`). Many series share one base. However
the workflow ends, it commits the records written since it started.

A test may take its guest down. The group then stops, and the workflow
writes the records of what the group left. The workflow then runs the
group again from the next test, up to ``retries`` times, which defaults
to 2. A group that still has not run to its end fails the run.

Each test runs once on the base kernel and once on the series kernel,
which gives one sample per kernel. When both groups have finished,
``series-machine`` asks the records which tests changed verdict between
the base and the series (:doc:`/tasks/blktests`). A test changes verdict
when it fails on the base and passes on the series, or the reverse.
``series-machine`` runs those tests again on both kernels, ``confirm``
times, which defaults to 10. After each pass it writes the records and
commits them. With ``confirm=0``, no test runs again.

Then ``series-machine`` removes the two machines, with their disks and
what the guests left in their shares. By then the records hold what the
guests left. A run that failed keeps the two machines. Running the same
command line again resumes the group in them, and you can inspect the
machines.

Series of a b4 prep branch
==========================

``prep`` takes a series that no list has yet: the `b4`_ prep branch
that your tree has checked out. Its one required input is that tree. It
also takes the other inputs of ``series``:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start prep -- directory=~/linux

b4 says what the series is (:doc:`/tasks/b4`): its base, its first and
last commits, and the change-id. The change-id names the directory of
the worktrees under ``~/.local/state/b4``. The run then goes as a run of
``series`` does, on what the branch has committed. Your tree stays free
for other work while the run lasts. b4 reads no branch of a tree with
uncommitted changes, so commit or stash them before the run starts.
``prep`` writes the series to the records with the branch as its ref.
When you run ``prep`` again after an amend or a rebase, the worktrees
move to the new commits and :cmd:`make` builds what changed. A check of
a commit that the records already hold is skipped.

A branch that is not posted is yours alone. ``prep``, ``prep-kernel``
and ``fio`` therefore write their records but commit none of them in the
tree of records. With ``records_commit=true``, a run commits the records
it wrote, as ``series`` does for a series from a list.

Between two runs, ``prep-kernel`` builds the branch's last commit in
the series' worktree, and runs no check and no test. Each machine of
``machines`` boots that build from its next start
(:doc:`/tasks/qemu-system`). ``prep-kernel`` writes the branch as the
series in the records of the build, and in the records of a suite that
runs after the build:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start prep-kernel -- \
       directory=~/linux 'machines=["blktests-nvme-series"]'
   $ tasks/qemu-system/restart --machine blktests-nvme-series

``prep-kernel`` takes ``profile`` as ``prep`` does, with the same
default. Give both workflows the same profiles, or the build is
configured anew. ``prep-kernel`` writes the machine's file again, and
for that it also takes the ``distribution`` of the machine's disk. Both
workflows leave ``build/compile_commands.json`` in your tree for your
editor, from the build of the worktree (:doc:`/tasks/kernel`). ``prep``
leaves the file from the LLVM build, and ``prep-kernel`` leaves it from
the build that ``prep-kernel`` made. Where the LLVM build has Rust,
``prep`` also leaves ``build/rust-project.json`` in your tree.

``prep-qemu`` does the same for a b4 prep branch of a QEMU tree. It
builds the branch's last commit with ``qemu``, in a worktree of its own
named for the branch's change-id. Each machine of ``machines`` runs that
build from its next start:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start prep-qemu -- \
       directory=~/qemu 'machines=["blktests-nvme-series"]'
   $ tasks/qemu-system/restart --machine blktests-nvme-series

Install a kernel in a machine
=============================

``disk-machine`` makes a machine whose disk boots itself.
``kernel-install`` installs the kernel of a built tree in that machine
as the machine's distribution does, then starts the machine again
(:doc:`/tasks/qemu-system`). The install runs in the machine, on the
node with the label ``machine=disk-fedora`` in the example below
(:ref:`engines-dagu-nodes`). The tree is one in your home, such as the
worktree that ``kernel`` built:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start disk-machine -- \
       machine=disk-fedora distribution=fedora-45
   $ dagu --config engines/dagu/config.yaml start kernel-install -- \
       machine=disk-fedora directory=~/linux
   $ ssh disk-fedora uname --kernel-release

Where the distribution has a profile, build the tree with that profile
beside ``guest``. Fedora's auditd fails on a kernel built without
``fedora``. For UEFI in place of SeaBIOS, give ``disk-machine`` the UEFI
drop-in and build with the ``uefi`` profile:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start disk-machine -- \
       machine=disk-fedora distribution=fedora-45 \
       drop_in=tasks/qemu-system/files/drop-ins/20-uefi.conf
   $ dagu --config engines/dagu/config.yaml start kernel -- \
       directory=~/linux profile=guest+uefi+fedora

``prep-kernel`` uses ``kernel-install`` to install the branch's build in
each machine of the disk family among its ``machines``.
``family-remove`` removes the machines of a family again:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start family-remove -- \
       family=disk

Retries and reruns
==================

A step that fails stops the steps that depend on it, and the workflow
ends as failed. ``dagu retry`` runs the workflow again from the step
that failed, with the outputs of the earlier steps:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml retry --run-id ID series

``dagu start`` again runs every step. Each task then does only the work
that is left:

- :cmd:`make` builds what changed.
- A worktree that already exists stays.
- A check whose run the records hold is skipped.

Facts
=====

A task prints a fact as a ``name=value`` line among the lines of its
log. Dagu reads the outputs of a step from a file of its own.
:src:`engines/dagu/facts` connects the two. It runs the task, prints the
task's output, and hands Dagu the facts that the step names. A list is
every line of one name, together with the line that counts those lines:

.. code-block:: yaml
   :caption: engines/dagu/dags/kernel-check.yaml

   - id: kernel_objects
     run: >-
       engines/dagu/facts 'object[objects]' -- tasks/kernel/objects
       --directory ${series}
     outputs:
       - {name: objects, type: json}

A list whose count is missing, or does not match the length of the
list, fails the step. Without the count, an empty list and a list that
was not read whole look the same.

Dagu also gives a step each input of its workflow as an environment variable. A
task's inputs are its options, so a task assigns each variable before it reads
it. An input in capitals is a variable that a tool reads itself, as ``LLVM``
for :cmd:`make`. It reaches a tool that a step runs directly, and a step that
runs a task as a unit hands it on with ``--setenv``. A workflow that another
one runs gets these variables too.

.. _b4: https://b4.docs.kernel.org
.. _Dagu: https://github.com/dagucloud/dagu
.. _fork: https://github.com/dagomez137/dagu
.. _Go: https://go.dev
