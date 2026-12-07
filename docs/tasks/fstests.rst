.. SPDX-License-Identifier: copyleft-next-0.3.1

=======
fstests
=======

`fstests`_ tests a file system with its ``check`` command. fstests runs
in a guest that boots the kernel under test
(:doc:`/getting-started/guest`). It runs as root, because it makes file
systems and mounts them.

kdevops-ng builds fstests from your tree in the guest's disk and
installs it as root's ``~/.local/lib/xfstests`` in the disk.
``xfstests`` is the name that fstests' own install uses. The guest
mounts the disk's ``/root/.local/lib`` over ``~/.local/lib`` of your
home (:doc:`libguestfs`).

The sections on this page cover NFS. The guest's own NFS server exports
two file systems, and the guest mounts them over loopback. One machine
per kernel therefore tests both the NFS client and ``nfsd``.

Disk
====

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fstests-disk -- \
       copy_in=~/src/fstests

The workflow installs the ``fstests`` and ``nfs`` package profiles
(:doc:`libguestfs`) and then runs :src:`tasks/libguestfs/fstests`. The
task copies your tree into the disk, builds it there with the guest's
own compiler, and installs it. It writes the commit as
``~/.local/lib/xfstests/version`` and the commit's URL as ``url`` beside
it, so that a record can name them. It also makes the users ``fsgqa``
and ``fsgqa2``, which tests run as.

The ``fstests`` package profile holds:

- the packages that fstests' README lists;
- two packages that fstests' ``configure`` requires and the README
  leaves out: the XFS headers and ``pkg-config``;
- four tools that a test asks for by name: ``fsverity``, ``duperemove``,
  ``accton`` and, in the ``nfs`` profile, ``nfs4_setfacl``.

For NFS, the task also gives the guest
``/etc/exports.d/fstests.exports``. The file exports ``/export/test``
and ``/export/scratch`` with ``rw,insecure,no_root_squash``. The task
also installs units that make an XFS file system for each export at
every boot. Each file system is on a namespace that is a new file of
20G at each start of the machine.

Kernel
======

Three kernel profiles go with ``guest``:

- ``fstests``, the kernel options that the tests require;
- ``fstests-nfs``, the two fragments that an NFS server guest needs in
  addition;
- the profile of the entry under test.

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/kernel/merge_config --directory ~/linux --profile \
       guest+fstests+fstests-nfs+kernel-nfsd-sunrpc-and-lockd-servers

Machine and section
===================

A section is a file of :src:`tasks/fstests/files/sections`: ``nfs_v3``,
``nfs_v40``, ``nfs_v41`` or ``nfs_v42``. Each section is the lines of
the file ``nfs``, which every NFS section shares, followed by the mount
options of its NFS version. A machine runs one section, which
``--section`` names to a task. No task reads the section from the
machine's name.

Before each run, :src:`start <tasks/fstests/start>` writes
``local.config`` beside the run's results. The file holds the one
section of the run:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start suite-machine -- \
       machine=fstests-nfs-v42-series family=fstests disk=fstests \
       directory=~/linux
   $ cat ~/linux/build/logs/fstests-start/fstests-nfs-v42-series/local.config
   [nfs_v42]
   FSTYP=nfs
   TEST_DEV=localhost:/export/test
   TEST_DIR=/media/test
   SCRATCH_DEV=localhost:/export/scratch
   SCRATCH_MNT=/media/scratch
   TEST_FS_MOUNT_OPTS="-o vers=4.2"
   MOUNT_OPTIONS="-o vers=4.2"

Each machine runs only one section, so ``check`` takes no ``-s``. Its
command line is then the whole of what ran. Its report names the section
that each test ran in.

Test requirements
=================

A test checks what it requires of the system in its first lines, with
the ``_require_*`` helpers and ``_notrun``. Only then does the test do
its work.

