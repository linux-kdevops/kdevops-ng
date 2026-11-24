.. SPDX-License-Identifier: copyleft-next-0.3.1

=======
fstests
=======

`fstests`_ tests a file system through its ``check``. It runs in a
guest that boots the kernel under test (:doc:`/getting-started/guest`),
with fstests in its disk, built from your tree. The sections here are
of NFS: the guest mounts two file systems its own NFS server exports,
over loopback, so one machine a kernel tests both the client and
``nfsd``.

The disk
========

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fstests-disk -- \
       copy_in=~/src/fstests

The workflow installs the ``fstests`` and ``nfs`` package profiles
(:doc:`libguestfs`) and runs :src:`tasks/libguestfs/fstests`, which
copies your tree into the disk, builds it and installs it under
``/usr/lib``, where fstests names itself ``xfstests``. The task writes
the commit as ``/usr/lib/fstests/version`` and where it can be read as
``/usr/lib/fstests/url``, for a record to name, and makes the users
``fsgqa`` and ``fsgqa2`` that tests run as.

The ``fstests`` profile is what fstests' README lists, with what its
``configure`` stops without and the README leaves out, the XFS headers
and ``pkg-config``, and four tools a test asks for by name:
``fsverity``, ``duperemove``, ``accton`` and, in the ``nfs`` profile,
``nfs4_setfacl``.

For NFS the task also gives the guest ``/etc/exports.d/fstests.exports``,
with ``/export/test`` and ``/export/scratch`` exported
``rw,insecure,no_root_squash``, and units that make an XFS file system
for each at every boot, on a namespace that is a new file of 20G at
each start of the machine.

The kernel
==========

Three profiles go with ``guest``: ``fstests``, what the tests ask of a
kernel, ``fstests-nfs``, the two things a guest that exports needs
beside, and the profile of the entry under test:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/kernel/merge_config --directory ~/linux --profile \
       guest+fstests+fstests-nfs+kernel-nfsd-sunrpc-and-lockd-servers

The machine and its section
===========================

A machine is named for the section it runs, ``fstests-SECTION-...``,
and a section is a file of :src:`tasks/fstests/files/sections`:
``nfs-v3``, ``nfs-v40``, ``nfs-v41`` and ``nfs-v42``, each the lines of
``nfs`` and the mount options of its version.
:src:`tasks/fstests/config` writes the machine's ``local.config`` from
them, with that one section, named as fstests names one, ``nfs_v42``:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fstests-machine -- \
       machine=fstests-nfs-v42-series directory=~/linux
   $ cat ~/.local/state/qemu-system/fstests-nfs-v42-series/fstests/local.config
   [nfs_v42]
   FSTYP=nfs
   TEST_DEV=localhost:/export/test
   TEST_DIR=/media/test
   SCRATCH_DEV=localhost:/export/scratch
   SCRATCH_MNT=/media/scratch
   TEST_FS_MOUNT_OPTS="-o vers=4.2"
   MOUNT_OPTIONS="-o vers=4.2"

One section a machine keeps ``check``'s line whole: it takes no ``-s``,
and its report says which section each test ran in.

What a test requires
====================

A test checks what it needs of the system in its first lines, with
``_require_*`` helpers and ``_notrun``, and only then does its work.
With ``REQUIRE_ONLY=yes``, a fstests that has that patch stops each
test past the last of those lines and skips it with ``requirements
met``; a test the guest cannot run skips with its own reason. Upstream
fstests has no such option: the tree here is its ``master`` with one
commit on top.

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/fstests/requirements --machine fstests-nfs-v42-series --group auto
   skip=generic/001 requirements met
   skip=generic/003 atime related mount options have no effect on nfs
   ...
   met=321
   skips=479

:src:`requirements <tasks/fstests/requirements>` runs the guest's unit
``fstests-requirements@auto.service`` and prints each test's reason
from the ``.notrun`` file ``check`` wrote. The 800 tests of ``auto``
take 2 min 31 s this way on NFSv4.2. Most of the 479 are NFS' own, as
``disk quotas not supported by this filesystem type: nfs``. A reason
that names a tool or the kernel is one to fix, in the disk's profile or
the kernel's: on v7.4-rc3 two are left, ``kernel doesn't support
renameat2 syscall`` (6 tests) and ``Require fcntl setdeleg support``
(2). A check a test makes inside a function it calls later is past the
line the pass stops at, and shows only in a real run.

The run and its records
=======================

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/fstests/start --machine fstests-nfs-v42-series --group auto
   $ tasks/fstests/start --machine fstests-nfs-v42-series --group generic/001
   $ tasks/fstests/record --directory ~/linux \
       --machine fstests-nfs-v42-series --shape HEX

:src:`start <tasks/fstests/start>` runs a group as the guest's unit
``fstests-group@auto.service``, ``check -R xunit -g auto``, and a test
as ``fstests@generic-001.service``. ``check`` exits 1 where a test
failed, which is a run that happened. The results lie in the machine's
share, under the kernel's release and the first twelve digits of the
SHA-256 of its ``.config``, in a directory named for what ran.

:src:`record <tasks/fstests/record>` files each test of a report with
kresults' :cmd:`krecord` ``fstests``, as
``fstests/nfs_v42/generic/001.json`` under the commit (:doc:`/records`).
A skip keeps its reason and a failure its message and the difference
from the expected output. fstests dates the run and no test, so a
record has the time its run started, with the test's own seconds.
``--shape`` files a group's whole run as ``fstests/nfs_v42.json``, which
:src:`baseline <tasks/fstests/baseline>` asks for before a base runs
again, and :src:`turned <tasks/fstests/turned>` names the tests a
series turned, as blktests' tasks do (:doc:`blktests`).

The ``fstests`` workflow starts a machine, runs and files, and
``series`` takes ``fstests_machines`` beside the other families'
(:doc:`/engines/dagu`):

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fstests -- \
       machine=fstests-nfs-v42-series directory=~/linux shape=HEX \
       'group=["generic/001"]'

.. _fstests: https://git.kernel.org/pub/scm/fs/xfs/xfstests-dev.git/about/
