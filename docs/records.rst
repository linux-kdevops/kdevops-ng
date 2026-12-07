.. SPDX-License-Identifier: copyleft-next-0.3.1

=======
Records
=======

A :term:`record <Record>` holds what the :term:`tool <Tool>` of a
:term:`task <Task>` reported, in the `kresults`_ format. A record task
writes the record after the run (:ref:`tasks-record`). A record holds:

- the tools, with their versions
- the command, its environment and the ``.config``
- the verdict
- the warnings and errors the tool printed

A :term:`build <Build>` can then be compared with the same build of another
commit, whoever ran it. kresults' ``validate`` accepts every record that a
record task writes.

.. _requirements-records:

Requirements
============

kresults' :cmd:`krecord` writes the record. Its subcommands write the
other files:

- ``series`` describes the series that a commit is the tip of.
- ``objects`` lists the objects of the series that a build compiles
  (:ref:`records-series`).
- ``blktests`` writes the records of a blktests run (:doc:`/tasks/blktests`).

With Nix, the flake's shell has :cmd:`krecord`, at the commit of kresults
that :src:`flake.lock` pins. On another :term:`distribution
<Distribution>`, :cmd:`krecord` needs `Python`_ 3.11 or later, which the
base system has, and a link under its name somewhere on your ``PATH``:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ git clone https://github.com/linux-kdevops/kresults.git
   $ ln --symbolic --verbose "$PWD/kresults/format/krecord.py" \
       ~/.local/bin/krecord

:cmd:`krecord` reads the tool's output from the files that
:src:`tasks/systemd/run` wrote for the task's unit (:ref:`tasks-run`).

Name your :term:`lab <Lab>` once, in lowercase letters, digits and ``-``. A
record names the lab where it was made, and names no :term:`host <Host>`:

.. code-block:: console
   :class: cmd-host

   $ git config --global kresults.origin my-lab

The records directory is a Git repository that you create once: no
:term:`task <Task>` creates it. :cmd:`krecord` writes records without it,
but the task that commits them refuses a directory that is no repository
(:doc:`/tasks/krecords`). Create an empty one, or clone the repository
where you publish your records into the same path:

.. code-block:: console
   :class: cmd-host

   $ git init ~/.local/state/krecords

The task commits as you, so Git needs your name and your email address
on the :term:`host <Host>`, as for any commit:

.. code-block:: console
   :class: cmd-host

   $ git config --global user.name "Your Name"
   $ git config --global user.email you@example.org

Record paths
============

Records are stored in ``krecords`` under ``XDG_STATE_HOME``, which is
``~/.local/state`` unless you set it. They are sorted by project, then
by commit or by series. The directory of a series holds the commits of
the series:

::

   linux/
   ├── 2026/11/15/
   │   └── <message-id>/                   a series, on the day it was posted
   │       ├── series.json                 what its first message says
   │       ├── b4/                         b4 shazam and b4 mbox
   │       └── v7.4-rc2-472-gc05380122469/ a commit the series became
   │           ├── series.json             how it came, and its base
   │           ├── config/                 each .config an entry names
   │           ├── make/                   kconfig, build
   │           ├── merge_config.sh.json
   │           ├── checkpatch.pl.json
   │           ├── sparse/, smatch/        one record for each object
   │           ├── kernel-doc/             and for each file of a check
   │           └── blktests/               one for each test, and each group
   └── v7.4/
       └── v7.4-rc2-470-g7e1392a42ea2/     a base, of every series on it
   qemu/
   └── v11.1.0/
       └── v11.1.0-rc2-13-g7a34f7b8794b/   configure.json, make/all.json

A commit is named as ``git describe`` names it, and is stored under its
release. A series is named by its Message-ID, without the ``<>``. The series
is stored under the day of its first message in UTC, and the commits that
the series became are stored inside it (:doc:`/tasks/b4`). A series on a
base also has a record of the base. That record is written once, and every
series on the base names it. A checkpatch record is stored under the last
commit of the range that checkpatch checked.

The records of a :term:`tree <Tree>` with uncommitted changes are stored
separately, under the name of its commit with ``-dirty`` appended. A rerun
of the same build, with the same tools and the same output, adds to the
existing record instead of writing over it.