Upstream fstests has no ``REQUIRE_ONLY`` option. The fstests tree used
here is upstream's ``master`` with one commit on top that adds it. With
``REQUIRE_ONLY=yes``, that fstests stops each test after the last of its
requirement lines and skips the test with the reason ``requirements
met``. A test that the guest cannot run skips with its own reason.

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/fstests/requirements --directory ~/linux \
       --host fstests-nfs-v42-series --section nfs_v42 --group auto
   skip=generic/001 requirements met
   skip=generic/003 atime related mount options have no effect on nfs
   ...
   met=321
   skips=479

:src:`requirements <tasks/fstests/requirements>` runs ``check`` with
``REQUIRE_ONLY=yes`` in the guest. It prints each test's reason from the
``.notrun`` file that ``check`` wrote under
``build/logs/fstests-requirements/NAME/`` of the tree. This way, the 800
tests of the ``auto`` group take 2 min 31 s on NFSv4.2.

Most of the 479 skipped tests give a reason specific to NFS, such as
``disk quotas not supported by this filesystem type: nfs``. A reason
that names a tool or the kernel points to something to fix, in the
disk's package profile or in the kernel profile. On v7.4-rc3, two such
reasons are left: ``kernel doesn't support renameat2 syscall`` (6
tests) and ``Require fcntl setdeleg support`` (2 tests).

Some tests make a check inside a function that they call later. That
check comes after the line where the pass stops, so it shows only in a
real run.

Run and records
===============

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/fstests/start --directory ~/linux \
       --host fstests-nfs-v42-series --section nfs_v42 --group auto
   $ tasks/fstests/start --directory ~/linux \
       --host fstests-nfs-v42-series --section nfs_v42 \
       --group generic/001
   $ tasks/fstests/record --directory ~/linux \
       --machine fstests-nfs-v42-series --shape HEX

:src:`start <tasks/fstests/start>` runs either a group, as ``check -R
xunit -g auto``, or a single test, as ``check -R xunit generic/001``. It
runs ``check`` in one unit of the guest's service manager, as root with
root's capabilities. When a run of the same group or test is still going
in the guest, ``start`` joins it. In the guest, as root, you run the same
command line with ``--host .host`` (:doc:`blktests`).

``check`` exits 1 when a test failed. The unit counts that exit status
as a run that happened. The results go to
``build/logs/fstests-start/NAME/`` of the tree, in a directory named for
the group or test that ran. Beside that directory is ``machine/``, whose
file ``kernel`` names the build that ran. blktests' results are laid
out the same way (:doc:`blktests`).

:src:`record <tasks/fstests/record>` writes a record for each test of a
report with kresults' :cmd:`krecord` ``fstests``. The record of
``generic/001`` is written as ``fstests/nfs_v42/generic/001.json`` under
the commit (:doc:`/records`). The record of a skipped test keeps the
skip's reason. The record of a failed test keeps the failure's message
and the difference from the expected output.

fstests gives the run a time, but no test. A record therefore carries
the time its run started, with the seconds that the test took.

With the shape given by ``--shape``, ``record`` also writes a record of
the group's whole run as ``fstests/nfs_v42.json``.
:src:`baseline <tasks/fstests/baseline>` asks the records for that run
before a base runs again. :src:`turned <tasks/fstests/turned>` names the
tests that changed verdict between the base and the series. Both take
the section, as ``--find`` and ``--turned``. ``baseline`` also takes
the build of fstests in the disk, which :src:`version
<tasks/fstests/version>` prints. blktests' tasks do the same
(:doc:`blktests`).

The ``fstests`` workflow starts a machine, runs fstests in it, and
writes the records. The ``series`` workflow takes ``fstests_machines``
next to the machine lists of the other families (:doc:`/engines/dagu`):

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fstests -- \
       machine=fstests-nfs-v42-series directory=~/linux shape=HEX \
       find=nfs_v42 'group=["generic/001"]'

``find`` is the section that the machine runs.

.. _fstests: https://git.kernel.org/pub/scm/fs/xfs/xfstests-dev.git/about/
