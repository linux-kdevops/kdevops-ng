.. SPDX-License-Identifier: copyleft-next-0.3.1

=====
pynfs
=====

`pynfs`_ tests an NFSv4 server against the protocol: its
``testserver.py`` sends the server requests and checks each answer. It
runs in a guest that boots the kernel under test
(:doc:`/getting-started/guest`), against the NFS server of that same
guest, over loopback, so one machine per kernel tests its ``nfsd``.

Debian does not package pynfs, and it has no release: the guest runs
the commit of your tree.

Disk
====

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ git clone https://github.com/linux-nfs/pynfs ~/src/pynfs
   $ tasks/libguestfs/install \
       --directory ~/.local/state/machines/pynfs-debian-14-packages \
       --distribution debian-14 --profile pynfs
   $ tasks/libguestfs/pynfs \
       --directory ~/.local/state/machines/pynfs-debian-14 \
       --copy-in ~/src/pynfs

The ``pynfs`` profile holds what pynfs' README lists to build it, the
distribution's NFS server, and ``xfsprogs`` (:doc:`libguestfs`).
:src:`tasks/libguestfs/pynfs` copies your tree into the disk and builds
it there with its ``setup.py``, as root's ``~/.local/lib/pynfs``, which
the guest mounts over your home's ``~/.local/lib`` (:doc:`libguestfs`):
pynfs runs from the tree it was built in. The task writes the commit as
``~/.local/lib/pynfs/version`` and the commit's URL as ``url`` beside
it, for a record to name. It also gives the guest:

``/etc/exports.d/pynfs.exports``
   One export, ``/export/pynfs``, with ``rw,insecure,no_root_squash``:
   pynfs connects from a port above 1023 and makes its tree as root.

``/etc/nfs.conf.d/pynfs.conf``
   ``vers4.0=y``, which a server may leave off and ``nfs4.0`` tests.

``pynfs-mkfs.service`` and ``export-pynfs.mount``
   An XFS file system on the first namespace of the machine's NVMe
   controller, made at each boot and mounted at ``/export/pynfs``. The
   namespace is a new file at each start of the machine, so every run
   starts from an empty export.

Kernel
======

The ``pynfs`` kernel profile builds what the guest needs beside the
server under test: ``/proc/config.gz``, NVMe and XFS. It goes with
``guest`` and the profile of the entry under test:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/kernel/merge_config --directory ~/linux \
       --profile guest+pynfs+kernel-nfsd-sunrpc-and-lockd-servers

Machine
=======

A machine of the family is named ``pynfs-v40-...`` or ``pynfs-v41-...``,
for the minor version whose tests it runs. A machine's name is its
guest's host name, and takes no dot. Give :cmd:`ssh` the name's
pattern beside the other patterns (:ref:`guest-ssh`): ``Host ...
pynfs-*``.

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start pynfs-disk -- \
       copy_in=~/src/pynfs
   $ dagu --config engines/dagu/config.yaml start pynfs-machine -- \
       machine=pynfs-v41-series directory=~/linux

pynfs takes no configuration file: its flags are on the command line
:src:`start <tasks/pynfs/start>` runs.

Run
===

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/pynfs/start --directory ~/linux --machine pynfs-v41-series \
       --group all
   $ tasks/pynfs/record --directory ~/linux --machine pynfs-v41-series \
       --shape HEX

With ``--group all``, :src:`start <tasks/pynfs/start>` runs the tests
as one unit of the guest's service manager, as root, and returns when
it is done; a run of them still going there is joined. The unit exports
the file system, waits until the server's grace period ends, which
``/proc/fs/nfsd/v4_end_grace`` says, and runs, from
``~/.local/lib/pynfs/nfs4.1``:

.. code-block:: console
   :caption: guest

   # ./testserver.py --json=RESULTS/4.1.json --maketree --showomit \
       --uid=0 --gid=0 localhost:/export/pynfs all deleg xattr

