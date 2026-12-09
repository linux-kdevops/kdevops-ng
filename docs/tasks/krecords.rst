.. SPDX-License-Identifier: copyleft-next-0.3.1

========
krecords
========

The records of :doc:`/records` are a Git repository. :src:`run
<tasks/krecords/run>` writes the record of a task that ran as a unit
(`Record of a unit`_). Two more :term:`tasks <Task>` commit the records,
each record directory in a commit of its own. Neither of the two pushes. You
push the repository yourself, to wherever you publish the records. No task
takes the repository's place: it is where :cmd:`krecord` writes
(:doc:`/records`).

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/krecords/changed --since 0
   changed=linux/v7.4/v7.4-rc3-230-g4405c18c95d2
   changed=linux/2026/11/20/20261119-bug-nvme-mpath-set-live-srcu-v6-0-da85b18b274b@linux.dev
   $ tasks/krecords/commit --path linux/v7.4/v7.4-rc3-230-g4405c18c95d2 \
       --ran "blktests nvme"
   committed=0123456789abcdef0123456789abcdef01234567

:src:`changed <tasks/krecords/changed>` lists the record directories that
hold a file changed, and not committed, at ``--since`` or later. The list
puts each base, and each commit that is not part of a series, before the
series. ``--since`` takes seconds since the epoch, or a time as a record
writes one, as ``2026-11-10T09:12:03Z``. A workflow step notes the time before
it writes its records, and runs ``changed`` with that time afterwards. The
step then commits the records that it wrote. It does not commit the records
that another step wrote at the same time: the commit of that other step says
what that step ran. ``--since 0`` lists every changed directory, as the first
run over an existing tree of records does.

``changed`` leaves out a series that was only fetched, with no record of a
build or a test. It also leaves out a ``.NAME.XXXXXXXX.tmp`` file, which
:cmd:`krecord` writes before it renames the file, and which a killed krecord
leaves behind. The tasks commit none of these files, and write no
``.gitignore`` in your repository.

:src:`commit <tasks/krecords/commit>` commits one record directory as you,
with your ``Signed-off-by``. The commit of a base or of a commit takes the
directory's name as its subject, as ``linux: v7.4-rc3-230-g4405c18c95d2``.
The commit of a series takes the subject of the series' cover letter as its
subject, without the ``[PATCH ...]`` tag and cut to 72 columns. The body of
that commit holds:

- the full subject;
- the Message-ID;
- each commit that the series became, with the base it was applied on;
- what ran.

A rerun that adds to the same files makes a commit of its own. For a
directory with no change, the task prints ``committed=no``. When several
machines write records at the same time, a lock in the repository's ``.git``
makes their commits run one at a time.

.. _krecords-run:

Record of a unit
================

:src:`run <tasks/krecords/run>` writes the :term:`record <Record>` of a
task that :src:`tasks/systemd/run` ran as a unit (:ref:`tasks-run`). The
record is written after the unit ended, so the unit itself names no
:cmd:`krecord`:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/systemd/run --directory ~/linux/build/logs/kernel-kconfig \
       --property=ReadWritePaths=$HOME/linux/build -- \
       tasks/kernel/kconfig --directory ~/linux --target tinyconfig
   $ tasks/krecords/run --directory ~/linux \
       --unit ~/linux/build/logs/kernel-kconfig -- \
       --command 'make {configuration}' --config build/.config \
       --configuration tinyconfig

``--directory`` is the :term:`tree <Tree>` that the task worked on.
``--unit`` is the directory that ``tasks/systemd/run`` kept the output in.
The arguments after ``--`` are those of :cmd:`krecord` ``run``, and the
first of them is ``--command``. krecord replaces ``{configuration}`` with
the value of ``--configuration``, so the record above is
``make/tinyconfig.json`` (:doc:`/records`).

The task hands krecord the ``stderr`` file of that directory. krecord takes
the times, the command line, the exit status, the resource usage and the
machine from the lines after ``unit:`` there. Where the task printed a
``tool: EXIT_STATUS=`` line, the record holds that status
(:ref:`tasks-record`). The other lines of the file are the record's output.
The task needs a :cmd:`krecord` whose ``run`` command takes ``--unit``.

:src:`tasks/krecords/files` holds three scripts that the unit of a test
suite runs in the machine under test (:doc:`libguestfs`). They keep the
machine's facts, the builds of its tools and how a run ended, for the
record of the run.

.. _requirements-krecords:

Requirements
============

:cmd:`git` and :cmd:`jq`, as in :ref:`requirements-b4`.