Read the records
================

kresults' renderer writes the records as a static site. The site shows
each build with the verdicts, times and resource usage of its records, and
compares each series with its base. kresults' units render the site again
after every record and serve it on http://127.0.0.1:8002/. From the
directory where you cloned kresults, link the renderer and the units once,
and enable the unit that serves the site:

.. code-block:: console
   :class: cmd-host

   $ ln --symbolic --verbose "$PWD/kresults/format/render.py" \
       ~/.local/bin/krender
   $ systemctl --user link "$PWD"/kresults/units/user/kresults-*
   $ systemctl --user enable --now kresults-serve.service

The same program lists a project's series in the terminal, newest first.
Each line holds the state, date, Message-ID and subject of one series:

.. code-block:: console
   :class: cmd-host

   $ krender --list --records ~/.local/state/krecords | less --chop-long-lines

The state of a series is ``fetched``, ``cannot apply``, or the number of
records the series has and the number of findings in them. A run is
recorded when it ends, so the list never shows a run as running.

Conditions for a record
=======================

A run has a record when the task ran as a `unit`_ of your `service manager`_
and its record task ran afterwards (:ref:`tasks-record`). A task does its
work whether or not a record is written. :cmd:`krecord` writes a record when
the run meets every condition below. Otherwise it prints the reason as one
line, after ``no record:``:

- The lab is named (:ref:`requirements-records`).
- The directory is a `Git`_ work tree, since a record names a commit.
- The build holds a ``.config``.
- The tool exited by itself. A signal ends the tool on ``Ctrl+C``, when
  the unit is stopped, and at ``RuntimeMaxSec``.

A workflow writes the record of a build in the step after the build, and of a
build that failed too. The record task then exits with the build's status,
which stops the workflow. The workflows that run a check write its record
whether the check passed or failed (:doc:`/engines/dagu`).

A record holds what the task printed on its standard error. That output is
the tool's warnings and errors, and each command line of the task after
``$``. It holds none of the tool's progress. A build that recompiles nothing
prints no warning again, so its record holds no warnings. The record of a
check whose tool reports on its standard output holds that output too, as a
checkpatch record and a smatch record do (:ref:`kernel-record`).

The record of a build names the machine that the kernel was built for, as
its ``.config`` gives it: ``x86_64``, or ``i386`` for a tinyconfig built on
an x86_64 host.

A record names the :term:`run <Run>` that made it. For a task run by hand,
the run is ``manual``.

.. _records-series:

Series and base
===============

A commit's records say nothing about where the commit came from. The
first record of a commit therefore treats it as a base, which other
commits are compared with. A tree that holds your patches is a series on a
base. :src:`series <tasks/kernel/series>` names the commits of the series,
as the range from the base:

.. code-block:: console
   :class: cmd-host

   $ tasks/kernel/series --directory ~/linux --range v7.3..
   $ tasks/qemu/series --directory ~/qemu --range v11.1.0..

:cmd:`krecord` ``series`` writes ``series.json`` beside the commit's
records. The file holds:

- the base
- the commits that the base lacks
- the files those commits change
- the branch the tree is on, which names the series

The records of the series are then compared with the records of its base,
built the same way. Run ``series`` again after the tree's commits change.

On a branch made with `b4`_ ``prep``, the first commit is the cover
letter, an empty commit. Give the range from the base as before.
:cmd:`krecord` ``series`` takes the cover letter from that commit and
leaves the commit out of the patches. A check of the patches, such as
checkpatch, takes its range from the cover commit, so the check does not
read the cover commit as a patch.

:src:`objects <tasks/kernel/objects>` then lists the objects of the series
that a build compiles. :cmd:`krecord` ``objects`` writes ``objects.json``
beside the build's records. The file holds the objects to check and the C
files that the configuration leaves out.

.. _b4: https://b4.docs.kernel.org
.. _Git: https://git-scm.com
.. _kresults: https://github.com/linux-kdevops/kresults
.. _Python: https://www.python.org
.. _service manager: https://www.freedesktop.org/software/systemd/man/latest/systemd.html
.. _unit: https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html