``nfs4.0`` takes ``all`` alone: ``deleg`` and ``xattr`` name tests of
``nfs4.1`` that its ``all`` leaves out. ``testserver.py`` exits 0 where
it ran, whatever its tests found, so ``start`` fails only where the run
did not happen. :src:`is-active <tasks/pynfs/is-active>` says whether
the unit is running.

``--group`` also takes the code of one test, as ``EID4``, which runs
alone and leaves its files as ``4.1-EID4.json`` and so on: a test whose
verdict differs from the base's verdict is run again that way.

pynfs has no pass that reports a test's requirements without running it: a
test asks the server and ends as ``UNSUPPORTED`` where the server lacks
what it tests. ``--showomit`` prints each test pynfs left out since one
it depends on did not pass, with that reason, and both are filed as
skips. A test that ``all`` does not ask for is in no output.

The results go to ``build/logs/pynfs-start/NAME/`` of the tree, as
RESULTS above, beside ``machine/``, whose ``kernel`` names the build
that ran, as in blktests' results (:doc:`blktests`): ``4.1.json``, what
``testserver.py`` wrote, ``4.1.stdout`` and ``4.1.stderr``, what it
printed, and ``4.1.done``, what the guest's service manager shows of the
unit once it ended, with its command line, its timestamps and its exit
status.

Tests without the ``all`` flag
==============================

``all`` is a flag a test carries or not, and ``testserver.py`` runs the
tests of the flags it is given. ``--showcodesflags`` lists each test's
flags.
At the commit ``e315fb8`` of pynfs, the tests without ``all`` are 88 of
689 in ``nfs4.0`` and 68 of 266 in ``nfs4.1``, and no run here asks for
them yet:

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
which of them the guest can meet, are not worked out yet.

Records
=======

:src:`record <tasks/pynfs/record>` files each test with kresults'
:cmd:`krecord` ``pynfs``, as ``pynfs/nfs4.1/CODE.json`` under the commit
(:doc:`/records`), and prints ``filed=yes``, or ``filed=no`` where no
run has ended. A test's verdict is the word ``testserver.py`` printed
of it: ``PASS``, ``FAILURE``, ``UNSUPPORTED`` or ``OMIT``, both skips,
or ``WARNING``, a pass that keeps the warning. pynfs dates no test, so
a record has the time its run started, with the test's own seconds.
``--shape`` is the shape :src:`shape <tasks/qemu-system/shape>` prints
for the family, and files the version's whole run as
``pynfs/nfs4.1.json``.

:src:`baseline <tasks/pynfs/baseline>` asks the records whether a tree's
run of a version is there already, as blktests' ``baseline`` does for a
group (:doc:`blktests`), and :src:`turned <tasks/pynfs/turned>` which tests a
series' tree turned against its base:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/pynfs/baseline --directory ~/linux-base \
       --machine pynfs-v41-base --shape HEX --copy-in ~/src/pynfs \
       --qemu /usr/bin/qemu-system-x86_64
   found=no
   $ tasks/pynfs/turned --directory ~/linux --machine pynfs-v41-series
   tests=0

The ``pynfs`` workflow starts the machine, runs and files
(:doc:`/engines/dagu`):

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start pynfs -- \
       machine=pynfs-v41-series directory=~/linux shape=HEX

For a series posted on a list, ``series`` builds it and its base, runs
pynfs in a machine of each, the base's machine unless the records hold
its run, and runs each test that turned again on both, with
``pynfs_machines``:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start series -- \
       message_id=20260101-topic-v1-0-0123456789ab@example.org \
       directory=~/linux \
       profile=guest+pynfs+kernel-nfsd-sunrpc-and-lockd-servers \
       'pynfs_machines=["pynfs-v40","pynfs-v41"]' pynfs_copy_in=~/src/pynfs

.. _pynfs: https://github.com/linux-nfs/pynfs
