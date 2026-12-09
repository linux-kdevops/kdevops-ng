.. SPDX-License-Identifier: copyleft-next-0.3.1

=====
pynfs
=====

`pynfs`_ tests an NFSv4 server against the protocol. Its
``testserver.py`` sends requests to the server and checks each answer.
pynfs runs in a guest that boots the kernel under test
(:doc:`/getting-started/guest`). It tests the NFS server of that same
guest over loopback, so one machine per kernel tests that kernel's
``nfsd``.

Debian does not package pynfs, and pynfs has no release. The guest
therefore runs pynfs at the commit of your tree.

Disk
====

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ git clone https://github.com/linux-nfs/pynfs ~/src/pynfs
   $ tasks/libguestfs/install \
       --add ~/.local/state/machines/pynfs-debian-14-packages/work.qcow2 \
       --distribution debian-14 --profile pynfs
   $ tasks/libguestfs/pynfs \
       --add ~/.local/state/machines/pynfs-debian-14/work.qcow2 \
       --copy-in ~/src/pynfs
   $ tasks/libguestfs/pynfs-setup \
       --add ~/.local/state/machines/pynfs-debian-14/work.qcow2

The ``pynfs`` package profile holds what pynfs' README lists to build
pynfs, the distribution's NFS server, and ``xfsprogs``
(:doc:`libguestfs`).

:src:`tasks/libguestfs/pynfs` copies your tree into the disk and builds
it there with its ``setup.py``. pynfs runs from the tree it was built
in, so the built tree becomes root's ``~/.local/lib/pynfs``. The guest
mounts the disk's ``/root/.local/lib`` over ``~/.local/lib`` of your
home (:doc:`libguestfs`). The task writes the commit as
``~/.local/lib/pynfs/version`` and the commit's URL as ``url`` beside
it, so that a record can name them.

:src:`tasks/libguestfs/pynfs-setup` installs in the disk what a run
needs besides the suite (:doc:`libguestfs`): the units that run the
tests, the directory of the results, and these files:

``/etc/exports.d/pynfs.exports``
   One export, ``/export/pynfs``, with
   ``rw,insecure,no_root_squash,mountpoint``. The export takes
   ``insecure`` and ``no_root_squash`` because pynfs connects from a port
   above 1023 and makes its tree as root.

``/etc/nfs.conf.d/pynfs.conf``
   ``vers4.0=y``, which turns on NFSv4.0. A server may leave that minor
   version off, and the ``nfs4.0`` tests cover it.

``pynfs-mkfs.service`` and ``export-pynfs.mount``
   An XFS file system on the first namespace of the machine's NVMe
   controller. ``pynfs-mkfs.service`` makes the file system at each
   boot, and ``export-pynfs.mount`` mounts it at ``/export/pynfs``. The
   namespace is a new file at each start of the machine, so every run
   starts from an empty export.

Kernel
======

The ``pynfs`` kernel profile builds what the guest needs besides the
server under test: ``/proc/config.gz``, NVMe and XFS. The profile goes
with ``guest`` and with the profile of the entry under test:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/kernel/merge_config --directory ~/linux \
       --profile guest+pynfs+kernel-nfsd-sunrpc-and-lockd-servers

Machine
=======

A machine of the pynfs family runs the tests of one minor version,
which ``--version`` names to a task as ``nfs4.0`` or ``nfs4.1``. The
names ``pynfs-v40-...`` and ``pynfs-v41-...`` tell a reader the version,
and no task reads it from them. A machine's name is also its guest's
host name, and it contains no dot.
Add the pattern of these names to the other patterns that you give
:cmd:`ssh` (:ref:`guest-ssh`): ``Host ... pynfs-*``.

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start pynfs-disk -- \
       copy_in=~/src/pynfs
   $ dagu --config engines/dagu/config.yaml start suite-machine -- \
       machine=pynfs-v41-series family=pynfs disk=pynfs \
       directory=~/linux

pynfs takes no configuration file. Its flags are on the command line of
the unit that :src:`start <tasks/pynfs/start>` starts.

Run
===

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/pynfs/start --host pynfs-v41-series --version nfs4.1 \
       --group all
   $ tasks/pynfs/record --directory ~/linux --machine pynfs-v41-series \
       --shape HEX

With ``--group all``, :src:`start <tasks/pynfs/start>` starts the unit
``pynfs@4.1.service`` of the machine's service manager and waits for it,
as blktests' ``start`` does (:doc:`blktests`). The unit's file is in the
machine's disk. The unit runs the tests as root. When a run of the same
tests is still going in the machine, ``start`` waits for that run.

The unit first exports the file system. It then waits until the
server's grace period ends, which ``/proc/fs/nfsd/v4_end_grace`` shows.
Last, it runs this command from ``~/.local/lib/pynfs/nfs4.1``:

.. code-block:: console
   :caption: guest
   :class: cmd-guest

   # ./testserver.py --json=RESULTS/4.1.json --maketree --showomit \
       --uid=0 --gid=0 localhost:/export/pynfs all

``testserver.py`` exits 0 when it ran, whatever its tests found.
``start`` therefore fails only when the run did not happen.
:src:`is-active <tasks/pynfs/is-active>` says whether the machine that
``--host`` names runs a unit of pynfs. In the machine, as root, you run
either task with ``--host .host``.

``--group`` also takes the code of one test, such as ``EID4``. That test
then runs alone, in the unit ``pynfs-4.1@EID4.service``, and its files
are named ``4.1-EID4.json`` and so on. A test whose verdict on the
series differs from its verdict on the base is run again this way.

