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

The workflow then runs :src:`tasks/libguestfs/fstests-setup`, which
installs in the disk what a run needs besides the suite
(:doc:`libguestfs`). For NFS, the task gives the guest
``/etc/exports.d/fstests.exports``, which exports ``/export/test`` and
``/export/scratch`` with ``rw,insecure,no_root_squash,mountpoint``. Its
units make an XFS file system for each export at every boot. Each of the
two file systems is on a namespace that is a new file of 20G
at each start of the machine.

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
``nfs_v40``, ``nfs_v41`` or ``nfs_v42``. Each file is a whole config of
fstests, and the files differ in the mount options of their NFS version.
The disk holds each section as ``/etc/fstests/SECTION.config``:

.. literalinclude:: ../../tasks/fstests/files/sections/nfs_v42
   :language: ini
   :caption: /etc/fstests/nfs_v42.config
   :start-at: [nfs_v42]

``/etc/fstests/environment`` in a machine names the config of the
machine's section in fstests' ``HOST_OPTIONS`` variable. No task that
runs fstests takes a section as an option, and none reads the section
from the machine's name. A machine without the file runs nothing. The
``suite-machine`` workflow writes the file from its ``HOST_OPTIONS``
input, with :src:`tasks/libguestfs/write`:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start suite-machine -- \
       machine=fstests-nfs-v42-series family=fstests disk=fstests \
       directory=~/linux HOST_OPTIONS=/etc/fstests/nfs_v42.config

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
   :caption: guest
   :class: cmd-guest

   $ tasks/fstests/requirements --group auto
   skip=generic/001 requirements met
   skip=generic/003 atime related mount options have no effect on nfs
   ...
   met=321
   skips=479

:src:`requirements <tasks/fstests/requirements>` runs ``check`` with
``REQUIRE_ONLY=yes`` on the machine's section, as root in the machine.
It prints each test's reason from the ``.notrun`` file that ``check``
wrote, and keeps no result. This way, the 800 tests of the ``auto``
group take 2 min 31 s on NFSv4.2.

The ``fstests-requirements`` workflow starts a machine and runs the task
on the machine's node of Dagu's inventory (:ref:`engines-dagu-nodes`):

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fstests-requirements -- \
       machine=fstests-nfs-v42-series group=auto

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

   $ tasks/fstests/start --host fstests-nfs-v42-series --group auto
   $ tasks/fstests/start --host fstests-nfs-v42-series --group generic/001
   $ tasks/fstests/record --directory ~/linux \
       --machine fstests-nfs-v42-series --shape HEX

:src:`start <tasks/fstests/start>` starts a unit of the machine's
service manager and waits for it, as blktests' ``start`` does
(:doc:`blktests`). The unit's file is in the machine's disk. The unit
runs ``check`` as root:

- ``fstests-group@auto.service`` runs a group, as ``check -R xunit -g
  auto``.
- ``fstests-test@generic-001.service`` runs a single test, as ``check -R
  xunit generic/001``. The unit's name has a dash in place of the slash
  of the test's name.

When a run of the same group or test is still going in the machine,
``start`` waits for that run. In the machine, as root, you run the same
command line with ``--host .host``. :src:`is-active
<tasks/fstests/is-active>` says whether the machine that ``--host``
names runs one of these units.

``check`` exits 1 when a test failed. The unit counts that exit status
as a run that happened, so ``start`` succeeds when the group or the test
ran, whatever the tests found. ``check`` also exits 1 for a config it
cannot use. It then counts no tests in ``check.log``, and the unit
fails.

The run of :src:`check <tasks/fstests/check>` has no record. The task
runs a group or a test by hand, as root in the machine. It runs the
commands of the unit in your terminal and starts no unit:

.. code-block:: console
   :class: cmd-guest

   $ tasks/fstests/check --group generic/001

The results go to ``/var/lib/fstests/KERNELRELEASE/results`` in the
machine, in a directory named for the group or test that ran. The host
has them under
``~/.local/state/qemu-system/NAME/fstests/KERNELRELEASE/results``.
Beside that directory is ``machine/``, whose file ``kernel`` names the
build that ran. blktests' results are laid out the same way
(:doc:`blktests`).

:src:`record <tasks/fstests/record>` writes a record for each test of a
report with kresults' :cmd:`krecord` ``fstests``. The record of
``generic/001`` is written as ``fstests/nfs_v42/generic/001.json`` under
the commit (:doc:`/records`). The record of a skipped test keeps the
skip's reason. The record of a failed test keeps the failure's message
and the difference from the expected output. The task prints
``filed=yes``, or ``filed=no`` when no run has ended in the machine.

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
writes the records. Dagu runs ``start`` on the machine's node of its
inventory (:ref:`engines-dagu-nodes`). The ``series``
workflow takes ``fstests_machines`` next to the machine lists of the
other families (:doc:`/engines/dagu`):

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fstests -- \
       machine=fstests-nfs-v42-series directory=~/linux shape=HEX \
       find=nfs_v42 'group=["generic/001"]'

``find`` is the section that the machine runs. The workflow looks up
the machine's runs in the records by that section.

.. _fstests: https://git.kernel.org/pub/scm/fs/xfs/xfstests-dev.git/about/