The run of :src:`testserver <tasks/pynfs/testserver>` has no record. The
task runs the tests by hand, as root in the machine. It runs the
commands of the unit in your terminal and starts no unit. The task does
not wait for the server's grace period, and fails while the grace period
lasts. ``testserver.py`` takes what follows ``--`` as its own arguments:

.. code-block:: console
   :class: cmd-guest

   $ tasks/pynfs/testserver --version nfs4.1 --group EID4

pynfs has no pass that reports a test's requirements without running the
test. Instead, a test asks the server, and ends as ``UNSUPPORTED`` when
the server lacks what the test covers. ``--showomit`` prints each test
that pynfs left out because a test it depends on did not pass, with that
reason. Both ``UNSUPPORTED`` tests and left-out tests are written to the
records as skips. A test that ``all`` does not ask for appears in no
output.

The results go to ``/var/lib/pynfs/KERNELRELEASE/results`` in the
machine, which is RESULTS in the command above. The host has them under
``~/.local/state/qemu-system/NAME/pynfs/KERNELRELEASE/results``. Beside
them is ``machine/``, whose file ``kernel`` names the build that ran, as
in blktests' results (:doc:`blktests`). The results are these files:

- ``4.1.json``, which ``testserver.py`` wrote;
- ``4.1.stdout`` and ``4.1.stderr``, what ``testserver.py`` printed;
- ``4.1.done``, what the machine's service manager shows of the unit
  once the unit ended: its command line, its timestamps and its exit
  status.

Tests without the ``all`` flag
==============================

``all`` is a flag that a test either carries or not. ``testserver.py``
runs the tests that carry the flags it is given. ``--showcodesflags``
lists each test's flags.

At commit ``e315fb8`` of pynfs, 88 of the 689 tests in ``nfs4.0`` and
68 of the 266 tests in ``nfs4.1`` lack the ``all`` flag. No run of
kdevops-ng asks for these tests yet:

.. list-table::
   :header-rows: 1
   :widths: 60 20 20

   * - Flags
     - nfs4.0
     - nfs4.1
   * - ``delegations``, ``writedelegations``
     - 32
     -
   * - ``fslocations``
     - 13
     -
   * - ``reboot``
     - 8
     - 11
   * - ``ganesha``
     - 21
     - 8
   * - ``flex``, ``pnfs``, ``block``
     -
     - 39
   * - The others: ``fairlocks``, ``spoof``, ``special``, ``gss``,
       ``courteous``, ``destroy_session`` and those with no flag but
       ``everything``
     - 14
     - 10

A test with several of these flags is counted once, in the first row
that names one of them. The requirements of each flag's tests, and
which of those requirements the guest can meet, are not worked out yet.

Records
=======

:src:`record <tasks/pynfs/record>` writes a record for each test with
kresults' :cmd:`krecord` ``pynfs``, as ``pynfs/nfs4.1/CODE.json`` under
the commit (:doc:`/records`). It prints ``filed=yes``, or ``filed=no``
when no run has ended.

A test's verdict is the word that ``testserver.py`` printed for the
test:

- ``PASS``;
- ``FAILURE``;
- ``UNSUPPORTED`` or ``OMIT``, both of which are skips;
- ``WARNING``, a pass whose record keeps the warning.

pynfs gives no test a time of its own. A record therefore carries the
time its run started, with the seconds that the test took.

``--shape`` takes the shape that :src:`shape <tasks/qemu-system/shape>`
prints for the family. With it, ``record`` also writes the version's
whole run as ``pynfs/nfs4.1.json``.

:src:`baseline <tasks/pynfs/baseline>` asks the records whether they
already hold a tree's run of a version, as blktests' ``baseline`` does
for a group (:doc:`blktests`). :src:`turned <tasks/pynfs/turned>` asks
the records which tests changed verdict between a series' tree and its
base:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/pynfs/version \
       --add ~/.local/state/machines/pynfs-debian-14/work.qcow2
   version=pynfs-0.5-4-ge315fb80532a
   $ tasks/pynfs/baseline --directory ~/linux-base --find nfs4.1 \
       --shape HEX --pynfs pynfs-0.5-4-ge315fb80532a \
       --qemu /usr/bin/qemu-system-x86_64
   found=no
   $ tasks/pynfs/turned --directory ~/linux --turned nfs4.1
   tests=0

``--find`` and ``--turned`` take the version. ``--pynfs`` is the build of
pynfs in the disk, which :src:`version <tasks/pynfs/version>` prints.

The ``pynfs`` workflow starts the machine, runs pynfs in it, and writes
the records. Dagu runs ``start`` on the machine's node of its inventory
(:ref:`engines-dagu-nodes`):

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start pynfs -- \
       machine=pynfs-v41-series directory=~/linux shape=HEX \
       find=nfs4.1 'group=["all"]'

``find`` is the version whose tests the machine runs.

For a series posted on a mailing list, the ``series`` workflow takes
``pynfs_machines``, each machine with its version as ``find``. It builds
the series and its base, and runs pynfs in a machine for each kernel.
The base's machine runs pynfs only when the records do not hold the
base's run yet. The workflow then runs each test that changed verdict
again on both machines:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start series -- \
       msgid=20260101-topic-v1-0-0123456789ab@example.org \
       directory=~/linux \
       profile=guest+pynfs+kernel-nfsd-sunrpc-and-lockd-servers \
       pynfs_copy_in=~/src/pynfs \
       'pynfs_machines=[{"machine":"pynfs-v40","find":"nfs4.0"},{"machine":"pynfs-v41","find":"nfs4.1"}]'

.. _pynfs: https://github.com/linux-nfs/pynfs
